# Portable phased implementation workflow

See the repository root [README.md](../README.md) for the complete overview, architecture diagrams, adoption guide,
and documentation templates.

Copy the grouped `coding-agent/` and `script/` directories (plus this README and, if adapting to a project,
`template-adaptation-prompt.md`) into a target project—for example under that project's `prompts/` directory.
The package is self-contained: no original-project paths, global agent definitions or external template
repository are required.

Use these path meanings consistently:

- `PROMPTS_ROOT`: the copied `prompts/` directory.
- `WORKFLOW_DIR`: `<PROMPTS_ROOT>/coding-agent` (prompts, tracker template and `workflow-config.json`).
- `SCRIPT_DIR`: `<PROMPTS_ROOT>/script` (Python validator, external runner and offline unit tests).
- `WORKFLOW_CONFIG_PATH`: defaults to `<WORKFLOW_DIR>/workflow-config.json`.

## Files

| File | Purpose |
| --- | --- |
| [coding-agent/implementation-phase-create-prompt.md](coding-agent/implementation-phase-create-prompt.md) | Discover project conventions and create a decision-complete plan plus tracker |
| [coding-agent/implementation-phase-sub-agent-executor.md](coding-agent/implementation-phase-sub-agent-executor.md) | Coordinate sequential fresh workers and independent acceptance |
| [coding-agent/implementation-plan-phase-exec.md](coding-agent/implementation-plan-phase-exec.md) | Immutable single-phase worker contract |
| [coding-agent/phased-implementation-execution-tracker.json](coding-agent/phased-implementation-execution-tracker.json) | Empty format template, not a feature tracker |
| [coding-agent/workflow-config.json](coding-agent/workflow-config.json) | Versioned runtime/model registry, routing defaults and check ownership |
| [script/workflow_config.py](script/workflow_config.py) | Shared offline configuration/artifact validation and pure state/freeze helpers |
| [script/run-antigravity-phase.py](script/run-antigravity-phase.py) | Fresh external CLI phase transport with strict completion and cleanup |
| [script/test_workflow_config.py](script/test_workflow_config.py) | Offline configuration, artifact, portability and coordinator-contract tests |
| [script/test_run_antigravity_phase.py](script/test_run_antigravity_phase.py) | Fake/local-process adapter tests without providers |
| [template-adaptation-prompt.md](template-adaptation-prompt.md) | Prompt for adapting this workflow into another project while preserving existing files |
| [README.md](README.md) | This workflow package guide |

Keep `coding-agent/` and `script/` together. Python 3.11+ and only its standard library are required for the
scripts/tests. Actual orchestration also needs native Codex spawning capabilities and, for configured external
phases, an installed/authenticated `agy` CLI supporting the documented headless protocol. Project build/test
tools come from that project's own manifests and instructions; this package installs none.

## 1. Copy and validate

Keep project instructions, documentation, design guides, database policy and tests authoritative. The planner
discovers their real locations; it does not require a named component or documentation/E2E directory.

From any working directory, with the actual copied path substituted:

```text
python -B <SCRIPT_DIR>/workflow_config.py
python -B -m unittest discover -s <SCRIPT_DIR> -p "test_*.py" -v
```

Paths containing spaces must be passed as individually quoted arguments, not concatenated shell code.
The default settings file resolves to `../coding-agent/workflow-config.json` relative to `workflow_config.py`,
independent of the current directory. An explicit relative `--config` path follows the process working
directory; orchestration normalizes it against `REPO_ROOT` and passes an absolute path. Do not paste
angle-bracket placeholders into executable commands.

The offline suite launches fake/local Python children only. It does not invoke `agy`, authenticate, modify
credentials, call providers, install dependencies, or prove live native/external model access.

## 2. Configure routing

`coding-agent/workflow-config.json` (`schema_version` `1`) has exactly these top-level objects:

- `runtimes`: `codex` and `antigravity`, each with a nonempty unique model allowlist and `verification_owner`
  (`worker` or `coordinator`).
- `routing.frontend`: `low`, `medium` and `high` runtime/model references.
- `routing.non_frontend`: `critical_or_complex`, `mechanical`, `bounded` and `fallback` runtime/model references.

