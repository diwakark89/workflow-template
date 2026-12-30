#!/usr/bin/env python3
"""Run one configured Antigravity phase; report metadata rather than raw agent output.

Protocol: https://antigravity.google/docs/cli/headless/
The coordinator owns dispatch and tracker mutation. phase-status-v1 trusts worker completion.
This process uses existing Antigravity permissions; it creates no new sandbox.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import math
import os
from pathlib import Path
import queue
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from typing import Any, Callable, Sequence

from workflow_config import WorkflowError, load_config, validate_runtime_model

DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "coding-agent" / "gemini-workflow-config.json"
from worker_result import (PROTOCOL, PHASE_STATUS_PROTOCOL, WorkerResultError,
                           validate_context, validate_worker_result, validate_phase_status)
CLI_STATUSES = frozenset(("SUCCESS", "ERROR", "CANCELED", "INTERRUPTED", "INVALID", "WAITING", "RUNNING"))
MAX_HANDOFF_BYTES = 8 * 1024 * 1024
MAX_EVENT_CHARS = 4 * 1024 * 1024
MAX_DIAGNOSTIC_CHARS = 64 * 1024
MAX_OUTPUT_CHARS = 64 * 1024 * 1024
WINDOWS = os.name == "nt"
_DENIAL = re.compile(
    r"soft[- ]denied|(?:permission|approval|confirmation|tool (?:call|request))"
    r"[^\n]{0,100}(?:denied|not granted|not allowed|unavailable|required)|"
    r"(?:requires?|needs?) (?:user )?(?:approval|confirmation)|"
    r"(?:tool|command)[^\n]{0,80}(?:not allowed|was denied)|"
    r"access (?:is )?denied|operation not permitted", re.I
)
_AUTH = re.compile(r"authentication (?:required|failed)|failed to authenticate|please sign in|"
                   r"not logged in|invalid credentials|login required|not authenticated", re.I)
_ID = re.compile(r"^[A-Za-z0-9_.:-]{1,160}$")
_TOOL_NAME = re.compile(r"^[a-z][a-z0-9_]{0,79}$")


class PhaseError(Exception):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _safe_blocker(response: str) -> str:
    # Preserve checkpoint paths and concise reasons without emitting common secrets.
    response = re.sub(r"(?i)\bBearer\s+\S+", "Bearer [REDACTED]", response)
    return re.sub(r"(?i)\b(api[_-]?key|access[_-]?token|secret|password)\s*[:=]\s*\S+", r"\1=[REDACTED]", response)


def _windows_job(process: Any) -> Any:
    """Keep invocation descendants owned even if the CLI exits before a child."""
    from ctypes import wintypes

    class Basic(ctypes.Structure):
        _fields_ = [("process_time", ctypes.c_longlong), ("job_time", ctypes.c_longlong),
                    ("flags", wintypes.DWORD), ("min_ws", ctypes.c_size_t), ("max_ws", ctypes.c_size_t),
                    ("active", wintypes.DWORD), ("affinity", ctypes.c_size_t),
                    ("priority", wintypes.DWORD), ("scheduling", wintypes.DWORD)]

    class Io(ctypes.Structure):
        _fields_ = [(name, ctypes.c_ulonglong) for name in ("ro", "wo", "oo", "rb", "wb", "ob")]

    class Extended(ctypes.Structure):
        _fields_ = [("basic", Basic), ("io", Io), ("process_memory", ctypes.c_size_t),
                    ("job_memory", ctypes.c_size_t), ("peak_process", ctypes.c_size_t),
                    ("peak_job", ctypes.c_size_t)]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    kernel.SetInformationJobObject.restype = wintypes.BOOL
    kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel.AssignProcessToJobObject.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    kernel.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    kernel.TerminateJobObject.restype = wintypes.BOOL
    kernel.QueryInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p,
                                                wintypes.DWORD, ctypes.c_void_p]
    kernel.QueryInformationJobObject.restype = wintypes.BOOL
    handle = kernel.CreateJobObjectW(None, None)
    if not handle:
        raise PhaseError("process_ownership_failed")
    info = Extended()
    info.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not kernel.SetInformationJobObject(handle, 9, ctypes.byref(info), ctypes.sizeof(info)):
        kernel.CloseHandle(handle)
        raise PhaseError("process_ownership_failed")
    if not kernel.AssignProcessToJobObject(handle, int(process._handle)):
        kernel.CloseHandle(handle)
        raise PhaseError("process_ownership_failed")
    return kernel, handle


def terminate_owned_process_tree(process: Any, job: Any = None) -> None:
    """Terminate and wait for this invocation's tree, never a process name."""
    if WINDOWS:
        if job is not None:
            _close_job(job)
        elif process.poll() is None:
            # Fallback for startup failure before an owned job could be established.
            result = subprocess.run(["taskkill.exe", "/PID", str(process.pid), "/T", "/F"],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    timeout=10, shell=False)
            if result.returncode and process.poll() is None:
                raise PhaseError("cleanup_failed")
    else:
        # start_new_session=True gives this invocation its own group, including children.
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        deadline = time.monotonic() + 10
        while _unix_group_running(process.pid):
            if time.monotonic() >= deadline:
                raise PhaseError("cleanup_failed")
            time.sleep(0.02)
    try:
        process.wait(timeout=10)
    except (subprocess.TimeoutExpired, OSError) as exc:
        raise PhaseError("cleanup_failed") from exc


