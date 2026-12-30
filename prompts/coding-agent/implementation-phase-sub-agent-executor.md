# Coordinate sequential implementation phases

Select → dispatch one worker → wait → record. The worker owns implementation, verification, evidence
and cleanup. Trust terminal status under `phase-status-v1` and leave the verification evidence in the worker report.

## Start a run

Supply the approved Markdown plan in the invocation:

```text
PLAN_MD_PATH: <path/to/approved-phased-implementation-plan.md>
```

Use the active checkout root (`git rev-parse --show-toplevel`). Find the worker template beside this
prompt and the helpers in `../script/` relative to that directory. For pasted text, use the checkout's
`prompts/coding-agent/` and `prompts/script/` directories. Resolve relative run inputs against the checkout root.

The helper uses the adjacent `.json` tracker and the single-runtime settings file matching the plan's
runtime (`prompts/coding-agent/chatgpt-workflow-config.json` for `codex`,
`prompts/coding-agent/claude-workflow-config.json` for `claude`, or
`prompts/coding-agent/gemini-workflow-config.json` for `antigravity`). Pass `WORKFLOW_CONFIG_PATH` explicitly
with `--config` whenever running a non-`codex` plan (or any alternate single-runtime config). Supply
`TRACKER_JSON_PATH` only when the approved plan uses a different tracker path. A positive `MAX_PHASES` limits
the phases selected in this run. With no limit, continue until complete or blocked. Check the limit before each
selection. Ask for the plan path if it is missing or ambiguous. Never mix models or runtimes across configs.

Follow applicable repository instructions (for example root and nested `AGENTS.md`) and authoritative
architecture/documentation entry points. Use the relevant plan sections to confirm the selected phase's exact
approved scope before dispatch. Treat the plan, templates, and routing settings as read-only.
Use [manual dispatch](../README.md#manual-dispatch-and-recording) in the workflow README for explicit
`compact-json-v1` or `legacy` requests or a `manual` result from preparation.

## Prepare, dispatch, and record

In invocation-owned scratch, create `inputs.json` with `command_bindings` mapping tools to verified pinned argv
prefixes and `environment_overrides` containing only explicit nonsecret values. Use optional `invocation_notes` for
approvals or material facts absent from the plan. Use a fresh assignment path and the plan's exact checks and evidence path.

```text
python -B <script-dir>/phase_invocation.py prepare --repo-root <repo-root> --plan <PLAN_MD_PATH> --inputs <inputs.json> --assignment <assignment.json>
```

Add `--tracker` or `--config` for the corresponding override. `complete` ends the run, `blocked` stops at the
reported phase, and `manual` hands off to the README. On an unresolved tool binding, verify the authorized
toolchain and prepare again. For other preflight failures, record blocked only if the selected pending row is
unambiguous, using the README's guarded tracker update. Diagnose invalid or ambiguous trackers before writing.

Check the advertised native spawn and event-wait capabilities. Dispatch by the returned `runtime`.

- `codex`: launch one fresh worker with a unique task name, the returned `model` and `reasoning_effort`, and
  `fork_turns="none"`.
- `claude`: launch one fresh worker with the Agent tool (general-purpose, no fork, one agent only). Set `model`
  to the alias of the returned model ID (`claude-opus-5-5` → `opus`, `claude-sonnet-5-5` → `sonnet`,
  `claude-haiku-5-5` → `haiku`) and `effort` to the returned `reasoning_effort`
  (`high`; this workflow explicitly requires it). An ID with no alias blocks the phase. Do not use worktree
  isolation. After launching, wait for the completion notification; do not poll or message the worker.
- `antigravity` (Gemini): `phase_invocation.py prepare` returns `manual`; invoke
  `python -B <script-dir>/run-antigravity-phase.py --config <WORKFLOW_CONFIG_PATH> ...` using
  `gemini-workflow-config.json` and the README's external launch flow.

Either way, tell it to read `implementation-plan-phase-exec.md` and the returned `assignment_path` and
execute exactly that phase. Supply only those two absolute paths as context. An unavailable exact selection
blocks the phase.

Use event waits for terminal completion. Keep the wait quiet and handle user steering, approvals,
cancellation, genuine lifecycle failures, and higher-priority app requirements as they arise.

Send the raw worker reply as UTF-8 on stdin with EOF. For a confirmed lifecycle failure with no reply, send
empty stdin and retain the failure reason for the report.

```text
python -B <script-dir>/phase_invocation.py record --assignment <assignment.json>
```

The helper validates the result and guards the status write against drift. After recorded completion, select
again within the run limit. Stop on a blocker or recording error, including a stale assignment. A blocked row
may return to pending only after explicit user remediation/resume and verification of the approved change and exact row.

Report the completed count, any actionable blocker, and the commit, push, and deployment state.
