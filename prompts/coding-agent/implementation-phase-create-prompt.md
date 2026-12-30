# Create a repository-grounded phased implementation plan

## Inputs and authorized output

Supply the source Markdown path in the request that invokes this prompt.

```text
SOURCE_PLAN_PATH: <path/to/source-requirements-or-tdd.md>
```

`SOURCE_PLAN_PATH` is the only required input. Ask for a readable Markdown path if the request leaves it
missing, ambiguous, or invalid. Accept optional `FEATURE_SCOPE` for approved feature boundaries and
optional `WORKFLOW_CONFIG_PATH` for alternate settings.

Use the active repository root as `REPO_ROOT` (`git rev-parse --show-toplevel` in a Git checkout).
When reading this prompt from disk, use its directory as `WORKFLOW_DIR` and its parent as `PROMPTS_ROOT`.
When the prompt is pasted without its location, use `REPO_ROOT/prompts` as `PROMPTS_ROOT` and
`PROMPTS_ROOT/coding-agent` as `WORKFLOW_DIR`. Set `SCRIPT_DIR` to `PROMPTS_ROOT/script`.
Find prompt and template files in `WORKFLOW_DIR` and Python scripts in `SCRIPT_DIR`.
Resolve `WORKFLOW_CONFIG_PATH` using the **active coding agent** (never mix runtimes or models across configs):

| Active coding agent | Selected config file | Sole runtime |
| --- | --- | --- |
| ChatGPT / Codex | `WORKFLOW_DIR/chatgpt-workflow-config.json` | `codex` |
| Claude | `WORKFLOW_DIR/claude-workflow-config.json` | `claude` |
| Gemini / Antigravity | `WORKFLOW_DIR/gemini-workflow-config.json` | `antigravity` |

- If `WORKFLOW_CONFIG_PATH` is explicitly supplied, validate that it defines **exactly one runtime** and
  matches the intended coding agent; never silently fall back to another config file.
- If `WORKFLOW_CONFIG_PATH` is omitted and the active coding agent cannot be unambiguously identified,
  **stop and ask the user** which config file to use—never guess or combine models from different configs.

Resolve relative source and settings paths against `REPO_ROOT`. Treat the reusable prompts, templates, and
settings as read-only.

Read the source before deriving `OUTPUT_PLAN_PATH` and `OUTPUT_TRACKER_PATH`. If the repository has an
established implementation-plan directory, save there; otherwise save beside the source document. Lowercase
the source filename stem, replace runs of spaces and underscores with hyphens, and shorten a terminal version
of the form `v<N>.0` to `v<N>`. Append `-phased-implementation-plan` to form the shared basename, then use
`.md` for the plan and `.json` for the tracker. If either path exists, use the first available shared suffix
(`-2`, `-3`, and so on) before each extension. Check that the resolved paths are distinct from the source
and recheck both before saving.

In Plan Mode or a read-only session, present the proposed plan and both output paths in chat.
In an authorized write session, save both files after resolving all material decisions and passing the
quality audit. Do not implement the feature, run deployments/migrations against live systems, change
credentials/global settings, commit, push, or edit the source requirements.

## Target repository requirements and discovery

Treat the repository's root and nested instruction files (for example `AGENTS.md`), architecture documentation,
and documentation index as the entry points. Cite the relevant sections in the plan so each worker can look
them up once. Include phase-specific implications only.

- Follow component-level instructions, design-system/accessibility guidance, and existing test harnesses for
  frontend/client work. Reuse existing E2E fixtures and use isolated local resources.
- List the exact files each phase may write for every backend, worker, library, or shared component, and follow
  their owner instructions. Release and deployment steps need the user's explicit request.
- Follow the repository's database schema and migration policy (tool, numbering convention, bootstrap, and
  test-database strategy). Recheck migration numbering before edits. Require fresh and applicable upgrade
  proof where the project uses database-backed tests. Do not add unauthorized standalone SQL.
- Apply current security, data-handling, and external-provider rules to the exact work and fixtures. Keep
  live evidence and release requirements at their approved boundaries.
