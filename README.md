# workflow-template

A self-contained, portable **phased implementation workflow** for coding agents paired with **business-feature documentation templates**. Copy it into any repository to turn requirements into decision-complete phased plans, validate routing and artifacts offline, coordinate sequential fresh workers with independent acceptance, and document features consistently.

This repository contains no application code, installs no packages, and depends only on Python 3.11+'s standard library for its scripts and offline tests.

---

## Repository Structure

```text
workflow-template/
├── README.md                                          # Complete guide (this file)
├── prompts/
│   ├── README.md                                      # Workflow package reference
│   ├── template-adaptation-prompt.md                  # Prompt to adapt this package into another repo
│   ├── coding-agent/
│   │   ├── implementation-phase-create-prompt.md      # Planner prompt: create plan + tracker
│   │   ├── implementation-phase-sub-agent-executor.md # Coordinator prompt: sequential execution
│   │   ├── implementation-plan-phase-exec.md          # Immutable single-phase worker contract
│   │   ├── phased-implementation-execution-tracker.json # Empty tracker template ([])
│   │   └── workflow-config.json                       # Schema v1 runtime/model registry & routing
│   └── script/
│       ├── workflow_config.py                         # Offline config/artifact validator & helpers
│       ├── run-antigravity-phase.py                   # Headless Antigravity CLI phase runner
│       ├── test_workflow_config.py                    # Config, artifact, portability & contract tests
│       └── test_run_antigravity_phase.py              # Fake/local-process adapter tests
└── templates/
    ├── README.md                                      # Template index
    └── features/
        ├── feature-readme-template.md                 # Parent business-feature README template
        ├── sub-feature-template.md                    # Focused sub-feature slice template
        ├── code-touch-map-template.md                 # Implementation-backed change-routing map
        └── cross-component-flow-template.md           # Cross-boundary business flow template
```

Consistent path names used throughout the workflow:

| Variable | Meaning |
| --- | --- |
| `PROMPTS_ROOT` | Directory containing `coding-agent/` and `script/` (for example `<target-repo>/prompts`) |
| `WORKFLOW_DIR` | `<PROMPTS_ROOT>/coding-agent` |
| `SCRIPT_DIR` | `<PROMPTS_ROOT>/script` (defaults to `WORKFLOW_DIR/../script`) |
| `WORKFLOW_CONFIG_PATH` | Defaults to `<WORKFLOW_DIR>/workflow-config.json` |

Keep `coding-agent/` and `script/` together whenever copying this package.

---

## Prerequisites

