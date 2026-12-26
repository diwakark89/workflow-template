"""Offline contract tests; these do not prove live provider/model routing."""
from __future__ import annotations

import contextlib
import ctypes
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

SPEC = importlib.util.spec_from_file_location("antigravity_phase", Path(__file__).with_name("run-antigravity-phase.py"))
assert SPEC and SPEC.loader
adapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(adapter)
from workflow_config import load_config
TEST_MODEL = load_config()["runtimes"]["antigravity"]["models"][0]


def run_adapter(*args, **kwargs):
    kwargs.setdefault("model", TEST_MODEL)
    return adapter.run_phase(*args, **kwargs)


def lines(*events):
    return "".join(json.dumps(event, ensure_ascii=False) + "\n" for event in events)


def result(response="COMPLETED", status="SUCCESS", **extra):
    return {"event": "result", "result": {"status": status, "response": response,
            "conversation_id": "conversation-1", **extra}}


def step(**extra):
    return {"event": "step_update", "step_update": {"state": "DONE", "step_type": "tool", **extra}}


class RetainedInput(io.StringIO):
    def close(self):
        self.recorded = self.getvalue()
        super().close()


class FakeProcess:
    def __init__(self, output, stderr="", returncode=0):
        self.stdin = RetainedInput()
        self.stdout = io.StringIO(output)
        self.stderr = io.StringIO(stderr)
        self.returncode = returncode
        self.pid = 7654321
        self.waits = []

    def poll(self):
        return self.returncode

    def wait(self, timeout=None):
        self.waits.append(timeout)
        return self.returncode


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        self.handoff = self.repo / "handoff.txt"
        self.handoff.write_text("Implement only the disposable fixture.\nReturn COMPLETED.", encoding="utf-8")

    def invoke(self, output=None, stderr="", returncode=0, **kwargs):
        self.process = FakeProcess(lines(result()) if output is None else output, stderr, returncode)
        self.factory = mock.Mock(return_value=self.process)
        with mock.patch.object(adapter, "terminate_owned_process_tree") as cleanup:
            value = run_adapter(self.repo, self.handoff, executable=["fake-agy"],
                                      popen_factory=self.factory, job_factory=lambda _: None, **kwargs)
            self.cleanup_call = cleanup.call_args
        return value

    def assert_blocked(self, code, output=None, **kwargs):
        value = self.invoke(output, **kwargs)
        self.assertEqual(value["status"], "BLOCKED", value)
        self.assertEqual(value["diagnostic_code"], code, value)
        self.assertTrue(value["response"].startswith("BLOCKED: "))
        return value

    def test_success_exact_argv_and_metadata(self):
        init = {"event": "init", "conversation_id": "conversation-1", "init": {
                "model": TEST_MODEL, "cwd": str(self.repo)}}
        value = self.invoke(lines(init, result(" COMPLETED\n", usage={"input_tokens": 12, "output_tokens": 3})))
        self.assertEqual(value["status"], "COMPLETED", value)
        self.assertEqual(value["observed_model"], TEST_MODEL)
        self.assertEqual(value["requested_effort"], "high")
        self.assertNotIn("observed_effort", value)
        self.assertEqual(value["usage"], {"input_tokens": 12, "output_tokens": 3})
        args, kwargs = self.factory.call_args
        self.assertEqual(args[0], ["fake-agy", "--model", TEST_MODEL, "--effort", "high",
            "--mode", "accept-edits", "--input-format", "stream-json", "--output-format",
            "stream-json", "--disable-slash-commands"])
        self.assertIs(kwargs["shell"], False)
        self.assertEqual(kwargs["cwd"], str(self.repo.resolve()))
        self.assertNotIn("-p", args[0])
        self.assertNotIn("--skip-permissions", args[0])
        self.assertNotIn("--continue", args[0])
        self.assertIsNone(self.cleanup_call)

    def test_unicode_long_handoff_uses_one_stdin_event_and_eof(self):
        text = 'Quoted "implementation" — 中文, Grüße 😀\n' * 20000
        self.handoff.write_text(text, encoding="utf-8")
        value = self.invoke()
        self.assertEqual(value["status"], "COMPLETED")
        self.assertEqual(json.loads(self.process.stdin.recorded), {"event": "user", "message": {"content": text}})
        self.assertEqual(len(self.process.stdin.recorded.splitlines()), 1)
        self.assertTrue(self.process.stdin.closed)
        self.assertNotIn(text[:30], str(self.factory.call_args))

    def test_blocked_checkpoint_preserved(self):
        response = "BLOCKED: checkpoint written at .tmp/checkpoint-1.md; continue with the same phase selection."
        value = self.assert_blocked("worker_blocked", lines(result(response)))
        self.assertEqual(value["response"], response)

    def test_secret_in_blocker_is_redacted(self):
        value = self.assert_blocked("worker_blocked", lines(result("BLOCKED: api_key=do-not-log password=hunter2")))
        self.assertNotIn("do-not-log", json.dumps(value))
        self.assertNotIn("hunter2", json.dumps(value))

    def test_permission_error_blocks_even_with_success(self):
        denied = step(tool_name="run_command", tool_info={"error": {
            "type": "PERMISSION_DENIED", "message": "approval was denied"}})
        self.assert_blocked("permission_denied", lines(denied, result()))

    def test_stderr_soft_denial_blocks_exit_zero(self):
        self.assert_blocked("permission_denied", stderr="tool call soft-denied by permission policy\n")

    def test_access_denied_and_soft_denied_tool_errors_block(self):
        for error in [{"type": "SOFT_DENIED", "message": "user action unavailable"},
                      {"type": "ToolError", "message": "Access is denied"}]:
            self.assert_blocked("permission_denied", lines(step(tool_info={"error": error}), result()))

    def test_ordinary_tool_output_denied_is_not_permission_failure(self):
        output = step(tool_name="view_file", tool_info={"output": "test authorization denied expected: PASS"})
        self.assertEqual(self.invoke(lines(output, result()))["status"], "COMPLETED")

    def test_coordinator_owned_checks_reject_observed_command_tools(self):
        self.assert_blocked("command_execution_forbidden", lines(step(tool_name="run_command"), result()))
        self.assert_blocked("command_execution_forbidden", lines(step(tool_info={"name": "execute_command"}), result()))

    def test_custom_model_and_worker_owned_checks_follow_explicit_config(self):
        config = load_config()
        configured_model = "custom-external-model"
        config["runtimes"]["antigravity"]["models"].append(configured_model)
        config["runtimes"]["antigravity"]["verification_owner"] = "worker"
        path = self.repo / "custom-settings.json"
        path.write_text(json.dumps(config), encoding="utf-8")
        init = {"event": "init", "init": {"model": configured_model}}
        value = self.invoke(lines(init, step(tool_name="run_command"), result()), model=configured_model, config_path=path)
        self.assertEqual(value["status"], "COMPLETED", value)
        self.assertEqual(value["observed_model"], configured_model)
        self.assertEqual(self.factory.call_args[0][0][2], configured_model)

    def test_invalid_or_missing_config_blocks_before_launch(self):
        path = self.repo / "bad-settings.json"
        path.write_text('{"schema_version":99}', encoding="utf-8")
        for candidate in (path, self.repo / "missing.json"):
            self.assert_blocked("invalid_config", config_path=candidate)
            self.factory.assert_not_called()

    def test_cli_accepts_config_without_forwarding_it_to_provider(self):
        path = self.repo / "settings.json"
        path.write_text(json.dumps(load_config()), encoding="utf-8")
        stream = io.StringIO()
        fake = FakeProcess(lines(result()))
        with contextlib.redirect_stdout(stream), mock.patch.object(adapter.subprocess, "Popen", return_value=fake) as spawn, mock.patch.object(adapter, "_windows_job", return_value=None), mock.patch.object(adapter.shutil, "which", return_value="fake-agy"):
            code = adapter.main(["--repo-root", str(self.repo), "--handoff-file", str(self.handoff), "--model", TEST_MODEL, "--effort", "high", "--config", str(path)])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(stream.getvalue())["status"], "COMPLETED")
        self.assertNotIn("--config", spawn.call_args[0][0])
        self.assertNotIn(str(path), spawn.call_args[0][0])

    def test_authentication_failure_is_sanitized(self):
        value = self.assert_blocked("authentication_failed", "", stderr="Authentication required; secret=never-print\n", returncode=1)
        self.assertNotIn("never-print", json.dumps(value))

    def test_authentication_diagnostic_cannot_be_masked_by_success(self):
        self.assert_blocked("authentication_failed", stderr="Please sign in\n")

    def test_cli_failure_with_success_terminal_blocks(self):
        self.assert_blocked("cli_failed", returncode=2)

    def test_non_success_terminal_blocks(self):
        self.assert_blocked("cli_failed", lines(result(status="ERROR")))

    def test_unknown_terminal_status_is_blocked_and_not_echoed(self):
        value = self.assert_blocked("malformed_result", lines(result(status="secret raw terminal output")))
        self.assertIsNone(value["cli_status"])
        self.assertNotIn("secret raw terminal output", json.dumps(value))

    def test_missing_terminal(self):
        self.assert_blocked("missing_result", "")

    def test_malformed_ndjson_and_nan_do_not_leak(self):
        for text in ('secret raw malformed', '{"event":"result","secret":NaN}'):
            with self.subTest(text=text):
                value = self.assert_blocked("malformed_ndjson", text + "\n")
                self.assertNotIn("secret raw malformed", json.dumps(value))

    def test_invalid_event_shapes(self):
        for event, code in [([], "malformed_event"), ({"event": 3}, "malformed_event"),
                             ({"event": "result", "result": []}, "malformed_result"),
                             ({"event": "result", "result": {"status": "SUCCESS"}}, "malformed_result"),
                             ({"event": "step_update", "step_update": []}, "malformed_step"),
                             (step(tool_info={"error": "oops"}), "malformed_step")]:
            with self.subTest(event=event):
                self.assert_blocked(code, lines(event))

    def test_duplicate_result_and_step_after_terminal(self):
        self.assert_blocked("duplicate_result", lines(result(), result()))
        self.assert_blocked("malformed_step", lines(result(), step()))

    def test_init_model_mismatch_blocks(self):
        value = self.assert_blocked("model_mismatch", lines({"event": "init", "init": {"model": "other-model"}}, result()))
        self.assertEqual(value["observed_model"], "other-model")

    def test_missing_observed_model_is_not_invented(self):
        self.assertIsNone(self.invoke()["observed_model"])

    def test_init_duplicate_cwd_and_conversation_mismatch(self):
        init = {"event": "init", "conversation_id": "different", "init": {}}
        self.assert_blocked("invalid_init", lines(init, init, result()))
        self.assert_blocked("conversation_mismatch", lines(init, result()))
        self.assert_blocked("workspace_mismatch", lines({"event": "init", "init": {"cwd": str(self.repo / "elsewhere")}}))

    def test_nested_agents_block(self):
        for event in [step(subagent_info={"id": "child"}), step(tool_name="spawn_agent")]:
            self.assert_blocked("nested_agent_forbidden", lines(event, result()))

    def test_worker_response_contract(self):
        for response in ["Done", "COMPLETED plus prose", "BLOCKED: ", "BLOCKED: first\nsecond", ""]:
            with self.subTest(response=response):
                self.assert_blocked("invalid_worker_response", lines(result(response)))

    def test_invalid_usage(self):
        for usage in [[], {"total_tokens": -1}, {"input_tokens": True}, {"output_tokens": "secret"}]:
            self.assert_blocked("invalid_metadata", lines(result(usage=usage)))

    def test_unsupported_selection_never_launches(self):
        for fields in [{"model": "gpt-6.1-terra"}, {"effort": "medium"}, {"model": "gemini-3.8-flash-low"}]:
            self.assert_blocked("unsupported_selection", **fields)
            self.factory.assert_not_called()

    def test_invalid_timeout_never_launches(self):
        for timeout in [0, -1, float("nan"), float("inf"), True]:
            self.assert_blocked("invalid_timeout", timeout_seconds=timeout)
            self.factory.assert_not_called()

    def test_invalid_handoff_and_paths(self):
        self.handoff.write_bytes(b"\xff")
        self.assert_blocked("invalid_handoff")
        self.handoff.write_text(" ", encoding="utf-8")
        self.assert_blocked("invalid_handoff")
        self.handoff.unlink()
        self.assert_blocked("invalid_paths")

    def test_missing_cli_and_spawn_failure(self):
        with mock.patch.object(adapter.shutil, "which", return_value=None):
            value = run_adapter(self.repo, self.handoff)
        self.assertEqual(value["diagnostic_code"], "cli_unavailable")
        with mock.patch.object(adapter.subprocess, "Popen", side_effect=OSError("secret raw error")):
            value = run_adapter(self.repo, self.handoff, executable=["fake-agy"])
        self.assertEqual(value["diagnostic_code"], "process_failed")
        self.assertNotIn("secret raw error", json.dumps(value))

    def test_capture_and_handoff_limits(self):
        with mock.patch.object(adapter, "MAX_EVENT_CHARS", 20):
            self.assert_blocked("output_limit", "x" * 30 + "\n")
        with mock.patch.object(adapter, "MAX_HANDOFF_BYTES", 2):
            self.assert_blocked("handoff_too_large")
        with mock.patch.object(adapter, "MAX_OUTPUT_CHARS", 10):
            self.assert_blocked("output_limit", lines(result()))

    def test_keyboard_interrupt_invokes_owned_cleanup_and_waits(self):
        with mock.patch.object(adapter.EventState, "consume", side_effect=KeyboardInterrupt):
            self.assert_blocked("interrupted")
        self.assertIsNotNone(self.cleanup_call)
        self.assertTrue(self.process.waits or self.process.poll() is not None)

    def test_cleanup_failure_cannot_report_completion(self):
        process = FakeProcess("malformed\n")
        with mock.patch.object(adapter, "terminate_owned_process_tree", side_effect=adapter.PhaseError("cleanup_failed")):
            value = run_adapter(self.repo, self.handoff, executable=["fake-agy"],
                    popen_factory=lambda *args, **kwargs: process, job_factory=lambda _: None)
        self.assertEqual(value["diagnostic_code"], "cleanup_failed")

    def test_cli_stdout_is_one_structured_result(self):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            code = adapter.main(["--repo-root", str(self.repo), "--handoff-file", str(self.handoff),
                                  "--model", "invalid", "--effort", "high"])
        self.assertEqual(code, 1)
        self.assertEqual(len(stream.getvalue().splitlines()), 1)
        self.assertEqual(json.loads(stream.getvalue())["diagnostic_code"], "unsupported_selection")


class RealLocalProcessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        self.handoff = self.repo / "handoff.txt"
        self.handoff.write_text('"Unicode 中文 😀"\n' * 40000, encoding="utf-8")
        self.child = self.repo / "fake_agy.py"

    def run_child(self, script, timeout=5):
        self.child.write_text('import sys\nsys.stdin.reconfigure(encoding="utf-8")\n' + script.replace('__TEST_MODEL__', TEST_MODEL), encoding="utf-8")
        self.processes = []

        def capture(*args, **kwargs):
            process = subprocess.Popen(*args, **kwargs)
            self.processes.append(process)
            return process

        return run_adapter(self.repo, self.handoff, executable=[sys.executable, str(self.child)],
                                 popen_factory=capture, timeout_seconds=timeout)

    def test_real_pipe_drains_stderr_and_receives_complete_stdin_eof(self):
        value = self.run_child('''import json, sys
sys.stderr.write(("ordinary diagnostic\\n" * 10000)); sys.stderr.flush()
event = json.loads(sys.stdin.read())
assert event["event"] == "user" and "中文" in event["message"]["content"]
print(json.dumps({"event":"init", "init":{"model":"__TEST_MODEL__"}}), flush=True)
print(json.dumps({"event":"result", "result":{"status":"SUCCESS", "response":"COMPLETED", "usage":{"input_tokens":len(event["message"]["content"])}}}), flush=True)
''')
        self.assertEqual(value["status"], "COMPLETED", value)
        self.assertEqual(value["usage"]["input_tokens"], len(self.handoff.read_text(encoding="utf-8")))
        self.assertIsNotNone(self.processes[0].poll())

    def test_timeout_kills_root_and_descendant_before_return(self):
        value = self.run_child('''import json, subprocess, sys, time
from pathlib import Path
child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
Path("descendant.pid").write_text(str(child.pid))
print(json.dumps({"event":"init", "init":{"model":"__TEST_MODEL__"}}), flush=True)
sys.stdin.read()
time.sleep(60)
''', timeout=1.2)
        self.assertEqual(value["diagnostic_code"], "timeout", value)
        self.assertIsNotNone(self.processes[0].poll())
        pid = int((self.repo / "descendant.pid").read_text())
        if adapter.WINDOWS:
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel.OpenProcess.restype = ctypes.c_void_p
            handle = kernel.OpenProcess(0x1000, False, pid)
            if handle:
                code = ctypes.c_ulong()
                self.assertTrue(kernel.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(code)))
                kernel.CloseHandle(ctypes.c_void_p(handle))
                self.assertNotEqual(code.value, 259, "descendant still active after adapter returned")
        else:
            self.assertFalse(adapter._unix_group_running(self.processes[0].pid))

    def test_terminal_result_without_exit_times_out_and_cleans_up(self):
        value = self.run_child('''import json, sys, time
sys.stdin.read()
print(json.dumps({"event":"result", "result":{"status":"SUCCESS", "response":"COMPLETED"}}), flush=True)
time.sleep(60)
''', timeout=0.6)
        self.assertEqual(value["diagnostic_code"], "timeout", value)
        self.assertIsNotNone(self.processes[0].poll())

    def test_timeout_unblocks_writer_when_child_never_reads_large_stdin(self):
        value = self.run_child('''import time
time.sleep(60)
''', timeout=0.6)
        self.assertEqual(value["diagnostic_code"], "timeout", value)
        self.assertIsNotNone(self.processes[0].poll())

    def test_interrupt_real_process_tree_cleanup(self):
        original = adapter.EventState.consume

        def interrupted(state, line):
            original(state, line)
            raise KeyboardInterrupt

        with mock.patch.object(adapter.EventState, "consume", interrupted):
            value = self.run_child('''import json, sys, time
sys.stdin.read()
print(json.dumps({"event":"init", "init":{}}), flush=True)
time.sleep(60)
''')
        self.assertEqual(value["diagnostic_code"], "interrupted", value)
        self.assertIsNotNone(self.processes[0].poll())

    def test_cleanup_already_exited_process(self):
        process = subprocess.Popen([sys.executable, "-c", "pass"],
                    **({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if adapter.WINDOWS else {"start_new_session": True}))
        process.wait(timeout=5)
        adapter.terminate_owned_process_tree(process)
        self.assertIsNotNone(process.poll())


if __name__ == "__main__":
    unittest.main()