- Store phase evidence, receipts, and verification logs in the repository's implementation-plan/checkpoint
  location (for example `checkpoints/<plan-basename>-phase-<N>-checkpoint.md` beneath the plan's parent),
  never inside feature reference documentation. A phase updates affected feature and sub-feature documents
  to describe the current resulting behavior.
- Name operational runbooks for an operator's job, never for a phase. Update existing runbooks in place and
  create a new one only for a new job.
- Follow the repository's documentation templates for affected feature docs, ADRs, runbooks, and Code Touch Maps.

The planner selects applicable checks from current manifests and documents exact cwd, target,
fixtures/services, acceptance role, and evidence level. Specify how the worker prepares authorized local
fixtures and starts, isolates, and cleans up any owned resources. Resolve new dependency or live credential
requirements before scheduling a phase that needs them.

New `phase-status-v1` plans use worker-owned verification and the scoped command authority granted by the
repository's instructions. Use the workflow README for explicitly requested `compact-json-v1` / `legacy`
compatibility and external grants. Validate the planning artifacts with the offline workflow utilities.

## Goal and authority

Produce a decision-complete plan in which a single worker can implement, verify, document and clean up each
phase using the approved tools and scope. Resolve material product, architecture, ownership, interface,
migration, compatibility, validation and test-scope decisions during planning. Track real content approval,
live provider proof and release authorization as operational milestones when the approved local evidence
satisfies the engineering phase. Resolve them as prerequisites before dispatch when engineering acceptance
itself depends on them.

Follow the session's instruction hierarchy and explicit user boundaries, then applicable root/nested repository
instructions, protected invariants, and canonical project rules. Use live code/configuration/tests and current
canonical docs to establish existing behavior; use the source plan for desired behavior. Older plans are
examples, not authority. Do not impose this package's example layout on a project. Resolve genuine instruction
conflicts through the applicable hierarchy; unresolved material conflicts require the user's decision.

Record source assumptions contradicted by repository evidence, the evidence, proposed correction and impact.
Do not silently treat missing product decisions as drift. Resolve material security, ownership, data migration,
quotas/billing, analytics, compatibility and external-integration decisions when applicable; do not invent such
requirements in projects that do not have them. Assigning a stronger model does not delegate unresolved decisions.

## Targeted repository discovery

1. Establish `REPO_ROOT`, Git status and unrelated edits. For a non-Git project capture a file/hash baseline and
   document the review/whitespace alternative; never claim a Git check ran when unavailable.
2. Read applicable repository instructions, documentation indexes, architecture guides, relevant feature docs,
   documentation templates and component instructions; inspect current manifests and tests.
3. Follow relevant ownership maps to live files. Identify actual components/packages and their boundaries from
   the repository. Inspect only likely owners, consumers and representative tests before expanding searches.
4. For frontend work, discover design-system/accessibility guidance and existing components. Record absent
   design documentation honestly; do not invent a mandatory design-file path or redesign the application.
5. For persistence, discover schema/migration ownership, numbering, bootstrap and test-database policy. Reuse
   that policy rather than impose a database engine or migration/test framework. Require numbering collision
   checks immediately before new numbered migrations are created later.
6. Discover component commands from actual manifests, scripts and test configuration. Record working directory,
   command, required fixtures/services and what each check proves. Do not copy another project's commands.
7. Discover E2E/integration infrastructure only when relevant. Reuse its owner, environment restrictions,
   selectors, auth/test-data handling and commands. Do not require a new top-level test project, reset endpoint,
   framework or seed procedure unless explicitly needed and approved. Keep production changes in their owner.
8. Read `WORKFLOW_CONFIG_PATH` and validate it using `SCRIPT_DIR/workflow_config.py`. Check advertised native
   spawn, event wait, model and effort support for native assignments. For `codex` this is the native spawn
   tool's model/effort list; for `claude` confirm the Agent tool accepts the model alias (`opus`, `sonnet`,
   `haiku`) mapped from each configured model ID and the `effort` parameter. Resolve known
   incompatibilities and record any host capability that must be confirmed in the execution session. For
   selected external assignments check installed/authenticated CLI/model access. For an authorized read-only
   `agy models` check, follow `PROMPTS_ROOT/README.md`'s existing sign-in and host command approval procedure
   if the sandbox hides the existing sign-in; a keyring/state/network access denial alone does not establish
   that the user is signed out. Project files grant no host permissions. Do not log in, grant blanket
   permissions or execute feature phases while authoring a plan. Surface unavailable required runtimes. A
   native-only plan needs no external CLI check, command manifest or external grants.

