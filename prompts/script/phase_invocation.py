#!/usr/bin/env python3
"""Prepare and record one native v2 phase without launching workers or running checks."""
from __future__ import annotations

import argparse
from codecs import BOM_UTF8
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from typing import Any

import workflow_config as workflow
from worker_result import MAX_PHASE_STATUS_BYTES, PHASE_STATUS_PROTOCOL, WorkerResultError, validate_phase_status

DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "coding-agent" / "chatgpt-workflow-config.json"


def _select(plan: str, tracker: Any, config: dict) -> tuple[dict | None, dict | None]:
    selections = workflow.validate_artifacts(plan, tracker, config)
    return next(((row, selection) for row, selection in zip(tracker, selections)
                 if row["status"] != "completed"), (None, None))


def _phase_fingerprint(block: str) -> str:
    return sha256(block.encode("utf-8")).hexdigest()


def prepare(repo_root: Path, plan_path: Path, tracker_path: Path | None, config_path: Path,
            inputs_path: Path, assignment_path: Path) -> dict:
    root = repo_root.resolve()
    if not root.is_dir():
        raise workflow.WorkflowError("invalid_repo_root")
    plan_path = (root / plan_path).resolve()
    tracker_path = (root / (tracker_path or plan_path.with_suffix(".json"))).resolve()
    config_path = (root / config_path).resolve()
    inputs_path = (root / inputs_path).resolve()
    assignment_path = (root / assignment_path).resolve()

    config = workflow.load_config(config_path)
    plan = plan_path.read_text(encoding="utf-8-sig")
    entry, selection = _select(plan, workflow.read_json(tracker_path), config)
    if entry is None:
        return {"status": "complete"}
    index = entry["index"]
    if entry["status"] == "blocked":
        return {"status": "blocked", "phase_index": index}
    source = workflow.resolve_phase_contract(plan, entry)
    if (selection["runtime"] not in workflow.NATIVE_RUNTIMES or selection["format"] != "complete"
            or source is None or source["protocol"] != PHASE_STATUS_PROTOCOL):
        return {"status": "manual", "phase_index": index}

    inputs = workflow.read_json(inputs_path)
    required_inputs = {"command_bindings", "environment_overrides"}
    if (not isinstance(inputs, dict) or not required_inputs <= inputs.keys()
            or inputs.keys() - required_inputs - {"invocation_notes"}
            or not isinstance(inputs.get("invocation_notes", ""), str)):
        raise workflow.WorkflowError("invalid_invocation_inputs")
    contract = workflow.materialize_phase_contract(
        source, index, command_bindings=inputs["command_bindings"],
        environment_overrides=inputs["environment_overrides"],
    )
    block = workflow.phase_block(plan, entry["phase"])
    assignment = {
        "repo_root": str(root),
        "plan_md_path": str(plan_path),
        "tracker_json_path": str(tracker_path),
        "workflow_config_path": str(config_path),
        "source_phase_sha256": _phase_fingerprint(block),
        "phase_markdown": workflow.phase_worker_prose(block),
        "frozen": workflow.freeze_phase(entry, config, contract=contract, result_protocol=PHASE_STATUS_PROTOCOL),
    }
    if inputs.get("invocation_notes"):
        assignment["invocation_notes"] = inputs["invocation_notes"]
    payload = json.dumps(assignment, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    with assignment_path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(payload)
    return {"assignment_path": str(assignment_path), "phase_index": index,
            "runtime": selection["runtime"], "model": selection["model"], "reasoning_effort": selection["reasoning_effort"]}


def _saved_path(assignment: dict, field: str) -> Path:
    value = assignment.get(field)
    if not isinstance(value, str) or not Path(value).is_absolute():
        raise workflow.WorkflowError("invalid_assignment")
    path = Path(value)
    if path.resolve() != path:
        raise workflow.WorkflowError("assignment_path_changed")
    return path


def _terminal_result(reply: bytes, index: int) -> dict:
    try:
        if len(reply) > MAX_PHASE_STATUS_BYTES:
            raise WorkerResultError("result_size_limit")
        if not reply.strip():
            raise WorkerResultError("missing_worker_result")
        return validate_phase_status(reply.decode("utf-8"), expected_phase_index=index)
    except UnicodeError:
        problem = "invalid_result_unicode"
    except WorkerResultError as exc:
        problem = exc.code
    return {"phase_index": index, "status": "blocked",
            "blocker": f"Terminal worker status unavailable ({problem}). Review the attempt and explicitly resume."}


def _replace_tracker(path: Path, before: bytes, updated: list[dict]) -> None:
    payload = json.dumps(updated, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if b"\r\n" in before:
        payload = payload.replace("\n", "\r\n")
    if before.startswith(BOM_UTF8):
        payload = "\ufeff" + payload
    encoded = payload.encode("utf-8")
    pending = None
    try:
        with NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp", delete=False) as stream:
            pending = Path(stream.name)
            stream.write(encoded)
        if path.read_bytes() != before:
            raise workflow.WorkflowError("tracker_changed_during_record")
        pending.replace(path)
        if path.read_bytes() != encoded:
            raise workflow.WorkflowError("tracker_changed_after_record")
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)


def record(assignment_path: Path, reply: bytes) -> dict:
    assignment = workflow.read_json(assignment_path)
    if not isinstance(assignment, dict) or not isinstance(assignment.get("frozen"), dict):
        raise workflow.WorkflowError("invalid_assignment")
    frozen = assignment["frozen"]
    contract = frozen.get("contract")
    if (frozen.get("result_protocol") != PHASE_STATUS_PROTOCOL or not isinstance(contract, dict)
            or contract.get("protocol") != PHASE_STATUS_PROTOCOL):
        raise workflow.WorkflowError("invalid_assignment")

    tracker_path = _saved_path(assignment, "tracker_json_path")
    plan_path = _saved_path(assignment, "plan_md_path")
    config_path = _saved_path(assignment, "workflow_config_path")
    lock_path = tracker_path.with_name(f".{tracker_path.name}.phase-record.lock")
    try:
        lock = lock_path.open("xb")
    except FileExistsError as exc:
        raise workflow.WorkflowError("tracker_record_in_progress") from exc
    try:
        lock.close()
        snapshot = tracker_path.read_bytes()
        tracker = workflow.parse_json(snapshot.decode("utf-8-sig"))
        config = workflow.load_config(config_path)
        plan = plan_path.read_text(encoding="utf-8-sig")
        entry, selection = _select(plan, tracker, config)
        if (entry is None or entry["status"] != "pending" or entry != frozen.get("entry")
                or selection["runtime"] not in workflow.NATIVE_RUNTIMES or selection["format"] != "complete"):
            raise workflow.WorkflowError("stale_assignment")
        source = workflow.resolve_phase_contract(plan, entry)
        if source is None or source["protocol"] != PHASE_STATUS_PROTOCOL:
            raise workflow.WorkflowError("stale_assignment")
        block = workflow.phase_block(plan, entry["phase"])
        current = workflow.freeze_phase(entry, config, contract=contract, result_protocol=PHASE_STATUS_PROTOCOL)
        if (current != frozen or _phase_fingerprint(block) != assignment.get("source_phase_sha256")
                or workflow.phase_worker_prose(block) != assignment.get("phase_markdown")):
            raise workflow.WorkflowError("stale_assignment")

        result = _terminal_result(reply, entry["index"])
        updated = workflow.with_phase_status(tracker, entry["index"], result["status"],
                                             worker_result=result, expected_entry=frozen["entry"])
        _replace_tracker(tracker_path, snapshot, updated)
        return result
    finally:
        lock_path.unlink()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    actions = parser.add_subparsers(dest="action", required=True)
    prep = actions.add_parser("prepare", allow_abbrev=False)
    prep.add_argument("--repo-root", required=True, type=Path)
    prep.add_argument("--plan", required=True, type=Path)
    prep.add_argument("--tracker", type=Path)
    prep.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    prep.add_argument("--inputs", required=True, type=Path)
    prep.add_argument("--assignment", required=True, type=Path)
    save = actions.add_parser("record", allow_abbrev=False)
    save.add_argument("--assignment", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.action == "prepare":
            result = prepare(args.repo_root, args.plan, args.tracker, args.config, args.inputs, args.assignment)
        else:
            result = record(args.assignment, sys.stdin.buffer.read(MAX_PHASE_STATUS_BYTES + 1))
    except (OSError, ValueError) as exc:
        diagnostic = exc.code if isinstance(exc, workflow.WorkflowError) else "invocation_file_error"
        print(json.dumps({"status": "invalid", "diagnostic_code": diagnostic}))
        return 1
    print(json.dumps(result, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
