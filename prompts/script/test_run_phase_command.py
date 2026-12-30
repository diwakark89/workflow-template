"""Offline checks for coordinator-pinned phase command manifests."""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SPEC = importlib.util.spec_from_file_location("phase_command", Path(__file__).with_name("run-phase-command.py"))
assert SPEC and SPEC.loader
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)


class PhaseCommandTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="phase commands ")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.folder = self.root / "workflow-invocations/attempt-1"
        self.folder.mkdir(parents=True)
        self.manifest = self.folder / "commands.json"
        self.data = {"schema_version": 1, "repo_root": str(self.root), "phase_index": 7,
                     "commands": {"focused": {"argv": [sys.executable, "-c", "pass"],
                                               "cwd": "app", "env": {}}}}
        (self.root / "app").mkdir()

    def save(self):
        raw = json.dumps(self.data, ensure_ascii=False).encode()
        self.manifest.write_bytes(raw)
        return hashlib.sha256(raw).hexdigest()

    def load(self, digest=None, command="focused", path=None):
        return runner.load_command(path or self.manifest, digest or self.save(), command, self.root)

    def test_tamper_rejected_before_process(self):
        digest = self.save()
        self.manifest.write_bytes(self.manifest.read_bytes() + b" ")
        with mock.patch.object(runner.subprocess, "Popen") as process:
            with self.assertRaisesRegex(runner.CommandError, "manifest_hash_mismatch"):
                runner.run_command(self.manifest, digest, "focused", repo_root=self.root)
            process.assert_not_called()

    def test_unknown_schema_keys_and_values_rejected(self):
        mutations = [lambda d: d.update(extra=True), lambda d: d.update(schema_version=True),
                     lambda d: d.update(phase_index=0), lambda d: d.update(repo_root=str(self.root.parent)),
                     lambda d: d["commands"]["focused"].update(extra=True),
                     lambda d: d["commands"]["focused"].update(argv=[]),
                     lambda d: d["commands"]["focused"].update(argv=["python", "bad\x00arg"]),
                     lambda d: d["commands"]["focused"].update(env={"TOKEN": "private"}),
                     lambda d: d["commands"]["focused"].update(env={"PATH": "bad\x00path"}),
                     lambda d: d["commands"].update({"BAD": d["commands"]["focused"]})]
        original = json.dumps(self.data)
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                self.data = json.loads(original)
                mutate(self.data)
                with self.assertRaises(runner.CommandError):
                    self.load()

    def test_unknown_command_and_invalid_hash_rejected(self):
        with self.assertRaisesRegex(runner.CommandError, "unknown_command"):
            self.load(command="unapproved")
        for digest in ["a" * 63, "A" * 64, "not-a-hash"]:
            with self.subTest(digest=digest), self.assertRaises(runner.CommandError):
                self.load(digest=digest)

    def test_duplicate_json_keys_rejected(self):
        raw = b'{"schema_version":1,"schema_version":1}'
        self.manifest.write_bytes(raw)
        with self.assertRaisesRegex(runner.CommandError, "invalid_manifest"):
            self.load(hashlib.sha256(raw).hexdigest())

    def test_invalid_unselected_command_also_rejected(self):
        self.data["commands"]["other"] = {"argv": [sys.executable], "cwd": "../../..", "env": {}}
        with self.assertRaises(runner.CommandError):
            self.load()

    def test_manifest_path_resolving_to_alias_rejected_without_symlink_privileges(self):
        digest = self.save()
        resolved = Path.resolve

        def resolve_path(path, *args, **kwargs):
            return self.folder / "alias.json" if path == self.manifest else resolved(path, *args, **kwargs)

        with mock.patch.object(Path, "resolve", resolve_path), self.assertRaises(runner.CommandError):
            self.load(digest)

    def test_manifest_wrong_location_and_relative_path_rejected(self):
        digest = self.save()
        for path in [Path("commands.json"), self.root / "commands.json",
                     self.folder / "nested/commands.json"]:
            with self.subTest(path=path), self.assertRaises(runner.CommandError):
                self.load(digest, path=path)

    def test_outside_absolute_and_missing_cwd_rejected(self):
        for cwd in ["../../..", str(self.root), "missing"]:
            with self.subTest(cwd=cwd):
                self.data["commands"]["focused"]["cwd"] = cwd
                with self.assertRaises(runner.CommandError):
                    self.load()

    def test_symlink_escape_rejected(self):
        link = self.root / "app/outside"
        try:
            link.symlink_to(self.root.parent, target_is_directory=True)
        except OSError as exc:
            self.skipTest(f"Symlink unavailable: {exc.winerror if hasattr(exc, 'winerror') else exc.errno}")
        self.data["commands"]["focused"]["cwd"] = "app/outside"
        with self.assertRaises(runner.CommandError):
            self.load()

    def test_exact_argv_cwd_env_and_shell_false(self):
        argv = [sys.executable, "-c", "pass", "a b", "Grüße", "literal;not-shell"]
        self.data["commands"]["focused"].update(argv=argv, env={"PATH": "pinned path", "TEMP": "owned"})
        process = mock.Mock()
        process.wait.return_value = 19
        with mock.patch.object(runner.subprocess, "Popen", return_value=process) as factory, \
                mock.patch.object(runner.adapter, "_windows_job", return_value=None), \
                mock.patch.object(runner.adapter, "terminate_owned_process_tree"):
            self.assertEqual(runner.run_command(self.manifest, self.save(), "focused", repo_root=self.root), 19)
        args, kwargs = factory.call_args
        self.assertEqual(args[0], argv)
        self.assertEqual(kwargs["cwd"], self.root / "app")
        self.assertIs(kwargs["shell"], False)
        self.assertEqual(kwargs["env"]["PATH"], "pinned path")
        self.assertEqual(kwargs["env"]["TEMP"], "owned")
        self.assertEqual(kwargs["env"].get("SYSTEMROOT"), os.environ.get("SYSTEMROOT"))
        self.assertNotIn("stdout", kwargs)

    def test_interrupt_cleans_owned_child(self):
        process = mock.Mock()
        process.wait.side_effect = KeyboardInterrupt
        with mock.patch.object(runner.subprocess, "Popen", return_value=process), \
                mock.patch.object(runner.adapter, "_windows_job", return_value=None), \
                mock.patch.object(runner.adapter, "terminate_owned_process_tree") as cleanup:
            with self.assertRaises(KeyboardInterrupt):
                runner.run_command(self.manifest, self.save(), "focused", repo_root=self.root)
        cleanup.assert_called_once_with(process, None)

    def test_cli_rejects_extra_or_abbreviated_arguments(self):
        for extra in [["--extra", "never-print-this"], ["--comm", "focused"]]:
            with contextlib.redirect_stderr(io.StringIO()) as error:
                code = runner.main(["--manifest", str(self.manifest), "--manifest-sha256", self.save(),
                                    "--command", "focused", *extra])
            self.assertEqual(code, 1)
            self.assertNotIn("never-print-this", error.getvalue())
            self.assertIn("invalid_arguments", error.getvalue())

    def test_real_local_command_preserves_unicode_and_nonzero_exit(self):
        output = self.folder / "output.json"
        script = "import json,os,pathlib,sys;pathlib.Path(sys.argv[1]).write_text(json.dumps([sys.argv[2:],os.getcwd(),os.environ['TEMP']]),encoding='utf-8');sys.exit(23)"
        self.data["commands"]["focused"].update(
            argv=[sys.executable, "-c", script, str(output), "two words", "Grüße"],
            env={"TEMP": str(self.folder)})
        self.assertEqual(runner.run_command(self.manifest, self.save(), "focused", repo_root=self.root), 23)
        result = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(result, [["two words", "Grüße"], str(self.root / "app"), str(self.folder)])

    def test_errors_do_not_echo_manifest_values(self):
        self.data["commands"]["focused"]["env"] = {"TOKEN": "never-print-this"}
        digest = self.save()
        with mock.patch.object(runner, "repository_root", return_value=self.root), contextlib.redirect_stderr(io.StringIO()) as error:
            code = runner.main(["--manifest", str(self.manifest), "--manifest-sha256", digest, "--command", "focused"])
        self.assertEqual(code, 1)
        self.assertNotIn("never-print-this", error.getvalue())
        self.assertIn("invalid_manifest", error.getvalue())


if __name__ == "__main__":
    unittest.main()