Verify existing reference paths against the checkout and confirm cited headings, owner symbols and commands.
Use repository-relative paths and optional Markdown fragments in `references`. Verify in-plan links against
the Markdown being saved. For proposed files, verify the parent and label the file as proposed.

## Reconcile requirements and ownership

Split requirements into atomic, independently testable changes. Assign each exactly one status:
Missing, Partial, Existing, Conflicting, Deferred, Rejected, or Needs decision.

- Existing needs evidence; it does not become implementation work merely to fill a phase.
- Deferred/Rejected need an explicit approved or invariant-based reason and disposition.
- Needs decision prevents finalization until resolved.
- Map each executable requirement to exactly ONE phase number. Split a cross-component source requirement
  before assigning it; never use ranges, comma lists, "all" or duplicated implementation/E2E/doc ownership.

Build a component boundary matrix from this project's actual components and relevant concerns. Mark candidates
Involved or Excluded with evidence. Only involved areas become phases; excluded areas stay in the matrix.
Do not create no-op, boundary-only or Not Applicable phases. Docs/test-only work is valid when actual remaining
work exists and belongs to that concern.

Each phase has one primary writable production component or one docs/test concern. Companion documentation
does not authorize another production owner. Component-owned validation, security, concurrency, retry/error
handling and tests belong with that component. Server-side guarantees remain backend-owned; consuming an
existing contract from the frontend does not transfer its ownership.

For every dependency identify a `C-NN` provider contract, its exact consumer and an executable provider
readiness check. Dependencies must be necessary and minimal, not shared-module or chronological guesses. Split
provider subcontracts when consumers need independently testable subsets. Stable behavior predating this
feature is an existing prerequisite, not a fabricated dependency on a new phase.

Trace directly affected tests, fixtures and harness configuration from the code and the planned checks. Include
their exact paths and permitted adjustments in the phase when already covered by the user's authorization.
For each direct provider prerequisite, specify any authorized repair by exact files, permitted change, provider
check to rerun and companion docs. When the repair cannot be authorized in the consumer, put predictable work
in the owning phase before the consumer. Any remaining genuine scope boundary is a hard stop. Never allow
arbitrary provider reconstruction, changes to protected invariants, or cascading through a third phase. Do not
put missing domain behavior into a controller, adapter or UI consumer.

## Phase execution budget

Size for one worker attempt covering production work, owned tests, required docs, authorized repairs and cleanup.
Default to one primary contract. A second is permitted only when inseparable in the same owner/test fixture.
More than two contracts, roughly six production/config files, roughly eight integration/E2E scenario groups,
or independent subsystems triggers a split at an independently testable contract boundary. These are soft
caps: genuinely atomic work may remain together only with explicit justification and checkpoint boundaries.

Never mechanically split atomic behavior to obtain model diversity. Keep acceptance criteria intact. Plan
acceptance-critical behavior and focused tests first, broader tests next, required prose last. Add final
integration/E2E or documentation phases only for real remaining work; do not defer phase-owned tests/docs.

## Complexity and configurable model routing

Prefix every core implementation task with `[low]`, `[medium]`, or `[high]`. Phase complexity is the highest
core task complexity. File/test counts and routine companion documentation do not independently raise complexity.

| Complexity | Implementation reasoning |
| --- | --- |
| `low` | Localized, fully specified established patterns; isolated mappings, cleanup or fixture/presentation changes |
| `medium` | Bounded established-contract features; standard forms, tables, filters, hooks, pagination, loading/errors and straightforward validation |
| `high` | Coupled state/workflows, stale drafts, revision conflicts, bulk mixed outcomes, polling plus recovery, complex editors/custom interactive visualizations or substantial reasoning |