def _close_job(job: Any) -> None:
    if job is not None:
        from ctypes import wintypes

        class Accounting(ctypes.Structure):
            _fields_ = [("user_time", ctypes.c_longlong), ("kernel_time", ctypes.c_longlong),
                        ("period_user_time", ctypes.c_longlong), ("period_kernel_time", ctypes.c_longlong),
                        ("page_faults", wintypes.DWORD), ("total", wintypes.DWORD),
                        ("active", wintypes.DWORD), ("terminated", wintypes.DWORD)]

        kernel, handle = job
        try:
            if not kernel.TerminateJobObject(handle, 1):
                raise PhaseError("cleanup_failed")
            deadline = time.monotonic() + 10
            while True:
                accounting = Accounting()
                if not kernel.QueryInformationJobObject(handle, 1, ctypes.byref(accounting),
                                                        ctypes.sizeof(accounting), None):
                    raise PhaseError("cleanup_failed")
                if not accounting.active:
                    break
                if time.monotonic() >= deadline:
                    raise PhaseError("cleanup_failed")
                time.sleep(0.02)
        finally:
            if not kernel.CloseHandle(handle):
                raise PhaseError("cleanup_failed")


def _unix_group_running(group: int) -> bool:
    # Linux can retain already terminated orphan zombies briefly. They cannot run
    # or retain pipes, and only their new parent can reap them.
    proc = Path("/proc")
    if proc.is_dir():
        for entry in proc.iterdir():
            if not entry.name.isdigit():
                continue
            try:
                fields = (entry / "stat").read_text().rsplit(")", 1)[1].split()
                if int(fields[2]) == group and fields[0] not in ("Z", "X"):
                    return True
            except (OSError, ValueError, IndexError):
                continue
        return False
    try:
        os.killpg(group, 0)
    except ProcessLookupError:
        return False
    return True


