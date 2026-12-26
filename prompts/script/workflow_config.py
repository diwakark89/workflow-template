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

DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "coding-agent" / "workflow-config.json"
RUNTIMES = frozenset(("codex", "antigravity"))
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


def read_json(path: str | Path) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=_unique,
                          parse_constant=lambda _: (_ for _ in ()).throw(WorkflowError("invalid_json")))
    except WorkflowError:
        raise
    except (OSError, UnicodeError, ValueError, TypeError) as exc:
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
    if not isinstance(runtimes, dict) or set(runtimes) != RUNTIMES:
        raise WorkflowError("invalid_runtimes")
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
    if not isinstance(runtime, str) or runtime not in RUNTIMES:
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
    if runtime not in RUNTIMES:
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


def _section(block: str, title: str, *, required: bool = True) -> str:
    headings = list(re.finditer(r"^\*\*([^*\n]+)\*\*\s*$", block, re.M))
    matches = [n for n, match in enumerate(headings) if match[1] == title]
    if len(matches) != 1:
        if required or matches:
            raise WorkflowError("missing_or_duplicate_section")
        return ""
    n = matches[0]
    return block[headings[n].end():headings[n + 1].start() if n + 1 < len(headings) else len(block)]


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


def validate_artifacts(plan_text: str, tracker: Any, config: dict[str, Any]) -> list[dict[str, Any]]:
    selections = validate_tracker(tracker, config)
    active = _without_fences(plan_text)
    headings = list(HEADING.finditer(active))
    if len(headings) != len(tracker):
        raise WorkflowError("phase_count_mismatch")
    for n, (entry, resolved, heading) in enumerate(zip(tracker, selections, headings)):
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


def freeze_phase(entry: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    return {"entry": deepcopy(entry), "selection": resolve_execution(entry, config)}


def validate_continuation(frozen: dict[str, Any], entry: dict[str, Any], config: dict[str, Any], *,
                          continuations_used: int = 0) -> None:
    if type(continuations_used) is not int or continuations_used != 0:
        raise WorkflowError("checkpoint_limit_reached")
    if frozen != freeze_phase(entry, config):
        raise WorkflowError("checkpoint_selection_changed")


def with_phase_status(tracker: list[dict[str, Any]], index: int, status: str, *,
                      acceptance_verified: bool = False, expected_entry: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Pure coordinator helper. Caller must re-read, compare and safely save itself."""
    if type(index) is not int or index < 1 or index > len(tracker) or status not in ("completed", "blocked"):
        raise WorkflowError("invalid_status_transition")
    entry = tracker[index - 1]
    if not isinstance(entry, dict) or entry.get("index") != index or entry.get("status") != "pending":
        raise WorkflowError("invalid_status_transition")
    if any(not isinstance(previous, dict) or previous.get("status") != "completed" for previous in tracker[:index - 1]):
        raise WorkflowError("earlier_phase_unfinished")
    if expected_entry is not None and entry != expected_entry:
        raise WorkflowError("concurrent_entry_change")
    if status == "completed" and acceptance_verified is not True:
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