Determine frontend ownership from the primary writable component, not a feature heading or companion docs.
Apply `routing.frontend[complexity]` FIRST for frontend work, including cleanup and critical frontend changes.
Every config file defines **exactly one runtime** (`chatgpt-workflow-config.json` → `codex`,
`claude-workflow-config.json` → `claude`, `gemini-workflow-config.json` → `antigravity`), all with
worker-owned verification. Every phase in a single plan and tracker must use that same single runtime;
never mix Codex, Claude, and Gemini models in one plan or tracker. Apply the selected frontend mapping
directly and plan and execute a given plan with the same settings file.

For non-frontend phases apply the first matching configured `routing.non_frontend` rule:

1. `critical_or_complex`: changes to critical security/data-integrity invariants, transactions/idempotency/
   concurrency, complex algorithms/calculations, novel integrations or substantial cross-component coordination.
2. `mechanical`: small fully specified pattern-based DTOs, adapters, validation, configuration, repetition and
   focused tests, without preceding critical/complex changes.
3. `bounded`: eligible established integrations, scoped fixes and evidence-grounded documentation.
4. `fallback`: cannot confidently qualify for the preceding lighter categories.

Established contracts, existing authorization guards, straightforward fully specified persistence patterns,
routine tests and companion docs do not automatically imply `critical_or_complex`. Assess the whole phase and
the risk it introduces. No target model distribution is required. The orchestrator's model stays unchanged.

Use the resolved `WORKFLOW_CONFIG_PATH` as the single authority for runtime/model allowlists and mappings
per invocation. High reasoning is required for new assignments. Verify support through the runtime's
advertised capabilities and record the settings path used for execution.
New entries preserve `index`, verbatim phase heading and initial `pending` status, and add these five strings:

```json
"execution": {
  "runtime": "<configured runtime>",
  "model": "<configured model>",
  "reasoning_effort": "high",
  "complexity": "<highest labelled core-task complexity>",
  "reason": "<phase-specific dominant task and owner-specific selection rationale>"
}
```

Replace every placeholder. Copy all five exact values into the Markdown phase's **Execution model** section.
Also record **Verification ownership** from the selected runtime settings. The tracker selects execution; a
Markdown contradiction blocks execution. Entirely absent execution and older complete three-field native
objects are compatibility paths only: never generate them for a new plan or retrofit completed artifacts.

## Required plan structure

Use these numbered sections so execution can read only the selected phase's context:

1. **Title and summary:** current state, goal, scope, non-goals and execution strategy.
2. **Authority and repository evidence:** instructions/docs, actual components, design/database/test policies,
   inspected owner files, working-tree baseline, workflow/config locations and runtime capability evidence.
3. **Decisions, assumptions and deviations:** resolved material decisions, evidence-backed source corrections,
   compatibility/ownership impacts and approved deferred work. No unresolved material assumptions.
4. **Source requirement traceability:** atomic ID, requirement, reconciliation status, evidence, one phase or
   approved non-implementation disposition. Account for every source requirement.
5. **Component boundary matrix:** actual component/concern, involved/excluded, evidence, writable scope and
   mandatory documentation/test companions. Do not convert excluded rows into phases.
6. **Dependency contract matrix:** `C-NN`, provider/consumer, exact interface/invariant, runnable provider check,
   readiness evidence required, bounded repair or hard stop. Identify the exact consumer of every edge.
7. **Interfaces and data ownership:** repository-grounded APIs/types/schema/config/data flow, auth/ownership,
   validation, failure/retry/idempotency behavior and compatibility/migration decisions where relevant.
8. **Executable phases:** use the full template below; contiguous numbering, dependency order, no placeholders.
9. **Execution order and dependencies:** minimal graph, integration/rollout limitations and checkpoint locations.
10. **Plan quality audit:** pass/fail evidence for every item below; do not save a plan with failed items.

### Per-phase template

Use one heading `### Phase N — <single owner or concern and deliverable>` and these exact bold section labels.
Implementation tasks are the only list that determines complexity; label each list item there, including
nested core tasks. Put companion prose/check lists in their own sections.

Every new plan must include the literal global marker `Worker result protocol: phase-status-v1` outside
code fences. Each executable pending phase must include the two worker sections below. Do not generate an
old status-only contract. The validator applies the new contract only to pending/blocked entries, preserving
unmarked legacy plans and completed history.

**Execution model**

