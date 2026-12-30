# workflow-template

A self-contained, portable **phased implementation workflow** for coding agents paired with **AI-chat brainstorming/TDD prompts** and **documentation templates** (features, ADRs, and operations). Copy it into any repository to turn feature ideas into TDDs and decision-complete phased plans, validate routing and artifacts offline, run sequential fresh workers (`codex`, `claude`, or `antigravity`), and document systems consistently.

This repository contains no application code, installs no packages, and depends only on Python 3.11+'s standard library for its scripts and offline tests.

---

## Repository Structure

```text
workflow-template/
├── README.md                                          # Complete guide (this file)
├── prompts/
│   ├── README.md                                      # Detailed workflow & compatibility reference
│   ├── template-adaptation-prompt.md                  # Prompt to adapt the workflow into another repo
│   ├── documentation-adaptation-prompt.md             # Prompt to adapt the templates and write docs
│   ├── ai-chat/                                       # Generic brainstorming & TDD handoff prompts
│   │   ├── brainstorming-feature.md                   # Interactive PM/architect feature brainstorming
│   │   └── tdd-handoff.md                             # AI-agent-ready TDD generation standard
│   ├── coding-agent/                                  # Phased workflow prompts & settings
│   │   ├── implementation-phase-create-prompt.md      # Planner: create plan + tracker
│   │   ├── implementation-phase-sub-agent-executor.md # Coordinator: sequential execution
│   │   ├── implementation-plan-phase-exec.md          # Immutable single-phase worker contract
│   │   ├── phased-implementation-execution-tracker.json # Empty tracker template ([])
│   │   ├── chatgpt-workflow-config.json               # ChatGPT / Codex only (default CLI config)
│   │   ├── claude-workflow-config.json                # Claude only
│   │   └── gemini-workflow-config.json                # Gemini / Antigravity only
│   └── script/                                        # Stdlib-only Python scripts & offline tests
│       ├── phase_invocation.py                        # Prepare/record native phase invocations
│       ├── workflow_config.py                         # Config/artifact validator & pure helpers
│       ├── worker_result.py                           # Strict worker reply validator
│       ├── run-antigravity-phase.py                   # Headless Antigravity CLI phase runner
│       ├── run-phase-command.py                       # Hash-pinned command manifest runner
│       ├── test_workflow_config.py                    # Config, artifact, portability & contract tests
│       ├── test_worker_result.py                      # Worker reply validation tests
│       ├── test_run_antigravity_phase.py              # Fake/local-process adapter tests
│       └── test_run_phase_command.py                  # Hash-pinned manifest runner tests
└── templates/
    ├── README.md                                      # Template index & writing rules
    ├── adr-template.md                                # Architecture Decision Record template
    ├── tools/
    │   ├── check_docs.py                              # Stdlib documentation checker
    │   └── test_check_docs.py                         # Checker behavior tests
    ├── project/
    │   ├── docs-index-template.md                     # Documentation entry page
    │   ├── documentation-update-rules-template.md     # Which change updates which document
    │   ├── local-development-template.md              # Setup and run commands
    │   ├── testing-strategy-template.md               # Test levels and commands
    │   └── gap-tracker-template.md                    # Open gaps and drift
    ├── reference/
    │   ├── api-contract-template.md                   # API contract
    │   ├── architecture-template.md                   # System architecture
    │   ├── component-guide-template.md                # Component duties and paths
    │   └── database-template.md                       # Tables, constraints and lifecycle
    ├── features/
    │   ├── feature-index-template.md                  # Index of all features
    │   ├── feature-readme-template.md                 # Parent business-feature README template
    │   ├── sub-feature-template.md                    # Focused sub-feature slice template
    │   ├── code-touch-map-template.md                 # Implementation-backed change-routing map
    │   └── cross-component-flow-template.md           # Cross-boundary business flow template
    └── operations/
        ├── operational-reference-template.md          # Governed configuration baseline template
        └── operational-runbook-template.md            # Repeatable operator procedure template
```

Path names used throughout the workflow:

