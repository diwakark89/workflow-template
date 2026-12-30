# Portable phased implementation workflow

See the repository root [README.md](../README.md) for the complete overview, architecture diagrams, adoption guide,
and documentation templates.

The three prompts under `coding-agent/` guide planning, coordination, and execution by one fresh worker per phase.
The scripts under `script/` validate artifacts offline, prepare/record native phase invocations, verify worker
results, and transport explicitly selected external or manifest-pinned commands.

## Canonical layout and path meanings

```text
prompts/                                      PROMPTS_ROOT
  README.md                                   This workflow package guide
  template-adaptation-prompt.md               Prompt to adapt this package into another repo
  documentation-adaptation-prompt.md          Prompt to adapt the templates and write documentation
  ai-chat/                                    Optional brainstorming & TDD handoff prompts
    brainstorming-feature.md
    tdd-handoff.md
  coding-agent/                               WORKFLOW_DIR
    implementation-phase-create-prompt.md
    implementation-phase-sub-agent-executor.md
    implementation-plan-phase-exec.md
    phased-implementation-execution-tracker.json
    chatgpt-workflow-config.json              Default CLI config (native Codex only)
    claude-workflow-config.json               Native Claude only
    gemini-workflow-config.json               Gemini / Antigravity only
  script/                                     SCRIPT_DIR
    phase_invocation.py
    workflow_config.py
    worker_result.py
    run-antigravity-phase.py
    run-phase-command.py
    test_workflow_config.py
    test_worker_result.py
    test_run_antigravity_phase.py
    test_run_phase_command.py
```

`PROMPTS_ROOT` defaults to `<REPO_ROOT>/prompts`. Set `WORKFLOW_DIR = PROMPTS_ROOT/coding-agent` and
`SCRIPT_DIR = PROMPTS_ROOT/script`. Each run uses a single **single-runtime** settings file matching the
active coding agent (`chatgpt-workflow-config.json` → `codex`, `claude-workflow-config.json` → `claude`,
`gemini-workflow-config.json` → `antigravity`). Never mix models or runtimes across configs.
Prompts resolve prompt and template files from `WORKFLOW_DIR` and Python helpers from `SCRIPT_DIR`.
Repository-relative inputs resolve against `REPO_ROOT`.

