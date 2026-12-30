"""Strict, bounded worker replies shared by native and external dispatch.

Validation proves the response contract, never that the reported commands ran or a phase passed.
phase-status-v1 trusts worker-owned verification; compact-json-v1 remains compatible.
"""
from __future__ import annotations

import json
from pathlib import PurePosixPath
import re
from typing import Any, Sequence

PROTOCOL = "compact-json-v1"
PHASE_STATUS_PROTOCOL = "phase-status-v1"
MAX_PHASE_STATUS_BYTES = 1024
MAX_RESULT_BYTES = 4096
CHECK_ID = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
RESULT_STATUSES = frozenset(("completed", "verification_required", "blocked", "checkpoint"))
FIELDS = frozenset(("schema_version", "phase_index", "status", "summary", "checks", "evidence_path", "next_action"))
_SECRET = re.compile(r"(?i)\bBearer\s+\S+|\b(api[_-]?key|access[_-]?token|secret|password)\s*[:=]\s*\S+")


class WorkerResultError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise WorkerResultError("duplicate_result_key")
        result[key] = value
    return result


def validate_phase_status(text: str, *, expected_phase_index: int) -> dict[str, Any]:
    """Validate only shape and assignment identity, without reading files or evidence."""
    if type(expected_phase_index) is not int or expected_phase_index < 1:
        raise WorkerResultError("invalid_expected_phase")
    try:
        if not isinstance(text, str) or len(text.encode("utf-8")) > MAX_PHASE_STATUS_BYTES:
            raise WorkerResultError("result_size_limit")
        value = json.loads(text, object_pairs_hook=_unique,
                           parse_constant=lambda _: (_ for _ in ()).throw(WorkerResultError("invalid_result_json")))
    except WorkerResultError:
        raise
    except (ValueError, TypeError, UnicodeError) as exc:
        raise WorkerResultError("invalid_result_json") from exc
    if not isinstance(value, dict) or set(value) != {"phase_index", "status", "blocker"}:
        raise WorkerResultError("invalid_result_shape")
    try:
        json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (ValueError, TypeError, UnicodeError) as exc:
        raise WorkerResultError("invalid_result_unicode") from exc
    if type(value["phase_index"]) is not int or value["phase_index"] != expected_phase_index:
        raise WorkerResultError("result_phase_mismatch")
    if value["status"] not in ("completed", "blocked"):
        raise WorkerResultError("invalid_result_status")
    blocker = value["blocker"]
    if value["status"] == "completed":
        if blocker is not None:
            raise WorkerResultError("invalid_result_blocker")
    elif not isinstance(blocker, str) or not blocker.strip() or len(blocker) > 400:
        raise WorkerResultError("invalid_result_blocker")
    if isinstance(blocker, str) and _SECRET.search(blocker):
        raise WorkerResultError("unsafe_result_text")
    return value


def evidence_path(value: Any) -> str:
    """Portable repository-relative path; assignment matching is performed separately."""
    if (not isinstance(value, str) or not value or value != value.strip()
            or "\\" in value or ":" in value or any(ord(c) < 32 for c in value)
            or any(part in ("", ".", "..") for part in value.split("/"))
            or PurePosixPath(value).is_absolute()):
        raise WorkerResultError("invalid_evidence_path")
    try:
        value.encode("utf-8")
    except UnicodeError as exc:
        raise WorkerResultError("invalid_result_unicode") from exc
    return value


def validate_context(phase_index: Any, path: Any, required_checks: Sequence[str]) -> tuple[str, ...]:
    if type(phase_index) is not int or phase_index < 1:
        raise WorkerResultError("invalid_expected_phase")
    evidence_path(path)
    if (not isinstance(required_checks, (tuple, list)) or not required_checks
            or any(not isinstance(item, str) or not CHECK_ID.fullmatch(item) or item.startswith("extra-")
                   for item in required_checks)
            or len(required_checks) > 64 or len(set(required_checks)) != len(required_checks)):
        raise WorkerResultError("invalid_required_checks")
    return tuple(required_checks)


def validate_worker_result(text: str, *, expected_phase_index: int,
                           expected_evidence_path: str,
                           required_check_ids: Sequence[str]) -> dict[str, Any]:
    required = validate_context(expected_phase_index, expected_evidence_path, required_check_ids)
    try:
        if not isinstance(text, str) or len(text.encode("utf-8")) > MAX_RESULT_BYTES:
            raise WorkerResultError("result_size_limit")
        value = json.loads(text, object_pairs_hook=_unique,
                           parse_constant=lambda _: (_ for _ in ()).throw(WorkerResultError("invalid_result_json")))
    except WorkerResultError:
        raise
    except (ValueError, TypeError, UnicodeError) as exc:
        raise WorkerResultError("invalid_result_json") from exc
    if not isinstance(value, dict) or set(value) != FIELDS:
        raise WorkerResultError("invalid_result_shape")
    try:
        json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except UnicodeError as exc:
        raise WorkerResultError("invalid_result_unicode") from exc
    if type(value["schema_version"]) is not int or value["schema_version"] != 1:
        raise WorkerResultError("unsupported_result_version")
    if type(value["phase_index"]) is not int or value["phase_index"] != expected_phase_index:
        raise WorkerResultError("result_phase_mismatch")
    status = value["status"]
    if not isinstance(status, str) or status not in RESULT_STATUSES:
        raise WorkerResultError("invalid_result_status")
    if (not isinstance(value["summary"], str) or not value["summary"].strip()
            or len(value["summary"]) > 400):
        raise WorkerResultError("invalid_result_summary")
    if evidence_path(value["evidence_path"]) != expected_evidence_path:
        raise WorkerResultError("result_evidence_mismatch")
    checks = value["checks"]
    if not isinstance(checks, dict) or len(checks) > 64 or not set(required).issubset(checks):
        raise WorkerResultError("missing_required_checks")
    for name, outcome in checks.items():
        if (not CHECK_ID.fullmatch(name) or (name not in required and not name.startswith("extra-"))
                or not isinstance(outcome, str) or outcome not in ("passed", "failed", "not_run")):
            raise WorkerResultError("invalid_result_check")
    action = value["next_action"]
    if status == "completed":
        if action is not None or any(checks[name] != "passed" for name in required) or "failed" in checks.values():
            raise WorkerResultError("completion_checks_incomplete")
    elif not isinstance(action, str) or not action.strip() or len(action) > 240:
        raise WorkerResultError("invalid_next_action")
    if status in ("verification_required", "checkpoint") and "failed" in checks.values():
        raise WorkerResultError("failed_check_requires_blocked")
    if status == "verification_required" and "not_run" not in checks.values():
        raise WorkerResultError("verification_not_required")
    if _SECRET.search(value["summary"]) or (isinstance(action, str) and _SECRET.search(action)):
        raise WorkerResultError("unsafe_result_text")
    return value