- `runtime`: `<configured runtime>`
- `model`: `<configured model>`
- `reasoning_effort`: `high`
- `complexity`: `<low, medium, or high>`
- `reason`: `<phase-specific dominant task and routing rationale>`

**Verification ownership**

Write exactly `worker` on the first line for `phase-status-v1`, matching the selected runtime settings.
A coordinator-owned setting is a preflight blocker, never an automatic settings edit or transfer of checks.
Only explicitly requested `compact-json-v1` / `legacy` compatibility supports coordinator-owned file-only workers.

**Worker handoff**

State the deliverable, primary owner, and exact writable production, test, fixture, docs and report paths.
List the direct consumed/produced contracts and link to the exact shared decisions and source sections needed
by this phase. Give approved fixture setup, protected boundaries, predictable recovery and exact allowed repair
paths with the readiness check ID. Record material phase-specific behavior choices once, beside the task they
affect. Reference check IDs here and put command, cwd and environment details in the contract.

**Worker contract**

Write one fenced `json` object with exactly `protocol` (`phase-status-v1`), `evidence_path` (the assigned
repository-relative checkpoint report), `checks`, `references`, and `additional_verification` (the bounded
policy above). Each check has exactly `id` (unique lowercase slug, no reserved `extra-*` prefix), `stage`
(`prerequisite` or `acceptance`), `argv` (concrete command array), `cwd` (repository-relative or `.`), `env`
(explicit overrides), and `expected_evidence` (gate, fixtures/services, tool versions and evidence level).
Every listed check is required; optional worker-selected checks receive `extra-*` IDs in the report. Include
at least one instruction/source reference. Resolve real commands and pinned toolchain, never placeholders;
the coordinator supplies platform-specific executable resolution and invocation environment in the handoff.

**Implementation tasks**

Give ordered, complexity-labelled implementation and test increments. Include behavior, interfaces, errors,
security, compatibility, design and migration details where relevant. Add companion doc updates and a useful
save point for work that needs it. Link to shared requirements for any details already specified elsewhere.

**Acceptance criteria**

Map observable behavior and scenarios to required check IDs and exact deliverables. State what each evidence
level proves. Where repository rules permit diagnostic baseline failures, record the pre-change command and
failure signature while requiring the phase gates to pass. Include cleanup and unresolved stop conditions.

## Quality audit and save

Audit requirement coverage, one-phase atomic ownership, live paths/commands, minimal dependency edges,
complete provider contracts, bounded repairs, project-specific docs/design/database/E2E rules, execution-size
limits, checkpoints, resolved decisions and preserved source/unrelated changes. Walk through every phase as a
fresh worker reading only its supplied context. Check that it can provision its authorized fixtures, recover
from expected scoped failures, run focused and required broader checks, record evidence and clean up. Resolve
gaps in ownership, approvals or acceptance before saving.

Check every core-task label, maximum phase complexity, semantic ownership and ordered routing rationale.
Verify settings membership, single-runtime isolation (every phase uses the sole runtime declared by the
selected config; no mixed models across agents), and advertised runtime/model capability. Identify what
requires confirmation at dispatch. Check verification ownership and the five Markdown/JSON values. Known
incompatible selections, multi-runtime configs, mixed runtimes, or unresolved material decisions prevent
finalization.
Audit the `phase-status-v1` marker, complete handoff/worker-contract sections, exact required check IDs and
evidence path, bounded additional verification policy, and both completed/blocked outcomes. A fresh worker must
have enough context to investigate and verify without inventing scope. Missing contract data prevents save.

After all audit items pass, save both artifacts. Read them back, then run with the resolved paths:

```text
python -B "<SCRIPT_DIR>/workflow_config.py" --config "<WORKFLOW_CONFIG_PATH>" --plan "<OUTPUT_PLAN_PATH>" --tracker "<OUTPUT_TRACKER_PATH>"
```

The utility checks structural invariants, not semantic classification or provider availability; report those
separately from the planner's reviewed audit. Run the project's whitespace/review checks on the two outputs
(`git diff --check` when available), confirm only authorized outputs changed, and summarize saved paths, phase
counts/assignments, verification ownership, audit results and external acceptance limits. Do not execute phases.