- **Offline validation & tests:** Python 3.11+ (standard library only). No third-party packages are required.
- **Live orchestration (when executing phases):**
  - Native Codex spawning capabilities (for `codex`-routed phases or native inheritance).
  - An installed and authenticated `agy` CLI supporting the documented headless streaming protocol (for `antigravity`-routed phases). See the [Antigravity headless documentation](https://antigravity.google/docs/cli/headless/).
- **Project checks:** Build, lint, and test tools come from the target project's own manifests and instructions; this template installs none.

---

## Quick Start & Validation

Run all commands from the repository root (or substitute the absolute path to `prompts/script/` from any working directory):

```powershell
# 1. Validate default config discovery (resolves ../coding-agent/workflow-config.json)
python -B prompts/script/workflow_config.py

# 2. Validate an explicit config path
python -B prompts/script/workflow_config.py --config prompts/coding-agent/workflow-config.json

# 3. Validate a saved phased plan and paired JSON tracker
python -B prompts/script/workflow_config.py --config prompts/coding-agent/workflow-config.json --plan <plan.md> --tracker <tracker.json>

# 4. Run the full offline unit test suite
python -B -m unittest discover -s prompts/script -p "test_*.py" -v
```

Notes:
- Quote paths individually when they contain spaces.
- `workflow_config.py` prints a single JSON line and exits `0` for `VALID` or `1` for `INVALID`.
- `--config` defaults to `../coding-agent/workflow-config.json` relative to `workflow_config.py`, independent of the current working directory. An explicit relative `--config` path resolves against the process working directory; orchestration normalizes it against `REPO_ROOT` and passes an absolute path.
- `--plan` and `--tracker` must be passed together.
- The offline unit test suite uses fake/local Python child processes only. It does **not** invoke `agy`, authenticate, call providers, install dependencies, or prove live model availability.

---

## Workflow Lifecycle

The workflow separates **planning**, **structural validation**, **single-phase execution**, and **independent acceptance**. A worker response alone never marks a phase complete in the tracker.

```mermaid
flowchart TD
    Start["Requirements or Source Plan"] --> Adopt["Copy or Adapt Package into Target Repo"]
    Adopt --> Plan["Create Phased Plan + Tracker<br/>(implementation-phase-create-prompt.md)"]
    Plan --> Validate["Validate Offline<br/>(workflow_config.py --plan --tracker)"]
    Validate -->|INVALID| Plan
    Validate -->|VALID| Select["Select First Pending Phase & Freeze Selection<br/>(implementation-phase-sub-agent-executor.md)"]
    Select --> Dispatch{"Configured Runtime"}
    Dispatch -->|codex / native| Native["Spawn Fresh Native Worker<br/>(no history for overrides)"]
    Dispatch -->|antigravity| External["Invoke run-antigravity-phase.py<br/>(fresh agy headless process)"]
    Native --> Result{"Worker Response"}
    External --> Result
    Result -->|"BLOCKED: checkpoint written"| CPCheck{"Continuation Available<br/>(max 1 per phase)?"}
    CPCheck -->|Yes + boundary checks pass| Select
    CPCheck -->|No or drift detected| Blocked["Mark Phase blocked & Stop"]
    Result -->|"BLOCKED: reason"| Blocked
    Result -->|COMPLETED| Accept["Coordinator Scope Review &<br/>Independent Acceptance Checks"]
    Accept -->|Failed| Blocked
    Accept -->|Passed| Update["Update Tracker via Pure Helper<br/>(with_phase_status, acceptance_verified=True)"]
    Update --> More{"More Pending Phases<br/>within MAX_PHASES?"}
    More -->|Yes| Select
    More -->|No| Done["Workflow Run Complete"]
```

---

## Routing Defaults & Configuration

Configuration lives in [`prompts/coding-agent/workflow-config.json`](prompts/coding-agent/workflow-config.json) (`schema_version`: `1`) and has two top-level objects:

- `runtimes`: `codex` and `antigravity`, each with a nonempty, unique `models` allowlist and a `verification_owner` (`"worker"` or `"coordinator"`).
- `routing`:
  - `frontend`: `low`, `medium`, and `high` runtime/model references.
  - `non_frontend`: `critical_or_complex`, `mechanical`, `bounded`, and `fallback` runtime/model references.

Every routing reference must point to an allowed model in its target runtime. Changing `workflow-config.json` is always an explicit operator action—never a worker action or automatic fallback.

### Routing Decision Flow

```mermaid
flowchart TD
    Task["Phase with Core Tasks Labelled<br/>[low] / [medium] / [high]"] --> Complexity["Phase Complexity = Max Labelled Core Task"]
    Complexity --> Owner{"Primary Ownership<br/>Frontend?"}
    Owner -->|Yes| FeLevel{"Complexity Level"}
    FeLevel -->|low / medium| Antigravity["antigravity: gemini-3.8-flash-high<br/>(verification: coordinator)"]
    FeLevel -->|high| FeHigh["codex: gpt-6.1-terra<br/>(verification: worker + coordinator review)"]
    Owner -->|No| NfRule{"Non-Frontend Rule<br/>(in priority order)"}
    NfRule -->|critical_or_complex / uncertain| NfSol["codex: gpt-6.1-sol<br/>(verification: worker + coordinator review)"]
    NfRule -->|mechanical| NfLuna["codex: gpt-6-luna<br/>(verification: worker + coordinator review)"]
    NfRule -->|bounded| NfTerra["codex: gpt-6.1-terra<br/>(verification: worker + coordinator review)"]
    NfRule -->|fallback| NfFallback["codex: gpt-6.1-sol<br/>(verification: worker + coordinator review)"]
```

### Shipped Defaults

| Classification | Runtime | Model | Verification Owner |
| --- | --- | --- | --- |
| Frontend `low` / `medium`, including cleanup | `antigravity` | `gemini-3.8-flash-high` | `coordinator` |
| Frontend `high`, including critical frontend changes | `codex` | `gpt-6.1-terra` | `worker` (+ coordinator verification) |
| Non-frontend `critical_or_complex` or uncertain | `codex` | `gpt-6.1-sol` | `worker` (+ coordinator verification) |
| Non-frontend `mechanical` (small pattern-based work) | `codex` | `gpt-6-luna` | `worker` (+ coordinator verification) |
| Non-frontend `bounded` (integrations, fixes, docs) | `codex` | `gpt-6.1-terra` | `worker` (+ coordinator verification) |
| Non-frontend `fallback` | `codex` | `gpt-6.1-sol` | `worker` (+ coordinator verification) |

Key rules:
- **High reasoning effort:** New assignments require `reasoning_effort: "high"`. Unsupported effort or model capability blocks rather than downgrading.
- **Frontend precedence:** Frontend ownership takes precedence over non-frontend risk rules; server-side guarantees keep their backend owner.
- **Max core-task complexity:** Complexity is the highest labelled core task (`[low]`, `[medium]`, `[high]`), not file count or routine tests/docs.
- **No retroactive reassignment:** Role defaults govern **new** plan assignments only. Existing tracker entries keep their exact selections when defaults change; keep historical models registered in `models` so existing artifacts remain valid.
- **Allowlist ≠ availability:** Config membership never proves live access. Native spawning capabilities and authenticated `agy` models are checked at dispatch.

---

## Creating & Executing Plans

### 1. Create a Phased Plan and Tracker

Supply these inputs to [`prompts/coding-agent/implementation-phase-create-prompt.md`](prompts/coding-agent/implementation-phase-create-prompt.md):

```text
REPO_ROOT: <absolute project root>
WORKFLOW_DIR: <absolute coding-agent directory>
SCRIPT_DIR: <optional; defaults to WORKFLOW_DIR/../script>
SOURCE_PLAN_PATH: <requirements or source implementation plan path>
WORKFLOW_CONFIG_PATH: <optional; defaults to WORKFLOW_DIR/workflow-config.json>
OUTPUT_PLAN_PATH: <optional distinct output Markdown path>
OUTPUT_TRACKER_PATH: <optional; defaults to OUTPUT_PLAN_PATH with .json extension>
FEATURE_SCOPE: <optional approved boundaries>
```

Planning creates both the Markdown plan and paired JSON tracker after the quality audit passes—it does not implement the feature.

The template [`phased-implementation-execution-tracker.json`](prompts/coding-agent/phased-implementation-execution-tracker.json) is `[]` because phases are generated dynamically. An illustrative populated entry:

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

Mirror all five fields verbatim in that phase's `**Execution model**` section using literal backticks:

```markdown
- `runtime`: `antigravity`
- `model`: `gemini-3.8-flash-high`
- `reasoning_effort`: `high`
- `complexity`: `medium`
- `reason`: `A standard form and query reuse established API and UI patterns, selecting the configured medium frontend model.`
```

Include a separate `**Verification ownership**` section (for example `` `coordinator` `` or `` `worker` ``) and label every core task item under `**Implementation tasks**` with `[low]`, `[medium]`, or `[high]`.

Validate the saved pair:

```powershell
python -B <SCRIPT_DIR>/workflow_config.py --config <WORKFLOW_CONFIG_PATH> --plan <OUTPUT_PLAN_PATH> --tracker <OUTPUT_TRACKER_PATH>
```

The validator checks strict JSON (no duplicates or `NaN`), config references, contiguous indices, allowed statuses, verbatim headings, execution formats, Markdown mirrors, verification ownership consistency, and maximum task complexity (masking fenced code examples). Semantic ownership/risk review, test discovery, live model access, and acceptance remain planner/coordinator responsibilities.

### 2. Execute Phases Sequentially

Supply these inputs to [`prompts/coding-agent/implementation-phase-sub-agent-executor.md`](prompts/coding-agent/implementation-phase-sub-agent-executor.md):

```text
REPO_ROOT: <absolute project/workspace root>
WORKFLOW_DIR: <absolute coding-agent directory>
SCRIPT_DIR: <optional; defaults to WORKFLOW_DIR/../script>
WORKFLOW_CONFIG_PATH: <optional; defaults to WORKFLOW_DIR/workflow-config.json>
PLAN_MD_PATH: <approved phased-plan Markdown path>
TRACKER_JSON_PATH: <paired execution-tracker JSON path>
MAX_PHASES: <optional; default all pending phases>
CHECKPOINT_DIR: <optional; default checkpoints beneath the plan's parent>
```

For each phase, the coordinator reads the immutable worker template [`prompts/coding-agent/implementation-plan-phase-exec.md`](prompts/coding-agent/implementation-plan-phase-exec.md), binds the resolved inputs into a fresh complete handoff, and dispatches one worker at a time without modifying any prompt/template/config file on disk.

- **Native runtime (`codex`):** Uses the native spawning tool with exact `model`/`reasoning_effort` and no inherited history when overriding (for example `fork_turns="none"` with `collaboration.spawn_agent`). Entirely absent `execution` uses guaranteed parent inheritance (`fork_turns="all"` with no overrides). Missing capabilities block.
- **External runtime (`antigravity`):** Writes a temporary UTF-8 handoff outside tracked files, runs `run-antigravity-phase.py`, and deletes the handoff afterward:

```powershell
python -B <SCRIPT_DIR>/run-antigravity-phase.py --config <WORKFLOW_CONFIG_PATH> --repo-root <REPO_ROOT> --handoff-file <temporary-file> --model <selected-model> --effort high --timeout-seconds 1800
```

`run-antigravity-phase.py` uses argument arrays (`shell=False`), explicit model/effort selection, accept-edits mode, NDJSON stdin, and streaming JSON output. It returns structured JSON with:
`runtime`, `status`, `response`, `diagnostic_code`, `requested_model`, `requested_effort`, `observed_model`, `conversation_id`, `elapsed_seconds`, `usage`, `cli_status`, and `cli_exit_code`.

Helper exit `0` requires CLI exit `0`, terminal `SUCCESS`, exact worker response `COMPLETED`, and no protocol, auth, or permission issue. Observed command tools under coordinator-owned verification are rejected (though the helper is not an OS sandbox). On timeout or interruption, it waits for its owned process tree to terminate without killing unrelated processes by name.

### 3. Checkpoints, Legacy Compatibility & Tracker Ownership

- **Single worker, single continuation:** At most one worker runs at a time, with at most **one** fresh checkpoint continuation per phase (shared between bounded prerequisite repairs and context-limit checkpoints). A second checkpoint or applicable-settings drift blocks.
- **Frozen phase contract:** `workflow_config.freeze_phase` freezes the selected entry, runtime/model/effort/complexity, verification owner, and applicable runtime settings across the phase and its continuation.
- **Verification ownership:**
  - `coordinator`: The worker uses file tools only. The coordinator runs prerequisite, checkpoint-boundary, and acceptance commands. `COMPLETED` means only that the worker's assigned edits finished.
  - `worker`: The worker also runs its required commands. The coordinator still reviews scope and independently verifies acceptance evidence.
- **Execution format compatibility:**
  - **Absent `execution`:** Retains native parent inheritance without retrospective task labels.
  - **Legacy 3-field (`model`, `reasoning_effort`, `reason`):** Retains native dispatch when both `runtime` and `complexity` are absent.
  - **New 5-field (`runtime`, `model`, `reasoning_effort`, `complexity`, `reason`):** Required for all newly authored phases; partial, `null`, or contradictory objects are errors.
- **Coordinator-only tracker writes:** `workflow_config.with_phase_status` is a **pure** helper returning a deep copy—it never writes files, refuses to complete a phase unless `acceptance_verified=True`, prevents skipping earlier unfinished phases, detects concurrent entry changes, preserves unknown metadata, and never resets `blocked` back to `pending`.

---

## Adopting into Another Project

Choose one of two paths:

1. **Direct copy (generic workflow):** Copy `prompts/coding-agent/`, `prompts/script/`, and `prompts/README.md` together into your target project (for example under `<target-repo>/prompts/`), then run the validation and unit test commands above.
2. **Tailored adaptation (project-specific prompts):** Use [`prompts/template-adaptation-prompt.md`](prompts/template-adaptation-prompt.md) and fill in its input placeholders:
   - `TEMPLATE_ROOT`: absolute path to this repository's `prompts/` directory.
   - `PROJECT_ROOT`: absolute path to the target project root.
   - `PROJECT_PROMPTS_DIR`: relative destination directory (default `prompts`).
   - `ADDITIONAL_AUTHORIZED_REFERENCE_FILES`: optional list of files outside `PROJECT_PROMPTS_DIR` allowed to be updated.

   The adaptation prompt inspects the target repo's instructions, docs, build/test manifests, and ownership rules; archives any replaced workflow files under `legacy/<UTC timestamp>/` with a SHA-256 manifest; tailors the prompts while keeping scripts standard-library-only and generic; and verifies the adapted package with offline tests only.

---

## Documentation Templates

The [`templates/`](templates/README.md) folder provides business-feature documentation templates under `templates/features/`. Use business-feature structure rather than legacy component-level feature folders.

| Template | When to Use | Core Contract |
| --- | --- | --- |
| [`feature-readme-template.md`](templates/features/feature-readme-template.md) | Parent overview for a business feature | 2–3 paragraph human-readable overview, actors, capabilities, shared rules, and links to deeper docs |
| [`sub-feature-template.md`](templates/features/sub-feature-template.md) | Single workflow or behavior slice within a parent feature | Focused 1–2 paragraph summary without duplicating the parent README; separates current, gaps, and future behavior |
| [`code-touch-map-template.md`](templates/features/code-touch-map-template.md) | Feature/sub-feature touching implementation | Repository-relative entry points (files, classes, routes, migrations, keys), read/write/orchestrate roles, and invariants |
| [`cross-component-flow-template.md`](templates/features/cross-component-flow-template.md) | Stable flow crossing component, process, or durable-state boundaries | Ownership of every state transition, authorization check, side effect, retry, and recovery step; no secrets or sensitive payloads |

Shared authoring principles across all templates:
- Describe only **evidence-backed** behavior—never present planned work as implemented.
- Separate current behavior, limitations/gaps, and future work.
- Complete every section (write `Not applicable — <reason>` rather than leaving empty rows or placeholders).
- Use repository-relative paths and relative Markdown links.

> **Note:** No ADR template is currently included in this repository.

---

## Contributing

1. **Keep scripts dependency-free:** Scripts under `prompts/script/` must use Python 3.11+ standard library modules only.
2. **Avoid machine-specific paths:** Use placeholders (`<REPO_ROOT>`, `<WORKFLOW_DIR>`, `<SCRIPT_DIR>`) and `__file__`-relative discovery—never commit hardcoded local paths.
3. **Preserve compatibility & safety invariants:** Keep `workflow-config.json` valid against `schema_version: 1`, maintain legacy tracker compatibility, and keep `with_phase_status` pure.
4. **Keep docs aligned:** When modifying files, paths, routing defaults, or CLI flags, update `README.md`, `prompts/README.md`, and `templates/README.md` together.
5. **Verify before submitting:**
   - Run `python -B prompts/script/workflow_config.py`.
   - Run `python -B -m unittest discover -s prompts/script -p "test_*.py" -v`.
   - Check `git diff --check` and verify all relative Markdown links resolve.

---

## License

No license is currently specified for this repository. Unless a `LICENSE` file is added, standard copyright defaults apply (all rights reserved).