References must point to an allowed model in their runtime. Changing this file is an explicit operator action,
never a worker action or automatic fallback. Only these two runtimes are implemented. Registered model slugs
may be changed without editing prompts/helper code, but must also be supported by the actual selected runtime.
No registry entry proves availability; native tool metadata and authenticated `agy` models are checked at dispatch.

Shipped defaults:

| Classification | Runtime | Model | Checks |
| --- | --- | --- | --- |
| Frontend low/medium, including cleanup | `antigravity` | `gemini-3.8-flash-high` | `coordinator` |
| Frontend high, including critical frontend changes | `codex` | `gpt-6.1-terra` | `worker`, plus coordinator verification |
| Non-frontend critical/complex or uncertain | `codex` | `gpt-6.1-sol` | `worker`, plus coordinator verification |
| Non-frontend small fully specified pattern work | `codex` | `gpt-6-luna` | `worker`, plus coordinator verification |
| Other eligible bounded integrations/fixes/docs | `codex` | `gpt-6.1-terra` | `worker`, plus coordinator verification |

New assignments require `high` reasoning; unsupported effort/model capability blocks rather than downgrades.
Frontend ownership takes precedence over the non-frontend risk rules. Server-side guarantees keep their backend
owner. Complexity is the maximum labelled core task, not file count or routine tests/docs. These are configurable
project defaults, not comparative model performance guarantees. The orchestrator's model is not changed.

Role defaults select NEW plan assignments. Existing trackers retain their exact selections when defaults
change; keep their models registered to validate those artifacts. No retrospective reclassification or metadata
rewrite occurs. Relevant runtime allowlist/check ownership is frozen during a phase and its continuation.

## 3. Create the plan

Read `coding-agent/implementation-phase-create-prompt.md` and supply:

```text
REPO_ROOT: <absolute project root>
WORKFLOW_DIR: <absolute coding-agent directory>
SCRIPT_DIR: <optional; defaults to WORKFLOW_DIR/../script>
SOURCE_PLAN_PATH: <requirements or source implementation plan path>
OUTPUT_PLAN_PATH: <optional distinct output Markdown path>
WORKFLOW_CONFIG_PATH: <optional settings path>
FEATURE_SCOPE: <optional approved boundaries>
```

This authorizes creating both the Markdown and paired JSON after the plan audit passes, not implementing the
feature. If output is omitted, follow an existing project convention; otherwise save a distinct phased-plan
file beside the source. The tracker defaults to the same basename with `.json`. Protect the source and unrelated
outputs. Missing material decisions must be resolved before saving, not delegated to phase workers.

The tracker template is `[]` because phases are generated dynamically. A complete illustrative entry is:

```json
[
  {
    "index": 1,
    "phase": "### Phase 1 — Frontend profile query and form",
    "status": "pending",
    "execution": {
      "runtime": "antigravity",
      "model": "gemini-3.8-flash-high",
      "reasoning_effort": "high",
      "complexity": "medium",
      "reason": "A standard form and query reuse established API and UI patterns, selecting the configured medium frontend model."
    }
  }
]
```

Mirror the five values exactly in a phase's **Execution model** section using literal backticks, for example:

```markdown
- `runtime`: `antigravity`
- `model`: `gemini-3.8-flash-high`
- `reasoning_effort`: `high`
- `complexity`: `medium`
- `reason`: `A standard form and query reuse established API and UI patterns, selecting the configured medium frontend model.`
```

Include **Verification ownership** separately, and label every core list item under **Implementation tasks** with
`[low]`, `[medium]` or `[high]`. Use the exact section labels in the planner template; see test fixtures for
small valid artifacts.

Validate saved outputs:

```text
python -B <SCRIPT_DIR>/workflow_config.py --config <settings-path> --plan <plan-path> --tracker <tracker-path>
```

The CLI emits one JSON result and exits `0` for `VALID` or `1` for `INVALID`. `--plan` and `--tracker` must be
paired. Without them it validates settings only. It checks strict JSON/config references, contiguous
indices/statuses, verbatim headings, execution formats, Markdown mirrors and maximum task complexity. It masks
fenced examples when parsing plan sections. It does not classify semantic ownership/risk, discover test
commands, check live model access, run tests or edit files. Those remain planner/coordinator responsibilities.