class EventState:
    def __init__(self, requested_model: str, repo: Path, verification_owner: str = "worker"):
        self.requested_model = requested_model
        self.repo = repo
        self.verification_owner = verification_owner
        self.init_seen = False
        self.terminal: dict[str, Any] | None = None
        self.observed_model: str | None = None
        self.conversation_id: str | None = None
        self.auth_seen = False
        self.blocked_tool_name: str | None = None

    def _conversation(self, value: Any) -> None:
        if value is None:
            return
        if not isinstance(value, str) or not _ID.fullmatch(value):
            raise PhaseError("invalid_metadata")
        if self.conversation_id and value != self.conversation_id:
            raise PhaseError("conversation_mismatch")
        self.conversation_id = value

    def consume(self, line: str) -> None:
        try:
            event = json.loads(line, parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
        except (ValueError, TypeError) as exc:
            raise PhaseError("malformed_ndjson") from exc
        if not isinstance(event, dict) or not isinstance(event.get("event"), str):
            raise PhaseError("malformed_event")
        kind = event["event"]
        if kind == "init":
            if self.init_seen or self.terminal is not None or not isinstance(event.get("init"), dict):
                raise PhaseError("invalid_init")
            self.init_seen = True
            self._conversation(event.get("conversation_id"))
            metadata = event["init"]
            if "model" in metadata:
                model = metadata["model"]
                if not isinstance(model, str) or not _ID.fullmatch(model):
                    raise PhaseError("invalid_metadata")
                self.observed_model = model
                if model != self.requested_model:
                    raise PhaseError("model_mismatch")
            if "cwd" in metadata:
                cwd = metadata["cwd"]
                if not isinstance(cwd, str) or Path(cwd).resolve() != self.repo:
                    raise PhaseError("workspace_mismatch")
        elif kind == "step_update":
            step = event.get("step_update")
            if not isinstance(step, dict) or self.terminal is not None:
                raise PhaseError("malformed_step")
            if step.get("subagent_info"):
                raise PhaseError("nested_agent_forbidden")
            name = step.get("tool_name", "")
            if name in ("invoke_subagent", "spawn_agent", "delegate_to_agent"):
                raise PhaseError("nested_agent_forbidden")
            info = step.get("tool_info")
            observed_tool = name or (info.get("name", "") if isinstance(info, dict) else "")
            safe_tool_name = (observed_tool if isinstance(observed_tool, str)
                              and _TOOL_NAME.fullmatch(observed_tool) else None)
            if info is not None:
                if not isinstance(info, dict):
                    raise PhaseError("malformed_step")
                error = info.get("error")
                if error is not None:
                    if not isinstance(error, dict):
                        raise PhaseError("malformed_step")
                    error_type = error.get("type", "")
                    message = error.get("message", "")
                    if not isinstance(error_type, str) or not isinstance(message, str):
                        raise PhaseError("malformed_step")
                    if any(word in error_type.lower() for word in ("permission", "approval", "denied")) or _DENIAL.search(message):
                        self.blocked_tool_name = safe_tool_name
                        raise PhaseError("permission_denied")
                    self.auth_seen |= bool(_AUTH.search(message))
            if self.verification_owner == "coordinator" and observed_tool in (
                    "run_command", "execute_command", "exec_command", "terminal", "bash", "shell"):
                self.blocked_tool_name = safe_tool_name
                raise PhaseError("command_execution_forbidden")
        elif kind == "result":
            result = event.get("result")
            if self.terminal is not None:
                raise PhaseError("duplicate_result")
            if not isinstance(result, dict) or not isinstance(result.get("status"), str) or not isinstance(result.get("response"), str):
                raise PhaseError("malformed_result")
            if result["status"] not in CLI_STATUSES:
                raise PhaseError("malformed_result")
            self._conversation(result.get("conversation_id"))
            self.auth_seen |= bool(_AUTH.search(str(result.get("error", ""))))
            self.terminal = result
        # Unknown well-formed event types are forward-compatible metadata.

    def diagnostic(self, line: str) -> None:
        # Only stderr notices and actual tool errors are inspected; normal tool/test
        # output containing "denied" is deliberately not treated as a denial.
        if _DENIAL.search(line):
            raise PhaseError("permission_denied")
        self.auth_seen |= bool(_AUTH.search(line))

    def usage(self) -> dict[str, int | float]:
        usage = self.terminal.get("usage", {}) if self.terminal else {}
        if not isinstance(usage, dict):
            raise PhaseError("invalid_metadata")
        output: dict[str, int | float] = {}
        for key in ("input_tokens", "output_tokens", "thinking_tokens", "cache_read_tokens", "total_tokens"):
            if key in usage:
                value = usage[key]
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                    raise PhaseError("invalid_metadata")
                output[key] = value
        return output


def run_phase(repo_root: str | Path, handoff_file: str | Path, model: str | None = None,
              effort: str = "high", timeout_seconds: float = 1800, *,
              executable: Sequence[str] | None = None,
              popen_factory: Callable[..., Any] | None = None,
              job_factory: Callable[[Any], Any] | None = None,
              config_path: str | Path | None = None,
              result_protocol: str = PROTOCOL, phase_index: int | None = None,
              evidence_path: str | None = None, required_checks: Sequence[str] = ()) -> dict[str, Any]:
    """Run one worker. Test injection changes process plumbing, never model policy."""
    started = time.monotonic()
    process = None
    job = None
    state = None
    exit_code = None
    failure = None
    worker_result = None
    writer_error = False
    threads: list[threading.Thread] = []
    stop = threading.Event()
    events: queue.Queue[tuple[str, str | None]] = queue.Queue(maxsize=128)
    try:
        try:
            config = load_config(DEFAULT_CONFIG if config_path is None else config_path)
        except WorkflowError as exc:
            raise PhaseError("invalid_config") from exc
        try:
            validate_runtime_model(config, "antigravity", model, effort)
        except WorkflowError as exc:
            raise PhaseError("unsupported_selection") from exc
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)) or not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
            raise PhaseError("invalid_timeout")
        repo, handoff = Path(repo_root).resolve(), Path(handoff_file).resolve()
        if not repo.is_dir() or not handoff.is_file():
            raise PhaseError("invalid_paths")
        if handoff.stat().st_size > MAX_HANDOFF_BYTES:
            raise PhaseError("handoff_too_large")
        try:
            content = handoff.read_text(encoding="utf-8-sig")
        except (UnicodeError, OSError) as exc:
            raise PhaseError("invalid_handoff") from exc
        if not content.strip():
            raise PhaseError("invalid_handoff")
        if result_protocol not in (PROTOCOL, PHASE_STATUS_PROTOCOL, "legacy"):
            raise PhaseError("unsupported_result_protocol")
        if result_protocol == PHASE_STATUS_PROTOCOL:
            if type(phase_index) is not int or phase_index < 1:
                raise PhaseError("invalid_result_context")
            if config["runtimes"]["antigravity"]["verification_owner"] != "worker":
                raise PhaseError("worker_verification_required")
        if result_protocol == PROTOCOL:
            try:
                validate_context(phase_index, evidence_path, required_checks)
            except WorkerResultError as exc:
                raise PhaseError("invalid_result_context") from exc
        command = list(executable) if executable is not None else [shutil.which("agy") or ""]
        if not command or not command[0]:
            raise PhaseError("cli_unavailable")
        verification_owner = config["runtimes"]["antigravity"]["verification_owner"]
        execution_mode = "auto" if verification_owner == "worker" else "accept-edits"
        command += ["--model", model, "--effort", effort, "--mode", execution_mode,
                    "--input-format", "stream-json", "--output-format", "stream-json", "--disable-slash-commands"]
        kwargs: dict[str, Any] = dict(cwd=str(repo), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="strict",
                                      bufsize=1, shell=False)
        if WINDOWS:
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            kwargs["start_new_session"] = True
        process = (popen_factory or subprocess.Popen)(command, **kwargs)
        if WINDOWS:
            job = (job_factory or _windows_job)(process)
        state = EventState(model, repo, verification_owner)
        deadline = started + timeout_seconds

        def put(kind: str, value: str | None = None) -> None:
            while not stop.is_set():
                try:
                    events.put((kind, value), timeout=0.05)
                    return
                except queue.Full:
                    continue

        def read_stream(stream: Any, kind: str, limit: int) -> None:
            try:
                while not stop.is_set():
                    line = stream.readline(limit + 1)
                    if not line:
                        break
                    if len(line) > limit:
                        put("error", "output_limit")
                        return
                    if line.strip():
                        put(kind, line)
            except (UnicodeError, OSError, ValueError):
                if not stop.is_set():
                    put("error", "stream_io_failed")
            finally:
                put(kind + "_eof")

        def write_handoff() -> None:
            try:
                payload = json.dumps({"event": "user", "message": {"content": content}}, ensure_ascii=False) + "\n"
                process.stdin.write(payload)
                process.stdin.flush()
            except (OSError, UnicodeError, ValueError):
                put("writer_error")
            finally:
                try:
                    process.stdin.close()
                except (OSError, ValueError):
                    pass
                put("writer_done")

        threads = [threading.Thread(target=read_stream, args=(process.stdout, "stdout", MAX_EVENT_CHARS), daemon=True),
                   threading.Thread(target=read_stream, args=(process.stderr, "stderr", MAX_DIAGNOSTIC_CHARS), daemon=True),
                   threading.Thread(target=write_handoff, daemon=True)]
        for thread in threads:
            thread.start()
        finished: set[str] = set()
        total_chars = 0
        while len(finished) < 3 or process.poll() is None:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise PhaseError("timeout")
            try:
                kind, value = events.get(timeout=min(0.1, remaining))
            except queue.Empty:
                continue
            if kind in ("stdout_eof", "stderr_eof", "writer_done"):
                finished.add(kind)
            elif kind == "error":
                raise PhaseError(value or "stream_io_failed")
            elif kind == "writer_error":
                writer_error = True
            else:
                total_chars += len(value or "")
                if total_chars > MAX_OUTPUT_CHARS:
                    raise PhaseError("output_limit")
                if kind == "stdout":
                    state.consume(value or "")
                else:
                    state.diagnostic(value or "")
        exit_code = process.wait(timeout=max(0.1, deadline - time.monotonic()))
        if not state.terminal:
            raise PhaseError("authentication_failed" if state.auth_seen else "missing_result")
        if exit_code != 0 or state.terminal["status"] != "SUCCESS":
            raise PhaseError("authentication_failed" if state.auth_seen else "cli_failed")
        if writer_error:
            raise PhaseError("handoff_io_failed")
        if state.auth_seen:
            raise PhaseError("authentication_failed")
        state.usage()  # Validate metadata before declaring completion.
        response = state.terminal["response"].strip()
        if result_protocol == "legacy":
            if response != "COMPLETED":
                if not response.startswith("BLOCKED: ") or not response[9:].strip() or len(response) > 2048 or "\n" in response or "\r" in response:
                    raise PhaseError("invalid_worker_response")
                failure = "worker_blocked"
        else:
            try:
                if result_protocol == PHASE_STATUS_PROTOCOL:
                    worker_result = validate_phase_status(state.terminal["response"], expected_phase_index=phase_index)
                else:
                    worker_result = validate_worker_result(state.terminal["response"], expected_phase_index=phase_index,
                        expected_evidence_path=evidence_path, required_check_ids=required_checks)
            except WorkerResultError as exc:
                raise PhaseError("invalid_worker_response") from exc
            if worker_result["status"] == "blocked":
                failure = "worker_blocked"
    except KeyboardInterrupt:
        failure = "interrupted"
    except PhaseError as exc:
        failure = exc.code
    except (OSError, ValueError, subprocess.SubprocessError):
        failure = "process_failed"
    finally:
        stop.set()
        if process is not None:
            try:
                if failure and failure != "worker_blocked":
                    terminate_owned_process_tree(process, job)
                    job = None
                elif job is not None:
                    # Kill-on-close also removes invocation-owned lingering descendants.
                    _close_job(job)
                    job = None
                if process.poll() is None:
                    process.wait(timeout=10)
                exit_code = process.poll()
            except (PhaseError, OSError, subprocess.SubprocessError):
                failure = "cleanup_failed"
            for thread in threads:
                thread.join(timeout=2)
            if any(thread.is_alive() for thread in threads):
                failure = "cleanup_failed"
            if not any(thread.is_alive() for thread in threads):
                for stream in (process.stdin, process.stdout, process.stderr):
                    try:
                        stream.close()
                    except (OSError, ValueError):
                        pass
    terminal = state.terminal if state else None
    if failure not in (None, "worker_blocked"):
        worker_result = None
    response = "COMPLETED" if failure is None else _safe_blocker(terminal["response"].strip()) if failure == "worker_blocked" and terminal else "BLOCKED: Antigravity " + failure.replace("_", " ")
    status = "COMPLETED" if failure is None else "BLOCKED"
    if worker_result is not None:
        status = worker_result["status"].upper()
        explanation = worker_result.get("blocker") if result_protocol == PHASE_STATUS_PROTOCOL else worker_result["summary"]
        response = status if status == "COMPLETED" else _safe_blocker(status + ": " + explanation)
    try:
        usage = state.usage() if state else {}
    except PhaseError:
        usage = {}
    value = {
        "runtime": "antigravity", "status": status,
        "response": response, "diagnostic_code": failure or (worker_result["status"] if worker_result else "completed"),
        "blocked_tool_name": state.blocked_tool_name if state else None,
        "requested_model": model, "requested_effort": effort,
        "observed_model": state.observed_model if state else None,
        "conversation_id": state.conversation_id if state else None,
        "elapsed_seconds": round(time.monotonic() - started, 3), "usage": usage,
        "cli_status": terminal.get("status") if terminal else None, "cli_exit_code": exit_code,
    }
    if result_protocol != "legacy":
        value["worker_result"] = worker_result
    return value