Python 3.11+ and its standard library are sufficient for all offline checks and scripts. Live execution
additionally needs the selected native worker capability (`codex` or `claude`) or an installed/authenticated
Antigravity CLI (`agy`) supporting the [headless streaming protocol](https://antigravity.google/docs/cli/headless/).
An allowlist does not prove access; unsupported selections block.

## 1. Validate the package

From the repository root:

```powershell
python -B prompts/script/workflow_config.py
python -B prompts/script/workflow_config.py --config prompts/coding-agent/chatgpt-workflow-config.json
python -B prompts/script/workflow_config.py --config prompts/coding-agent/claude-workflow-config.json
python -B prompts/script/workflow_config.py --config prompts/coding-agent/gemini-workflow-config.json
python -B -m unittest discover -s prompts/script -p "test_*.py" -v
```

From another working directory, use individually quoted absolute script paths. `workflow_config.py` and
`phase_invocation.py` default `--config` via `__file__` to `SCRIPT_DIR/../coding-agent/chatgpt-workflow-config.json`;
`run-antigravity-phase.py` defaults `--config` to `SCRIPT_DIR/../coding-agent/gemini-workflow-config.json`.
An explicitly relative `--config` passed to the standalone validator resolves against the process working
directory. The prompts resolve settings overrides against `REPO_ROOT`. Sibling Python imports stay inside
`SCRIPT_DIR`; no global `PYTHONPATH` or duplicate settings are required.

Offline tests use disposable Markdown/JSON fixtures, fake providers, and local Python subprocesses only.
Portability tests copy the canonical allowlist (excluding archives and unrelated prompts) and exercise it
from multiple caller directories including paths with spaces and Unicode.

## 2. Configure routing

Settings files use `schema_version: 1`, a `runtimes` registry containing **exactly one** runtime, and
`routing` rules:

- `runtimes`: **exactly one** of `codex`, `claude`, or `antigravity`, with a nonempty unique model allowlist
  and `verification_owner` (`worker` or `coordinator`). Multi-runtime configs are rejected with
  `multiple_runtimes_not_allowed`. `codex` and `claude` are native runtimes dispatched by `phase_invocation.py`;
  `antigravity` is external (`run-antigravity-phase.py`). Routing may reference only the file's sole runtime.
- `routing.frontend`: `low`, `medium`, and `high` runtime/model references.
- `routing.non_frontend`: `critical_or_complex`, `mechanical`, `bounded`, and `fallback` runtime/model references.

Changing a settings file is an explicit operator action—never a worker action or automatic fallback. Model slugs
may be updated without editing prompts or helpers, provided the selected runtime actually supports them.

### ChatGPT / Codex settings (`coding-agent/chatgpt-workflow-config.json`)

Defines only native `codex` (`verification_owner: "worker"`). Default CLI config for `workflow_config.py` and
`phase_invocation.py`:

| Classification | Runtime | Model |
| --- | --- | --- |
| Frontend `low` | `codex` | `gpt-6-luna` |
| Frontend `medium` | `codex` | `gpt-6.1-terra` |
| Frontend `high` | `codex` | `gpt-6.2-sol` |
| Non-frontend `critical_or_complex` or `fallback` | `codex` | `gpt-6.3-astra` |
| Non-frontend `mechanical` | `codex` | `gpt-6-luna` |
| Non-frontend `bounded` | `codex` | `gpt-6.1-terra` |

### Claude settings (`coding-agent/claude-workflow-config.json`)

Defines only native `claude` (`verification_owner: "worker"`):

| Classification | Model ID | Agent `model` alias |
| --- | --- | --- |
| Frontend `low` | `claude-haiku-5-5` | `haiku` |
| Frontend `medium` or `high` | `claude-sonnet-5-5` | `sonnet` |
| Non-frontend `critical_or_complex` or `fallback` | `claude-opus-5-5` | `opus` |
| Non-frontend `mechanical` | `claude-haiku-5-5` | `haiku` |
| Non-frontend `bounded` | `claude-sonnet-5-5` | `sonnet` |

### Gemini / Antigravity settings (`coding-agent/gemini-workflow-config.json`)

Defines only external `antigravity` (`verification_owner: "worker"`). Default CLI config for
`run-antigravity-phase.py`. Allowlist also includes `gemini-4-hydrogen`:

| Classification | Runtime | Model |
| --- | --- | --- |
| Frontend `low` | `antigravity` | `gemini-helium` |
| Frontend `medium` or `high` | `antigravity` | `gemini-4-neon` |
| Non-frontend `critical_or_complex` or `fallback` | `antigravity` | `gemini-4-carbon` |
| Non-frontend `mechanical` | `antigravity` | `gemini-helium` |
| Non-frontend `bounded` | `antigravity` | `gemini-4-neon` |

## Quiet orchestration and trusted worker completion

New plans opt in to `phase-status-v1` with a literal top-level line outside code fences:

```text
Worker result protocol: phase-status-v1
```

Under `phase-status-v1`:

- Verification is **worker-owned** (`verification_owner: "worker"`). The worker implements, runs all required
  checks, writes detailed evidence to its assigned `evidence_path`, and cleans up owned resources.
- The worker's final reply is **exactly one JSON object** (no Markdown/prose, at most 1,024 UTF-8 bytes) with:
  - `phase_index`: positive integer matching the assigned phase.
  - `status`: `"completed"` or `"blocked"`.
  - `blocker`: `null` when completed; otherwise a nonempty message (≤ 400 characters) naming the needed action.
- `phase_invocation.py prepare` validates artifacts, selects the first pending phase, freezes settings and
  contract, resolves tool bindings via `materialize_phase_contract`, and writes an assignment JSON.
- `phase_invocation.py record` validates the raw worker reply on stdin via `worker_result.py` and updates the
  tracker via the pure guarded helper `with_phase_status(..., worker_result=result, expected_entry=frozen_entry)`.

## Explicit `compact-json-v1` compatibility

For plans that explicitly use `Worker result protocol: compact-json-v1`:

- Reply is one JSON object (at most 4,096 UTF-8 bytes) with seven fields: `protocol`, `phase_index`, `status`
  (`completed`, `verification_required`, `blocked`, or `checkpoint`), `evidence_path`, `checks`, `summary`, and
  `blocker`.
- `worker_result.py` validates strict JSON (no duplicate keys, nonfinite values, prose, or secret leakage).
- Under coordinator-owned compatibility, the worker edits files only and returns `verification_required`; the
  coordinator runs checks before calling `with_phase_status(..., acceptance_verified=True)`.

## 3. Create the plan

Read [coding-agent/implementation-phase-create-prompt.md](coding-agent/implementation-phase-create-prompt.md)
and supply `SOURCE_PLAN_PATH` (required), plus optional `FEATURE_SCOPE` and `WORKFLOW_CONFIG_PATH`.

The planner discovers repository instructions, architecture docs, component boundaries, database policy, and
exact build/test commands from live manifests, then writes both the phased Markdown plan and paired JSON tracker.
Every core list item under **Implementation tasks** carries `[low]`, `[medium]`, or `[high]`. Each phase under
`phase-status-v1` includes **Execution model**, **Verification ownership**, **Worker handoff**, and **Worker contract**.

Validate saved outputs:

```powershell
python -B prompts/script/workflow_config.py --config <settings-path> --plan <plan-path> --tracker <tracker-path>
```

## 4. Execute sequentially

Read [coding-agent/implementation-phase-sub-agent-executor.md](coding-agent/implementation-phase-sub-agent-executor.md)
and supply `PLAN_MD_PATH` (plus optional `TRACKER_JSON_PATH`, `WORKFLOW_CONFIG_PATH`, and `MAX_PHASES`).

For native `phase-status-v1` phases:

```powershell
python -B prompts/script/phase_invocation.py prepare --repo-root <repo-root> --plan <plan-path> --inputs <inputs.json> --assignment <assignment.json>
# Dispatch one fresh worker (codex with fork_turns="none", or claude Agent tool with model alias and effort="high")
# Pipe raw worker reply UTF-8 stdin to record:
python -B prompts/script/phase_invocation.py record --assignment <assignment.json>
```

### Manual dispatch and recording

Use this path for explicit `compact-json-v1` or `legacy` runs, or when `phase_invocation.py prepare` returns
`manual`:

1. Validate with `workflow_config.py --config <settings-path> --plan <plan-path> --tracker <tracker-path>`.
2. Resolve the first `pending` entry (never skip an earlier `blocked` row) and freeze it with
   `workflow_config.freeze_phase`.
3. Materialize tool bindings and environment overrides with `workflow_config.materialize_phase_contract` when
   the plan defines a fenced `**Worker contract**`.
4. Dispatch one fresh worker (native `codex`/`claude` with no history, or external via `run-antigravity-phase.py`).
5. Validate the worker reply with `worker_result.py` (for JSON protocols) or exact `COMPLETED` / `BLOCKED: ...`
   (for `legacy`).
6. Re-read the tracker, apply the pure guarded update:
   - `phase-status-v1`: `with_phase_status(..., worker_result=result, expected_entry=frozen_entry)`
   - `compact-json-v1` / `legacy`: `with_phase_status(..., acceptance_verified=True, expected_entry=frozen_entry)`
     (or `status="blocked"` on failure/blocker)
   Write back safely and confirm readback.

### External adapter launch (`run-antigravity-phase.py`)

For external `antigravity`-routed phases, write a temporary UTF-8 handoff outside tracked files and run:

```powershell
python -B prompts/script/run-antigravity-phase.py --config <settings-path> --repo-root <repo-root> --handoff-file <handoff-file> --model <selected-model> --effort high --result-protocol <phase-status-v1|compact-json-v1|legacy> --timeout-seconds 1800
```

Remove the temporary handoff afterward. Existing Antigravity sign-in and permissions apply; no blanket bypass,
interactive login, conversation continuation, or provider substitution is performed.

### Hash-pinned manifest command runner (`run-phase-command.py`)

When an external worker needs to execute reviewed commands under worker-owned verification, the coordinator
writes a SHA-256 hash-pinned manifest at:

```text
<repo-root>/workflow-invocations/<attempt>/commands.json
```

Invoke commands strictly through:

```powershell
python -B prompts/script/run-phase-command.py --manifest <abs-manifest-path> --manifest-sha256 <64-char-hex-sha256> --command <command-id>
```

`run-phase-command.py` validates exact path containment inside `repo_root` (no symlinks/aliases escaping),
SHA-256 digest match, strict JSON schema (no duplicate keys or secret-like env vars), `shell=False`, and
owned-process-tree cleanup on interrupt.

## Explicit compact/legacy checkpoint and acceptance compatibility

- **Absent `execution`:** Retains native parent inheritance without retrospective task labels.
- **Legacy 3-field (`model`, `reasoning_effort`, `reason`):** Retains native `codex` dispatch when both
  `runtime` and `complexity` are absent.
- **New 5-field (`runtime`, `model`, `reasoning_effort`, `complexity`, `reason`):** Required for all new plans;
  partial, `null`, or contradictory objects are errors.
- **Checkpoints:** Under `compact-json-v1` and `legacy`, allow at most **one** fresh continuation per phase
  (shared between prerequisite repairs and context-limit checkpoints). Under `phase-status-v1`, a terminal
  incomplete checkpoint reports `blocked` and awaits explicit user remediation/resume.
- **Purity & evidence:** `with_phase_status` never writes files or skips unfinished earlier phases. Keep
  offline checks, live dispatch, feature acceptance, and deployment evidence separate.

No feature execution, provider login, credentials, services, packages, commits, pushes, or deployments are
performed by copying or validating this package.
