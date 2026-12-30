#!/usr/bin/env python3
"""Offline workflow validation; does not run providers, checks, or tracker writes.

Semantic ownership/risk assessment belongs to the planner and coordinator.
Configured model membership is an allowlist, not evidence of live availability.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import sys
from typing import Any

from worker_result import (PROTOCOL, PHASE_STATUS_PROTOCOL, WorkerResultError, evidence_path,
                           validate_context, validate_phase_status)

DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "coding-agent" / "chatgpt-workflow-config.json"
RUNTIMES = frozenset(("codex", "antigravity", "claude"))
NATIVE_RUNTIMES = frozenset(("codex", "claude"))
STATUSES = frozenset(("pending", "completed", "blocked"))
LEVELS = {"low": 0, "medium": 1, "high": 2}
ROUTING_FIELDS = ("runtime", "model", "reasoning_effort", "complexity", "reason")
LEGACY_FIELDS = ("model", "reasoning_effort", "reason")
NON_FRONTEND_RULES = ("critical_or_complex", "mechanical", "bounded", "fallback")
SLUG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,159}$")
HEADING = re.compile(r"^### Phase ([1-9][0-9]*)(?=[\s:—–-]|$)[^\r\n]*$", re.M)


class WorkflowError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise WorkflowError("duplicate_json_key")
        result[key] = value
    return result


def parse_json(text: str) -> Any:
    try:
        return json.loads(text, object_pairs_hook=_unique,
                          parse_constant=lambda _: (_ for _ in ()).throw(WorkflowError("invalid_json")))
    except WorkflowError:
        raise
    except (ValueError, TypeError) as exc:
        raise WorkflowError("invalid_json_file") from exc


def read_json(path: str | Path) -> Any:
    try:
        return parse_json(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError) as exc:
        raise WorkflowError("invalid_json_file") from exc


def _text(value: Any) -> bool:
    return (isinstance(value, str) and bool(value.strip())
            and not re.search(r"<[^>]+>", value)
            and value.strip().lower() not in ("todo", "tbd", "...", "placeholder"))


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    config = read_json(DEFAULT_CONFIG if path is None else path)
    if not isinstance(config, dict) or set(config) != {"schema_version", "runtimes", "routing"}:
        raise WorkflowError("invalid_config_shape")
    if type(config["schema_version"]) is not int or config["schema_version"] != 1:
        raise WorkflowError("unsupported_config_version")
    runtimes = config["runtimes"]
    if not isinstance(runtimes, dict) or not runtimes or not set(runtimes) <= RUNTIMES:
        raise WorkflowError("invalid_runtimes")
    if len(runtimes) != 1:
        raise WorkflowError("multiple_runtimes_not_allowed")
    for runtime in runtimes.values():
        if not isinstance(runtime, dict) or set(runtime) != {"models", "verification_owner"}:
            raise WorkflowError("invalid_runtime_config")
        models = runtime["models"]
        if not isinstance(models, list) or not models or any(not isinstance(m, str) or not SLUG.fullmatch(m) for m in models):
            raise WorkflowError("invalid_model_allowlist")
        if len(models) != len(set(models)):
            raise WorkflowError("duplicate_model")
        if runtime["verification_owner"] not in ("worker", "coordinator"):
            raise WorkflowError("invalid_verification_owner")
    routing = config["routing"]
    if not isinstance(routing, dict) or set(routing) != {"frontend", "non_frontend"}:
        raise WorkflowError("invalid_routing")
    for group, required in (("frontend", set(LEVELS)), ("non_frontend", set(NON_FRONTEND_RULES))):
        rules = routing[group]
        if not isinstance(rules, dict) or set(rules) != required:
            raise WorkflowError("invalid_routing_rules")
        for selection in rules.values():
            if not isinstance(selection, dict) or set(selection) != {"runtime", "model"}:
                raise WorkflowError("invalid_routing_selection")
            validate_runtime_model(config, selection["runtime"], selection["model"])
    return config


def validate_runtime_model(config: dict[str, Any], runtime: Any, model: Any,
                           effort: Any = "high", *, legacy: bool = False) -> None:
    if not isinstance(runtime, str) or runtime not in RUNTIMES or runtime not in config["runtimes"]:
        raise WorkflowError("unsupported_runtime")
    if not isinstance(model, str) or model not in config["runtimes"][runtime]["models"]:
        raise WorkflowError("unsupported_model")
    if not _text(effort) or (not legacy and effort != "high"):
        raise WorkflowError("unsupported_effort")


def select_routing(config: dict[str, Any], ownership: str, complexity: str,
                   non_frontend_rule: str = "fallback") -> dict[str, str]:
    """Resolve an assessed classification, never infer semantic risk from prose."""
    if not isinstance(complexity, str) or complexity not in LEVELS:
        raise WorkflowError("invalid_complexity")
    if ownership == "frontend":
        return deepcopy(config["routing"]["frontend"][complexity])
    if ownership != "non_frontend" or non_frontend_rule not in NON_FRONTEND_RULES:
        raise WorkflowError("invalid_classification")
    return deepcopy(config["routing"]["non_frontend"][non_frontend_rule])


def settings_fingerprint(config: dict[str, Any], runtime: str) -> str:
    if runtime not in RUNTIMES or runtime not in config["runtimes"]:
        raise WorkflowError("unsupported_runtime")
    relevant = {"runtime": runtime, "models": sorted(config["runtimes"][runtime]["models"]),
                "verification_owner": config["runtimes"][runtime]["verification_owner"]}
    return hashlib.sha256(json.dumps(relevant, sort_keys=True).encode("utf-8")).hexdigest()


def resolve_execution(entry: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    if "execution" not in entry:
        result = {"runtime": "codex", "model": None, "reasoning_effort": None,
                  "complexity": None, "reason": None, "format": "inherit"}
    else:
        spec = entry["execution"]
        if not isinstance(spec, dict) or not all(_text(spec.get(key)) for key in LEGACY_FIELDS):
            raise WorkflowError("malformed_execution")
        if "runtime" not in spec and "complexity" not in spec:
            validate_runtime_model(config, "codex", spec["model"], spec["reasoning_effort"], legacy=True)
            result = {key: spec[key] for key in LEGACY_FIELDS}
            result.update(runtime="codex", complexity=None, format="legacy")
        else:
            if not all(_text(spec.get(key)) for key in ROUTING_FIELDS):
                raise WorkflowError("incomplete_execution")
            if spec["complexity"] not in LEVELS:
                raise WorkflowError("invalid_complexity")
            validate_runtime_model(config, spec["runtime"], spec["model"], spec["reasoning_effort"])
            result = {key: spec[key] for key in ROUTING_FIELDS}
            result["format"] = "complete"
    runtime = result["runtime"]
    result["verification_owner"] = config["runtimes"][runtime]["verification_owner"]
    result["settings_fingerprint"] = settings_fingerprint(config, runtime)
    return result


def validate_tracker(tracker: Any, config: dict[str, Any]) -> list[dict[str, Any]]:
    if not isinstance(tracker, list):
        raise WorkflowError("invalid_tracker")
    resolved = []
    for index, entry in enumerate(tracker, 1):
        if not isinstance(entry, dict) or type(entry.get("index")) is not int or entry["index"] != index:
            raise WorkflowError("invalid_index")
        phase = entry.get("phase")
        match = HEADING.fullmatch(phase) if isinstance(phase, str) else None
        if not match or int(match[1]) != index:
            raise WorkflowError("invalid_phase_heading")
        if not isinstance(entry.get("status"), str) or entry["status"] not in STATUSES:
            raise WorkflowError("invalid_status")
        resolved.append(resolve_execution(entry, config))
    return resolved


def _without_fences(text: str) -> str:
    output, fence = [], None
    for line in text.splitlines(keepends=True):
        marker = re.match(r"^\s*(`{3,}|~{3,})", line)
        if marker:
            token = marker[1]
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence):
                fence = None
            output.append("\n" if line.endswith("\n") else "")
        elif fence:
            output.append("\n" if line.endswith("\n") else "")
        else:
            output.append(line)
    if fence is not None:
        raise WorkflowError("unclosed_markdown_fence")
    return "".join(output)


def _section_span(block: str, title: str, *, required: bool = True) -> tuple[int, int] | None:
    headings = [(index, match[1]) for index, line in enumerate(_without_fences(block).splitlines())
                if (match := re.fullmatch(r"\*\*([^*]+)\*\*[ \t]*", line))]
    matches = [n for n, (_, name) in enumerate(headings) if name == title]
    if len(matches) != 1:
        if required or matches:
            raise WorkflowError("missing_or_duplicate_section")
        return None
    n = matches[0]
    end = headings[n + 1][0] if n + 1 < len(headings) else len(block.splitlines())
    return headings[n][0], end


def _section(block: str, title: str, *, required: bool = True) -> str:
    span = _section_span(block, title, required=required)
    if span is None:
        return ""
    start, end = span
    return "\n".join(block.splitlines()[start + 1:end])


def phase_block(plan_text: str, heading: str) -> str:
    """Select the verbatim phase and its subsections, ignoring headings in examples."""
    active = _without_fences(plan_text).splitlines()
    lines = plan_text.splitlines()
    matching = [index for index, line in enumerate(active) if line == heading and HEADING.fullmatch(line)]
    if len(matching) != 1:
        raise WorkflowError("phase_heading_mismatch")
    start = matching[0]
    for end in range(start + 1, len(active)):
        if HEADING.fullmatch(active[end]) or re.match(r"^#{1,2}[ \t]", active[end]):
            break
    else:
        end = len(lines)
    return "\n".join(lines[start:end]).rstrip()


def phase_worker_prose(block: str) -> str:
    """Keep the selected instructions and leave the binding data in the frozen contract."""
    sections = ("Execution model", "Verification ownership", "Worker contract")
    spans = [_section_span(block, name, required=False) for name in sections]
    lines = block.splitlines()
    for start, end in sorted((span for span in spans if span is not None), reverse=True):
        del lines[start:end]
    return "\n".join(lines[1:]).strip()


def _markdown_execution(block: str) -> dict[str, str]:
    section = _section(block, "Execution model")
    values = {}
    for line in section.splitlines():
        match = re.fullmatch(r"- `([a-z_]+)`: (.+)", line.strip())
        if match:
            key, value = match.groups()
            if key in values:
                raise WorkflowError("duplicate_markdown_field")
            values[key] = value[1:-1] if len(value) >= 2 and value.startswith("`") and value.endswith("`") else value
    return values


def _phase_complexity(block: str) -> str:
    tasks = _section(block, "Implementation tasks")
    levels = []
    for line in tasks.splitlines():
        task = re.match(r"^\s*(?:[1-9][0-9]*\.|[-*])\s+(.+)$", line)
        if not task:
            continue
        label = re.match(r"^\[(low|medium|high)\]\s+\S", task[1])
        if not label:
            raise WorkflowError("unlabelled_core_task")
        levels.append(label[1])
    if not levels:
        raise WorkflowError("missing_core_tasks")
    return max(levels, key=LEVELS.__getitem__)


def validate_phase_contract(contract: Any, phase_index: int) -> dict[str, Any]:
    """Structural handoff contract, not command authorization or acceptance proof."""
    fields = {"protocol", "evidence_path", "checks", "references", "additional_verification"}
    try:
        if (not isinstance(contract, dict) or set(contract) != fields
                or contract["protocol"] not in (PROTOCOL, PHASE_STATUS_PROTOCOL)):
            raise WorkflowError("invalid_worker_contract")
        checks = contract["checks"]
        if not isinstance(checks, list) or not checks:
            raise WorkflowError("invalid_verification_checks")
        ids = []
        for check in checks:
            if not isinstance(check, dict) or set(check) != {"id", "stage", "argv", "cwd", "env", "expected_evidence"}:
                raise WorkflowError("invalid_verification_check")
            ids.append(check["id"])
            if check["stage"] not in ("prerequisite", "acceptance"):
                raise WorkflowError("invalid_verification_stage")
            if (not isinstance(check["argv"], list) or not check["argv"]
                    or any(not isinstance(arg, str) or not arg for arg in check["argv"])):
                raise WorkflowError("invalid_verification_argv")
            if check["cwd"] != ".":
                evidence_path(check["cwd"])
            if (not isinstance(check["env"], dict)
                    or any(not isinstance(k, str) or not k or not isinstance(v, str) for k, v in check["env"].items())
                    or not _text(check["expected_evidence"])):
                raise WorkflowError("invalid_verification_evidence")
        validate_context(phase_index, contract["evidence_path"], ids)
        if (not isinstance(contract["references"], list) or not contract["references"]
                or any(not _text(ref) for ref in contract["references"])
                or not _text(contract["additional_verification"])):
            raise WorkflowError("invalid_worker_references")
        try:
            json.dumps(contract, ensure_ascii=False, allow_nan=False).encode("utf-8")
        except (UnicodeError, ValueError, TypeError) as exc:
            raise WorkflowError("invalid_worker_contract") from exc
    except WorkerResultError as exc:
        raise WorkflowError("invalid_worker_contract") from exc
    return deepcopy(contract)


def resolve_phase_contract(plan_text: str, entry: dict[str, Any]) -> dict[str, Any] | None:
    """New plans opt in explicitly; completed history and unmarked plans stay legacy."""
    active = _without_fences(plan_text)
    if entry["status"] == "completed":
        return None
    markers = re.findall(r"^Worker result protocol: (\S+)\s*$", active, re.M)
    if not markers:
        return None
    if len(markers) != 1 or markers[0] not in (PROTOCOL, PHASE_STATUS_PROTOCOL):
        raise WorkflowError("invalid_worker_protocol")
    block = phase_block(plan_text, entry["phase"])
    if not _text(_section(block, "Worker handoff").strip()):
        raise WorkflowError("missing_worker_handoff")
    section = _section(block, "Worker contract").strip()
    match = re.fullmatch(r"```json\s*\n(.*?)\n```", section, re.S)
    if not match:
        raise WorkflowError("invalid_worker_contract")
    try:
        contract = json.loads(match[1], object_pairs_hook=_unique,
                              parse_constant=lambda _: (_ for _ in ()).throw(WorkflowError("invalid_worker_contract")))
    except (ValueError, TypeError) as exc:
        raise WorkflowError("invalid_worker_contract") from exc
    validated = validate_phase_contract(contract, entry["index"])
    if validated["protocol"] != markers[0]:
        raise WorkflowError("worker_protocol_mismatch")
    return validated


def materialize_phase_contract(contract: dict[str, Any], phase_index: int, *,
                               command_bindings: dict[str, list[str]],
                               environment_overrides: dict[str, str]) -> dict[str, Any]:
    """Pure binding of already verified host tools/environment; does not inspect secrets or run tools.

    Supply e.g. tool -> [absolute runtime binary, absolute CLI entrypoint], and a concrete PATH override.
    Binding availability/version and authorization remain coordinator responsibilities.
    """
    result = validate_phase_contract(contract, phase_index)
    if (not isinstance(command_bindings, dict) or not isinstance(environment_overrides, dict)
            or any(not isinstance(k, str) or not isinstance(v, str) for k, v in environment_overrides.items())):
        raise WorkflowError("invalid_tool_bindings")
    unresolved = re.compile(r"<[^>]+>|\$\{[^}]+\}|\{inherited[^}]*\}", re.I)
    def unresolved_argument(arg: str) -> bool:
        # Reject template-valued arguments/flag values/path components, not concrete inline program data.
        value = arg.split("=", 1)[1] if arg.startswith("--") and "=" in arg else arg
        if unresolved.fullmatch(value):
            return True
        return bool(unresolved.search(value) and ("/" in value or "\\" in value)
                    and not any(c in value for c in ("'", '"', "(", ")", "\n", ";")))
    for check in result["checks"]:
        binding = command_bindings.get(check["argv"][0])
        if (not isinstance(binding, list) or not binding
                or any(not isinstance(arg, str) or not arg or unresolved.search(arg) for arg in binding)):
            raise WorkflowError("unresolved_tool_binding")
        check["argv"] = binding[:] + check["argv"][1:]
        if any(unresolved_argument(arg) for arg in check["argv"]):
            raise WorkflowError("unresolved_verification_argv")
        check["env"] = {**environment_overrides, **check["env"]}
        if any(unresolved.search(value) for value in check["env"].values()):
            raise WorkflowError("unresolved_verification_environment")
    return validate_phase_contract(result, phase_index)


def validate_artifacts(plan_text: str, tracker: Any, config: dict[str, Any]) -> list[dict[str, Any]]:
    selections = validate_tracker(tracker, config)
    active = _without_fences(plan_text)
    headings = list(HEADING.finditer(active))
    if len(headings) != len(tracker):
        raise WorkflowError("phase_count_mismatch")
    for n, (entry, resolved, heading) in enumerate(zip(tracker, selections, headings)):
        contract = resolve_phase_contract(plan_text, entry)
        if (contract is not None and contract["protocol"] == PHASE_STATUS_PROTOCOL
                and resolved["verification_owner"] != "worker"):
            raise WorkflowError("worker_verification_required")
        if heading[0] != entry["phase"]:
            raise WorkflowError("phase_heading_mismatch")
        block = active[heading.end():headings[n + 1].start() if n + 1 < len(headings) else len(active)]
        ownership = _section(block, "Verification ownership", required=False).strip()
        if ownership and ownership.splitlines()[0].strip().strip("`") != resolved["verification_owner"]:
            raise WorkflowError("verification_ownership_mismatch")
        if resolved["format"] == "inherit":
            continue
        mirror = _markdown_execution(block)
        fields = LEGACY_FIELDS if resolved["format"] == "legacy" else ROUTING_FIELDS
        if any(mirror.get(key) != entry["execution"][key] for key in fields):
            raise WorkflowError("markdown_execution_mismatch")
        if resolved["format"] == "complete" and _phase_complexity(block) != resolved["complexity"]:
            raise WorkflowError("phase_complexity_mismatch")
    return selections


def freeze_phase(entry: dict[str, Any], config: dict[str, Any], *, contract: dict[str, Any] | None = None,
                 result_protocol: str | None = None) -> dict[str, Any]:
    frozen = {"entry": deepcopy(entry), "selection": resolve_execution(entry, config)}
    if contract is not None:
        frozen["contract"] = validate_phase_contract(contract, entry["index"])
        frozen["contract_fingerprint"] = hashlib.sha256(json.dumps(frozen["contract"], sort_keys=True,
                ensure_ascii=True, separators=(",", ":")).encode()).hexdigest()
    if result_protocol is None and contract is not None and contract["protocol"] == PHASE_STATUS_PROTOCOL:
        result_protocol = PHASE_STATUS_PROTOCOL
    if result_protocol is not None:
        if result_protocol not in (PROTOCOL, PHASE_STATUS_PROTOCOL, "legacy"):
            raise WorkflowError("unsupported_result_protocol")
        if result_protocol == PHASE_STATUS_PROTOCOL and frozen["selection"]["verification_owner"] != "worker":
            raise WorkflowError("worker_verification_required")
        frozen["result_protocol"] = result_protocol
    return frozen


def validate_continuation(frozen: dict[str, Any], entry: dict[str, Any], config: dict[str, Any], *,
                          continuations_used: int = 0, contract: dict[str, Any] | None = None,
                          result_protocol: str | None = None) -> None:
    if frozen.get("result_protocol") == PHASE_STATUS_PROTOCOL:
        raise WorkflowError("automatic_continuation_disabled")
    if type(continuations_used) is not int or continuations_used != 0:
        raise WorkflowError("checkpoint_limit_reached")
    if frozen != freeze_phase(entry, config, contract=contract, result_protocol=result_protocol):
        raise WorkflowError("checkpoint_selection_changed")


def with_phase_status(tracker: list[dict[str, Any]], index: int, status: str, *,
                      acceptance_verified: bool = False, expected_entry: dict[str, Any] | None = None,
                      worker_result: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Pure guarded update: trust a minimal worker result or retain legacy verified acceptance."""
    if type(index) is not int or index < 1 or index > len(tracker) or status not in ("completed", "blocked"):
        raise WorkflowError("invalid_status_transition")
    entry = tracker[index - 1]
    if not isinstance(entry, dict) or entry.get("index") != index or entry.get("status") != "pending":
        raise WorkflowError("invalid_status_transition")
    if any(not isinstance(previous, dict) or previous.get("status") != "completed" for previous in tracker[:index - 1]):
        raise WorkflowError("earlier_phase_unfinished")
    if expected_entry is not None and entry != expected_entry:
        raise WorkflowError("concurrent_entry_change")
    if worker_result is not None:
        try:
            reported = validate_phase_status(json.dumps(worker_result, ensure_ascii=False, allow_nan=False),
                                             expected_phase_index=index)
        except (WorkerResultError, ValueError, TypeError, UnicodeError) as exc:
            raise WorkflowError("invalid_worker_result") from exc
        if reported["status"] != status:
            raise WorkflowError("worker_status_mismatch")
    if status == "completed" and worker_result is None and acceptance_verified is not True:
        raise WorkflowError("acceptance_required")
    result = deepcopy(tracker)
    result[index - 1]["status"] = status
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--tracker", type=Path)
    args = parser.parse_args(argv)
    try:
        if bool(args.plan) != bool(args.tracker):
            raise WorkflowError("plan_and_tracker_required_together")
        config = load_config(args.config)
        result: dict[str, Any] = {"status": "VALID", "schema_version": config["schema_version"],
                                  "availability_checked": False, "semantic_classification_checked": False}
        if args.plan is not None:
            try:
                text = args.plan.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeError) as exc:
                raise WorkflowError("invalid_plan_file") from exc
            selections = validate_artifacts(text, read_json(args.tracker), config)
            result["phases"] = len(selections)
            result["selections"] = [{key: value for key, value in selection.items() if key != "reason"} for selection in selections]
        print(json.dumps(result, ensure_ascii=True))
        return 0
    except WorkflowError as exc:
        print(json.dumps({"status": "INVALID", "diagnostic_code": exc.code}))
        return 1


if __name__ == "__main__":
    sys.exit(main())
