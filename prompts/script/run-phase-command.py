#!/usr/bin/env python3
"""Run one coordinator-reviewed, hash-pinned phase command without a shell.

This helper grants no permissions and is not an OS sandbox. The coordinator
owns the manifest, its exact temporary CLI permission rules, and acceptance.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
from typing import Any

SPEC = importlib.util.spec_from_file_location("phase_command_process_owner", Path(__file__).with_name("run-antigravity-phase.py"))
assert SPEC and SPEC.loader
adapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(adapter)

ID = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
DIGEST = re.compile(r"^[0-9a-f]{64}$")
MAX_MANIFEST_BYTES = 1024 * 1024


class CommandError(Exception):
    pass


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise CommandError("invalid_arguments")


def repository_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _string(value: Any, *, nonempty: bool = True) -> bool:
    return isinstance(value, str) and "\0" not in value and (bool(value) or not nonempty)


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise CommandError("invalid_manifest")
        result[key] = value
    return result


def load_command(manifest: Path, digest: str, command: str, repo_root: Path) -> tuple[list[str], Path, dict[str, str]]:
    if not isinstance(digest, str) or not DIGEST.fullmatch(digest):
        raise CommandError("invalid_manifest_hash")
    if not isinstance(command, str) or not ID.fullmatch(command):
        raise CommandError("invalid_command_id")
    root = repo_root.resolve(strict=True)
    try:
        if not manifest.is_absolute():
            raise CommandError("invalid_manifest_path")
        resolved = manifest.resolve(strict=True)
        parts = resolved.relative_to(root).parts
        if (manifest != resolved or len(parts) != 3 or
                parts[0] != "workflow-invocations" or
                parts[-1] != "commands.json" or not resolved.is_file()):
            raise CommandError("invalid_manifest_path")
        with resolved.open("rb") as stream:
            raw = stream.read(MAX_MANIFEST_BYTES + 1)
    except (OSError, ValueError, RuntimeError) as exc:
        raise CommandError("invalid_manifest_path") from exc
    if len(raw) > MAX_MANIFEST_BYTES:
        raise CommandError("invalid_manifest")
    if hashlib.sha256(raw).hexdigest() != digest:
        raise CommandError("manifest_hash_mismatch")
    try:
        data = json.loads(raw, object_pairs_hook=_unique_object)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise CommandError("invalid_manifest") from exc
    if (not isinstance(data, dict) or set(data) != {"schema_version", "repo_root", "phase_index", "commands"} or
            type(data["schema_version"]) is not int or data["schema_version"] != 1 or
            type(data["phase_index"]) is not int or data["phase_index"] < 1 or
            not _string(data["repo_root"]) or not Path(data["repo_root"]).is_absolute() or
            Path(data["repo_root"]) != root or
            not isinstance(data["commands"], dict) or not data["commands"]):
        raise CommandError("invalid_manifest")
    validated: dict[str, tuple[list[str], Path, dict[str, str]]] = {}
    for name, entry in data["commands"].items():
        if (not ID.fullmatch(name) or not isinstance(entry, dict) or set(entry) != {"argv", "cwd", "env"} or
                not isinstance(entry["argv"], list) or not entry["argv"] or
                not all(_string(arg) for arg in entry["argv"]) or
                not _string(entry["cwd"]) or Path(entry["cwd"]).is_absolute() or
                not isinstance(entry["env"], dict) or not set(entry["env"]) <= {"PATH", "TEMP", "TMP"} or
                not all(_string(value, nonempty=False) for value in entry["env"].values())):
            raise CommandError("invalid_manifest")
        try:
            cwd = (root / entry["cwd"]).resolve(strict=True)
            cwd.relative_to(root)
            if not cwd.is_dir():
                raise CommandError("invalid_command_cwd")
        except (OSError, ValueError, RuntimeError) as exc:
            raise CommandError("invalid_command_cwd") from exc
        validated[name] = (entry["argv"], cwd, entry["env"])
    if command not in validated:
        raise CommandError("unknown_command")
    return validated[command]


def run_command(manifest: Path, digest: str, command: str, *, repo_root: Path | None = None) -> int:
    argv, cwd, overrides = load_command(manifest, digest, command, repo_root or repository_root())
    environment = os.environ.copy()
    environment.update(overrides)
    process = None
    job = None
    try:
        process = subprocess.Popen(argv, cwd=cwd, env=environment, shell=False,
                                   **({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
                                      if adapter.WINDOWS else {"start_new_session": True}))
        if adapter.WINDOWS:
            job = adapter._windows_job(process)
        return process.wait()
    except OSError as exc:
        raise CommandError("command_start_failed") from exc
    except adapter.PhaseError as exc:
        raise CommandError(exc.code) from exc
    finally:
        if process is not None:
            try:
                adapter.terminate_owned_process_tree(process, job)
            except adapter.PhaseError as exc:
                raise CommandError(exc.code) from exc


def _interrupted(signum: int, frame: Any) -> None:
    raise KeyboardInterrupt


def main(argv: list[str] | None = None) -> int:
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--command", required=True)
    previous = signal.signal(signal.SIGTERM, _interrupted)
    try:
        args = parser.parse_args(argv)
        return run_command(args.manifest, args.manifest_sha256, args.command)
    except CommandError as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("BLOCKED: interrupted", file=sys.stderr)
        return 130
    finally:
        signal.signal(signal.SIGTERM, previous)


if __name__ == "__main__":
    sys.exit(main())