def result_exit_code(result: dict[str, Any]) -> int:
    return {"COMPLETED": 0, "VERIFICATION_REQUIRED": 2, "CHECKPOINT": 2}.get(result["status"], 1)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, help="Defaults to ../coding-agent/gemini-workflow-config.json relative to this script; explicit relative paths use the process working directory")
    parser.add_argument("--repo-root", required=True)
    parser.add_argument("--handoff-file", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--effort", required=True)
    parser.add_argument("--timeout-seconds", type=float, default=1800)
    parser.add_argument("--result-protocol", choices=(PROTOCOL, PHASE_STATUS_PROTOCOL, "legacy"), default=PROTOCOL)
    parser.add_argument("--phase-index", type=int)
    parser.add_argument("--evidence-path")
    parser.add_argument("--required-check", action="append", default=[])
    args = parser.parse_args(argv)
    result = run_phase(args.repo_root, args.handoff_file, args.model, args.effort, args.timeout_seconds,
                      config_path=args.config, result_protocol=args.result_protocol, phase_index=args.phase_index,
                      evidence_path=args.evidence_path, required_checks=args.required_check)
    # ASCII only: a Windows pipe takes the ANSI code page, which would fail on or corrupt worker text.
    print(json.dumps(result, ensure_ascii=True, allow_nan=False))
    return result_exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