| Variable | Meaning |
| --- | --- |
| `PROMPTS_ROOT` | Directory containing `coding-agent/` and `script/` (for example `<target-repo>/prompts`) |
| `WORKFLOW_DIR` | `<PROMPTS_ROOT>/coding-agent` |
| `SCRIPT_DIR` | `<PROMPTS_ROOT>/script` (defaults to `WORKFLOW_DIR/../script`) |
| `WORKFLOW_CONFIG_PATH` | Single-runtime config matching the active agent: `chatgpt-workflow-config.json`, `claude-workflow-config.json`, or `gemini-workflow-config.json` |

Keep `coding-agent/` and `script/` together whenever copying this package.

---

## Prerequisites

- **Offline validation & tests:** Python 3.11+ (standard library only). No third-party packages are required.
- **Live orchestration (when executing phases):**
  - Native **Codex** spawning capabilities (for `codex`-routed phases), **or**
  - Native **Claude** Agent tool with model aliases (`opus`, `sonnet`, `haiku`) and `effort: "high"` (for `claude`-routed phases), **or**
  - An installed and authenticated `agy` CLI supporting the [Antigravity headless streaming protocol](https://antigravity.google/docs/cli/headless/) (for `antigravity`-routed phases).
- **Project checks:** Build, lint, and test tools come from the target project's own manifests and instructions; this template installs none.

---

## Quick Start & Validation

Run from the repository root (or substitute the quoted absolute path to `prompts/script/` from any working directory):

```powershell
# 1. Validate default CLI config discovery (chatgpt-workflow-config.json)
python -B prompts/script/workflow_config.py

# 2. Validate all three single-runtime configs explicitly
python -B prompts/script/workflow_config.py --config prompts/coding-agent/chatgpt-workflow-config.json
python -B prompts/script/workflow_config.py --config prompts/coding-agent/claude-workflow-config.json
python -B prompts/script/workflow_config.py --config prompts/coding-agent/gemini-workflow-config.json

# 3. Validate a saved phased plan and paired JSON tracker (use matching config)
python -B prompts/script/workflow_config.py --config <agent-config.json> --plan <plan.md> --tracker <tracker.json>

# 4. Run the full offline unit test suite (all 5 test modules)
python -B -m unittest discover -s prompts/script -p "test_*.py" -v

# 5. Run the documentation checker tests
python -B -m unittest discover -s templates/tools -p "test_*.py" -v
```

Notes:
- `workflow_config.py` prints a single JSON line and exits `0` for `VALID` or `1` for `INVALID`.
- `workflow_config.py` and `phase_invocation.py` default `--config` to `../coding-agent/chatgpt-workflow-config.json`; `run-antigravity-phase.py` defaults `--config` to `../coding-agent/gemini-workflow-config.json`.
- Multi-runtime configs are strictly rejected (`multiple_runtimes_not_allowed`) so models are never mixed.
- `--plan` and `--tracker` must be passed together.
- The offline unit test suite uses fake/local Python child processes only. It does **not** invoke live models, authenticate, call providers, install dependencies, or prove live model availability.

---

## End-to-End Workflow Lifecycle

From initial idea to verified, documented implementation:

```mermaid
flowchart TD
    Idea["Feature Idea"] --> Brainstorm["Interactive Brainstorming<br/>(prompts/ai-chat/brainstorming-feature.md)"]
    Brainstorm --> TDD["Generate AI-Ready TDD<br/>(prompts/ai-chat/tdd-handoff.md)"]
    TDD --> Plan["Create Phased Plan + Tracker<br/>(implementation-phase-create-prompt.md)"]
    Plan --> Validate["Validate Offline<br/>(workflow_config.py --plan --tracker)"]
    Validate -->|INVALID| Plan
    Validate -->|VALID| Prepare["Prepare & Freeze Phase<br/>(phase_invocation.py prepare)"]
    Prepare -->|complete| Done["Workflow Run Complete"]
    Prepare -->|blocked| Blocked["Stop & Report Blocker"]
    Prepare -->|manual| Manual["Manual Dispatch & Recording<br/>(compact-json-v1 / legacy)"]
    Prepare -->|ready| Dispatch{"Configured Runtime"}
    Dispatch -->|codex| Codex["Fresh Codex Worker<br/>(fork_turns=none)"]
    Dispatch -->|claude| Claude["Fresh Claude Worker<br/>(Agent tool + alias, effort=high)"]
    Dispatch -->|antigravity| AGY["External Headless Worker<br/>(run-antigravity-phase.py)"]
    Codex --> Reply["Worker Reply<br/>(phase-status-v1 JSON, ≤ 1024 bytes)"]
    Claude --> Reply
    AGY --> Reply
    Reply --> Record["Validate & Guarded Tracker Update<br/>(phase_invocation.py record)"]
    Record -->|completed| Prepare
    Record -->|blocked / error| Blocked
```

---

## Routing Defaults & Configuration

Every config file uses `schema_version: 1` with **strictly one runtime** (no mixing models across providers):

- `runtimes`: **exactly one** of `codex`, `claude`, or `antigravity`, with a unique `models` allowlist and `verification_owner` (`"worker"` or `"coordinator"`). Multi-runtime configs are rejected by `workflow_config.py` with `multiple_runtimes_not_allowed`.
- `routing`:
  - `frontend`: `low`, `medium`, and `high` runtime/model references.
  - `non_frontend`: `critical_or_complex`, `mechanical`, `bounded`, and `fallback` runtime/model references.

When `implementation-phase-create-prompt.md` runs without an explicit `WORKFLOW_CONFIG_PATH`, it automatically selects the config matching the active coding agent (and blocks if ambiguous). Changing settings is always an explicit operator action—never a worker action or automatic fallback.

### Routing Decision Flow

```mermaid
flowchart TD
    Task["Phase with Core Tasks Labelled<br/>[low] / [medium] / [high]"] --> Complexity["Phase Complexity = Max Labelled Core Task"]
    Complexity --> Owner{"Primary Ownership<br/>Frontend?"}
    Owner -->|Yes| FeLevel{"Complexity Level"}
    FeLevel -->|low| FeLow["frontend.low<br/>(codex: gpt-6-luna / claude: haiku / gemini: helium)"]
    FeLevel -->|medium| FeMed["frontend.medium<br/>(codex: gpt-6.1-terra / claude: sonnet / gemini: neon)"]
    FeLevel -->|high| FeHigh["frontend.high<br/>(codex: gpt-6.2-sol / claude: sonnet / gemini: neon)"]
    Owner -->|No| NfRule{"Non-Frontend Rule<br/>(in priority order)"}
    NfRule -->|critical_or_complex / uncertain| NfCrit["critical_or_complex<br/>(codex: gpt-6.3-astra / claude: opus / gemini: carbon)"]
    NfRule -->|mechanical| NfMech["mechanical<br/>(codex: gpt-6-luna / claude: haiku / gemini: helium)"]
    NfRule -->|bounded| NfBound["bounded<br/>(codex: gpt-6.1-terra / claude: sonnet / gemini: neon)"]
    NfRule -->|fallback| NfFall["fallback<br/>(codex: gpt-6.3-astra / claude: opus / gemini: carbon)"]
```

### ChatGPT / Codex Config (`prompts/coding-agent/chatgpt-workflow-config.json`)

Defines only native `codex` (`verification_owner: "worker"`). Default CLI config for `workflow_config.py` and `phase_invocation.py`:

| Classification | Runtime | Model | Verification Owner |
| --- | --- | --- | --- |
| Frontend `low` | `codex` | `gpt-6-luna` | `worker` |
| Frontend `medium` | `codex` | `gpt-6.1-terra` | `worker` |
| Frontend `high` | `codex` | `gpt-6.2-sol` | `worker` |
| Non-frontend `critical_or_complex` / `fallback` | `codex` | `gpt-6.3-astra` | `worker` |
| Non-frontend `mechanical` | `codex` | `gpt-6-luna` | `worker` |
| Non-frontend `bounded` | `codex` | `gpt-6.1-terra` | `worker` |

### Claude Config (`prompts/coding-agent/claude-workflow-config.json`)

Defines only native `claude` (`verification_owner: "worker"`):

| Classification | Model ID | Agent `model` Alias | Verification Owner |
| --- | --- | --- | --- |
| Frontend `low` | `claude-haiku-5-5` | `haiku` | `worker` |
| Frontend `medium` / `high` | `claude-sonnet-5-5` | `sonnet` | `worker` |
| Non-frontend `critical_or_complex` / `fallback` | `claude-opus-5-5` | `opus` | `worker` |
| Non-frontend `mechanical` | `claude-haiku-5-5` | `haiku` | `worker` |
| Non-frontend `bounded` | `claude-sonnet-5-5` | `sonnet` | `worker` |

### Gemini / Antigravity Config (`prompts/coding-agent/gemini-workflow-config.json`)

Defines only external `antigravity` (`verification_owner: "worker"`). Default CLI config for `run-antigravity-phase.py`. Allowlist also includes `gemini-4-hydrogen`:

| Classification | Runtime | Model | Verification Owner |
| --- | --- | --- | --- |
| Frontend `low` | `antigravity` | `gemini-helium` | `worker` |
| Frontend `medium` / `high` | `antigravity` | `gemini-4-neon` | `worker` |
| Non-frontend `critical_or_complex` / `fallback` | `antigravity` | `gemini-4-carbon` | `worker` |
| Non-frontend `mechanical` | `antigravity` | `gemini-helium` | `worker` |
| Non-frontend `bounded` | `antigravity` | `gemini-4-neon` | `worker` |

Key rules:
- **High reasoning effort:** New assignments require `reasoning_effort: "high"`. Unsupported effort or model capability blocks rather than downgrading.
- **Frontend precedence:** Frontend ownership takes precedence over non-frontend risk rules; server-side guarantees keep their backend owner.
- **Max core-task complexity:** Complexity is the highest labelled core task (`[low]`, `[medium]`, `[high]`), not file count or routine tests/docs.
- **No retroactive reassignment:** Role defaults govern **new** plans only; existing tracker entries keep their recorded selections.
- **Allowlist ≠ availability:** Config membership never proves live access; check runtime capabilities at dispatch.

---

## Worker Protocols & Scripts

### Result Protocols

| Protocol | Reply Format | Use Case |
| --- | --- | --- |
| `phase-status-v1` *(default for new plans)* | Single JSON object (`phase_index`, `status`, `blocker`), ≤ 1,024 UTF-8 bytes | Worker-owned verification with quiet orchestration via `phase_invocation.py` |
| `compact-json-v1` *(explicit compatibility)* | Single JSON object (7 fields incl. `evidence_path` and `checks`), ≤ 4,096 UTF-8 bytes | Explicit compact compatibility & coordinator-owned file-only runs |
| `legacy` *(explicit compatibility)* | Exact `COMPLETED` or `BLOCKED: <reason>` | Unmarked historical plans and 3-field legacy tracker entries |

### Key Scripts (`prompts/script/`)

- **`workflow_config.py`** — Offline validator for config, plan/tracker pairs, Markdown mirrors, `**Worker contract**` JSON blocks, `materialize_phase_contract`, `freeze_phase`, and the pure guarded `with_phase_status` helper.
- **`phase_invocation.py`** — Automates `prepare` (validate, select, freeze, resolve tool bindings, write assignment JSON) and `record` (validate raw worker reply from stdin and safely update tracker status).
- **`worker_result.py`** — Strict parser/validator for `phase-status-v1` and `compact-json-v1` replies (rejects duplicate keys, prose, nonfinite values, oversized payloads, and invalid statuses).
- **`run-antigravity-phase.py`** — Runs a single fresh external `agy` headless process (`shell=False`, NDJSON stdin, streaming JSON output, owned-tree cleanup on timeout/interrupt). Supports `--result-protocol phase-status-v1|compact-json-v1|legacy`.
- **`run-phase-command.py`** — Runs a reviewed command from a SHA-256 hash-pinned manifest located at `<repo-root>/workflow-invocations/<attempt>/commands.json` with strict repo-containment, symlink-escape rejection, `shell=False`, and cleanup.

See [`prompts/README.md`](prompts/README.md) for full CLI flags, manual dispatch steps, and compatibility details.

---

## AI-Chat Prompts (`prompts/ai-chat/`)

Reusable prompts for designing features before planning implementation:

- [`brainstorming-feature.md`](prompts/ai-chat/brainstorming-feature.md) — Structured interactive Product Manager + Senior Engineer brainstorming prompt (3–5 high-impact questions per round with selectable options, trade-offs, and shared notes).
- [`tdd-handoff.md`](prompts/ai-chat/tdd-handoff.md) — Consolidates finalized brainstorming decisions into an unambiguous, AI-coding-agent-ready Technical Design Document (TDD) with decision reconciliation rules (`CONFIRMED`, `MODIFIED`, `REJECTED`, `DEFERRED`, `PENDING`).

---

## Adopting into Another Project

1. **Direct copy:** Copy `prompts/coding-agent/`, `prompts/script/`, `prompts/README.md` (and optionally `prompts/ai-chat/` and `templates/`) into your target repository, then run the validation and unit test commands above.
2. **Tailored workflow:** Run [`prompts/template-adaptation-prompt.md`](prompts/template-adaptation-prompt.md) with `TEMPLATE_ROOT` and `PROJECT_ROOT` filled in. It inspects the target repo, archives any replaced workflow files under `legacy/<UTC timestamp>/` with a SHA-256 manifest, tailors prompts to real project paths/commands while keeping scripts dependency-free, and verifies everything offline. It does not touch documentation.
3. **Tailored documentation:** Run [`prompts/documentation-adaptation-prompt.md`](prompts/documentation-adaptation-prompt.md) with `TEMPLATE_ROOT` (the `templates` directory), `PROJECT_ROOT` and `SCOPE`. It fits the templates to the project's conventions, writes the indexes and update rules, writes feature documents from the code and checks them.

---

## Documentation Templates (`templates/`)

See [`templates/README.md`](templates/README.md) for the complete writing rules, status labels (`LIVE`, `LOCAL_ONLY`, `FUTURE`, `IDEA`), and pre-finish checklist.

| Template | Purpose |
| --- | --- |
| [`adr-template.md`](templates/adr-template.md) | One lasting architecture decision (`ADR-NNN-<title>.md`) |
| [`features/feature-readme-template.md`](templates/features/feature-readme-template.md) | Parent business-feature overview, snapshot, journey, and engineering reference |
| [`features/sub-feature-template.md`](templates/features/sub-feature-template.md) | Focused workflow or behavior slice under a parent feature |
| [`features/code-touch-map-template.md`](templates/features/code-touch-map-template.md) | Change-routing map (`Area`, `Path`, `Key symbol`, `Watch out for`) |
| [`features/cross-component-flow-template.md`](templates/features/cross-component-flow-template.md) | Flows with retries, background jobs, callbacks, or cross-component state |
| [`operations/operational-reference-template.md`](templates/operations/operational-reference-template.md) | Governed committed configuration baseline (no secrets) |
| [`operations/operational-runbook-template.md`](templates/operations/operational-runbook-template.md) | Verified, repeatable operator procedure named for the job (never for a phase) |

The `project/` and `reference/` templates cover the documentation index, update rules, setup, testing, gap tracking, APIs, data, components and architecture. [`tools/check_docs.py`](templates/tools/check_docs.py) checks finished documents against the repository:

```powershell
python -B templates/tools/check_docs.py <docs-folder> --repo <repository-root>
```

Core writing rule: **describe how the system works today**—no phase numbers, plan codes, commit hashes, or hardcoded local paths inside living reference docs.

---

## Contributing

1. **Keep scripts dependency-free:** Scripts under `prompts/script/` and `templates/tools/` must use Python 3.11+ standard library modules only.
2. **Avoid machine-specific paths or secrets:** Use placeholders (`<REPO_ROOT>`, `<WORKFLOW_DIR>`, `<SCRIPT_DIR>`) and `__file__`-relative discovery—never commit hardcoded local paths or credentials.
3. **Preserve compatibility & safety invariants:** Keep configs valid against `schema_version: 1`, maintain `compact-json-v1` / `legacy` compatibility, preserve manifest containment/hash checks in `run-phase-command.py`, and keep `with_phase_status` pure.
4. **Keep docs aligned:** When modifying files, paths, routing defaults, or CLI flags, update `README.md`, `prompts/README.md`, and `templates/README.md` together.
5. **Verify before submitting:**
   - Validate `chatgpt-workflow-config.json`, `claude-workflow-config.json`, and `gemini-workflow-config.json` (plus default discovery).
   - Run `python -B -m unittest discover -s prompts/script -p "test_*.py" -v`.
   - Run `python -B -m unittest discover -s templates/tools -p "test_*.py" -v`.
   - Run `git diff --check` and confirm all relative Markdown links resolve.

---

## License

No license is currently specified for this repository. Unless a `LICENSE` file is added, standard copyright defaults apply (all rights reserved).