## 4. Execute sequentially

Read `coding-agent/implementation-phase-sub-agent-executor.md` with `REPO_ROOT`, `WORKFLOW_DIR`, `SCRIPT_DIR`
(optional), `PLAN_MD_PATH` and `TRACKER_JSON_PATH`, plus optional settings, phase limit and checkpoint directory.
The coordinator reads the immutable worker template and builds a fresh complete handoff for each phase. No
prompt input bindings are edited on disk.

Native explicit assignments use the available native spawning tool with exact model/effort and no inherited
history when overriding. With `collaboration.spawn_agent` use `fork_turns="none"`. Entirely absent execution
uses guaranteed parent inheritance; full-history forks never combine with overrides. Missing capabilities block.

For external phases the coordinator writes a temporary complete UTF-8 handoff and passes arguments separately:

```text
python -B <SCRIPT_DIR>/run-antigravity-phase.py --config <settings-path> --repo-root <project-root> --handoff-file <temporary-file> --model <selected-model> --effort high --timeout-seconds 1800
```

Existing authentication and permissions apply. The helper uses argument arrays, `shell=False`, explicit selection,
accept-edits mode, NDJSON stdin and streaming JSON output. No blanket bypass, interactive login, persistent
conversation continuation, global setting change or provider substitution is added. Remove handoffs after use.

With coordinator-owned verification the worker uses file tools only; the coordinator performs prerequisite,
acceptance and checkpoint-boundary commands. `COMPLETED` says only the worker's assigned implementation finished.
With worker-owned verification the worker also runs its required commands; the coordinator still inspects scope
and independently verifies acceptance evidence. Required missing/skipped/denied checks never become passes.

The helper reports `runtime`, `status`, `response`, `diagnostic_code`, `requested_model`/`requested_effort`,
`observed_model` when available, `conversation_id`, `elapsed_seconds`, `usage` and CLI status/exit. Helper exit
`0` requires CLI exit `0`, terminal `SUCCESS`, exact `COMPLETED` and no protocol/auth/permission issue. `BLOCKED`
returns exit `1` and preserves concise worker/checkpoint responses. It does not accept file presence as completion
or infer actual effort. Observed command tools under coordinator-owned checks are rejected, but this transport
is not an OS sandbox. Parent diff/scope/acceptance review is always required. On timeout/interruption it waits
for its owned tree to terminate; a cleanup failure stops the run. It never kills unrelated processes by name.

## Checkpoints, compatibility and status ownership

- One worker is active at a time, including at most ONE fresh checkpoint continuation per phase. Default
  checkpoint directory is `checkpoints` beneath the plan's parent; the coordinator supplies the exact authorized
  path. Freeze selected entry, runtime/model/effort/complexity, verification owner and applicable settings.
- A file-only worker's checkpoint is provisional until coordinator boundary checks pass. A bounded prerequisite
  repair checkpoints before consumer work and consumes the same continuation allowance as a context-limit stop.
  Another checkpoint or settings drift blocks rather than adds retries or escalates models.
- Entirely absent `execution` retains native inheritance. Complete old `model`/`reasoning_effort`/`reason`
  objects retain native dispatch, provided both `runtime` and `complexity` are absent. They do not need task
  labels or retrospective complexity classification. Null/partial/new contradictory objects are errors, not
  inheritance.
- The coordinator alone re-reads and safely saves tracker status. `with_phase_status` is a PURE helper returning
  a deep copy; it writes nothing and requires `acceptance_verified=True` for completion. Preserve routing,
  unknown metadata and all other entries, compare concurrent changes, and confirm readback. Never skip an
  earlier pending/blocked phase or automatically reset blocked to pending.
- A validator/helper result proves only what it observes. Keep offline/static checks, live dispatch, actual
  feature acceptance, browser/database checks and deployment evidence separate. Report requested settings
  separately from observed metadata; unavailable actual identity is unverified, not self-certified.

No feature execution, provider login, credentials, services, packages, commits, pushes, deployments or personal
agent changes are performed by copying or validating this package. Actual phase work requires an approved plan
and execution request. Protocol reference: [Antigravity headless documentation](https://antigravity.google/docs/cli/headless/).
