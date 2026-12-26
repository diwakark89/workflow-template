# Create a repository-grounded phased implementation plan

## Inputs and authorized output

```text
REPO_ROOT: <absolute destination-project root>
WORKFLOW_DIR: <absolute coding-agent directory containing this prompt and workflow-config.json>
SCRIPT_DIR: <optional; defaults to WORKFLOW_DIR/../script>
SOURCE_PLAN_PATH: <source requirements or implementation-plan Markdown path>
WORKFLOW_CONFIG_PATH: <optional; defaults to WORKFLOW_DIR/workflow-config.json>
OUTPUT_PLAN_PATH: <optional distinct phased-plan Markdown path>
OUTPUT_TRACKER_PATH: <optional; defaults to OUTPUT_PLAN_PATH with .json extension>
FEATURE_SCOPE: <optional approved business feature and hard boundaries>
```

Resolve repository-relative input paths against REPO_ROOT, never against the workflow package's directory.
WORKFLOW_DIR is the directory of the prompt file being read; if the prompt is pasted without its location,
the caller must supply it. Resolve templates and config against WORKFLOW_DIR, and scripts against SCRIPT_DIR (defaulting to WORKFLOW_DIR/../script). The settings path, when
explicitly relative, is relative to REPO_ROOT. Never modify these reusable templates or settings while planning.

Read the source before choosing an output name. If OUTPUT_PLAN_PATH is omitted, use the project's existing,
unambiguous implementation-plan location and descriptive naming convention. If none exists, save alongside
the source as <source-stem>-phased-implementation-plan.md. Ensure normalized/resolved source and output paths
are distinct; if a derived name collides, choose a distinct descriptive suffix rather than overwrite a file.
Do not overwrite unrelated existing outputs; ask only when their intended replacement is unclear.

Creating this plan authorizes saving BOTH its Markdown and companion JSON tracker after all material decisions
are resolved and the quality audit passes. Do not implement the feature, run deployments/migrations against
live systems, change credentials/global settings, commit, push, or edit the source requirements.

## Goal and authority

Produce a decision-complete plan whose independently executable phases need no new product, architecture,
ownership, interface, migration, compatibility, validation, or test-scope decisions at execution time.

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

1. Establish REPO_ROOT, Git status and unrelated edits. For a non-Git project capture a file/hash baseline and
   document the review/whitespace alternative; never claim a Git check ran when unavailable.
2. Read applicable repository instructions. Discover authoritative documentation entrypoints from instructions,
   existing documentation indexes, manifests and relevant feature docs; no particular docs tree is mandatory.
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
8. Read WORKFLOW_CONFIG_PATH and validate it using SCRIPT_DIR/workflow_config.py. Confirm advertised
   native capabilities for native assignments, and installed/authenticated CLI/model access for external ones.
   Config membership alone does not establish availability. Do not log in, grant permissions or execute feature
   phases while authoring a plan. Surface unavailable required runtimes rather than silently substitute models.

Confirm every cited owner path and symbol. For a new item, identify the existing parent and naming convention;
label genuinely new names as proposed. Do not invent existing endpoints, fields, schemas, commands or tests.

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

For every dependency identify a C-NN provider contract, its exact consumer and an executable provider readiness
check. Dependencies must be necessary and minimal, not shared-module or chronological guesses. Split provider
subcontracts when consumers need independently testable subsets. Stable behavior predating this feature is an
existing prerequisite, not a fabricated dependency on a new phase.

State either an exact preauthorized prerequisite repair budget (files, behavior, provider test, docs, exclusions)
or a hard-stop rule. Never allow arbitrary provider reconstruction, changes to protected invariants, or cascading
through a third phase. Do not put missing domain behavior into a controller, adapter or UI consumer.

## Phase execution budget

Size for one worker attempt covering production work, owned tests, required docs and a small authorized repair.
Default to one primary contract. A second is permitted only when inseparable in the same owner/test fixture.
More than two contracts, roughly six production/config files, roughly eight integration/E2E scenario groups,
or independent subsystems triggers a split at an independently testable contract boundary. These are soft
caps: genuinely atomic work may remain together only with explicit justification and checkpoint boundaries.

Never mechanically split atomic behavior to obtain model diversity. Keep acceptance criteria intact. Plan
acceptance-critical behavior and focused tests first, broader tests next, required prose last. Add final
integration/E2E or documentation phases only for real remaining work; do not defer phase-owned tests/docs.

## Complexity and configurable model routing

Prefix every core implementation task with [low], [medium], or [high]. Phase complexity is the highest core
task complexity. File/test counts and routine companion documentation do not independently raise complexity.

| Complexity | Implementation reasoning |
| --- | --- |
| low | Localized, fully specified established patterns; isolated mappings, cleanup or fixture/presentation changes |
| medium | Bounded established-contract features; standard forms, tables, filters, hooks, pagination, loading/errors and straightforward validation |
| high | Coupled state/workflows, stale drafts, revision conflicts, bulk mixed outcomes, polling plus recovery, complex editors/custom interactive visualizations or substantial reasoning |

Determine frontend ownership from the primary writable component, not a feature heading or companion docs.
Apply routing.frontend[complexity] FIRST for frontend work, including cleanup and critical frontend changes.
Under the shipped defaults low/medium use the configured external model and high uses the configured native
frontend model. There is no separate security/risk override of that frontend mapping.

For non-frontend phases apply the first matching configured routing.non_frontend rule:

1. critical_or_complex: changes to critical security/data-integrity invariants, transactions/idempotency/
   concurrency, complex algorithms/calculations, novel integrations or substantial cross-component coordination.
2. mechanical: small fully specified pattern-based DTOs, adapters, validation, configuration, repetition and
   focused tests, without preceding critical/complex changes.
3. bounded: eligible established integrations, scoped fixes and evidence-grounded documentation.
4. fallback: cannot confidently qualify for the preceding lighter categories.

Established contracts, existing authorization guards, straightforward fully specified persistence patterns,
routine tests and companion docs do not automatically imply critical_or_complex. Assess the whole phase and
the risk it introduces. No target model distribution is required. The orchestrator's model stays unchanged.

Runtime/model allowlists and mappings have ONE authority: workflow-config.json, optionally overridden by the
explicit settings path. High reasoning is required for new assignments; actual support must be checked.
New entries preserve index, verbatim phase heading and initial pending status, and add these five strings:

```json
"execution": {
  "runtime": "<configured runtime>",
  "model": "<configured model>",
  "reasoning_effort": "high",
  "complexity": "<highest labelled core-task complexity>",
  "reason": "<phase-specific dominant task and owner-specific selection rationale>"
}
```

Replace every placeholder. Copy all five exact values into the Markdown phase's Execution model section.
Also record Verification ownership from the selected runtime settings. The tracker selects execution; a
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
6. **Dependency contract matrix:** C-NN, provider/consumer, exact interface/invariant, runnable provider check,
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

**Execution model**

- `runtime`: `<configured runtime>`
- `model`: `<configured model>`
- `reasoning_effort`: `high`
- `complexity`: `<low, medium, or high>`
- `reason`: `<phase-specific dominant task and routing rationale>`

**Verification ownership**

Write exactly `worker` or `coordinator` on the first line, resolved from settings, then explain as needed.
For coordinator-owned checks the coordinator executes
prerequisites and acceptance commands; the worker implements code/tests/docs using file tools only.

**Goal and deliverable**

Observable completed behavior, current behavior and the exact remaining gap.

**Primary writable scope**

One primary component/concern; exact production/config/migration and test/fixture paths, proposed new items,
and explicit protected boundaries. Record why the component is frontend or non-frontend for routing.

**Companion documentation**

Exact docs required by project instructions or affected behavior, with update scope. If none are required,
say why with evidence; never force a foreign docs tree or manufacture an edit to already-correct docs.

**Implementation tasks**

1. [low] Replace this illustrative task with ordered repository-grounded tasks and their assessed labels.

**Contracts produced**

C-NN interface/invariant, owner symbol, provider proof and runnable focused check, or None for a terminal phase.

**Prerequisites and bounded repair**

Each consumed C-NN and its exact consumer, check/cwd/environment, failure meaning, named repair files/test/docs
or hard stop. Also list stable existing prerequisites separately. No inferred transitive prerequisites.

**Interfaces and behavior**

Exact contracts/data flow, validation/security, concurrency/idempotency, errors, compatibility and migration
behavior relevant to this phase. Mark irrelevant concerns with evidence, not invented implementation work.

**Design constraints**

Applicable discovered design/accessibility rules and same-phase updates for new patterns, or no visual impact.

**Tests and validation**

Concrete acceptance-critical scenario groups, owner fixtures, exact commands and cwd, required services,
what each check proves, broader checks and known unrelated baseline. Identify verification ownership clearly.
Do not claim mocks/unit checks prove database, browser, deployment or live-provider acceptance.

**Checkpoint boundaries**

Small resumable boundaries with exact compile/focused-check evidence and authorized checkpoint path. For
coordinator-owned checks a worker may propose a boundary, but only coordinator checks verify it. A bounded
prerequisite-only repair can use the one continuation; it does not grant a second continuation allowance.

**Resumable execution order**

Exact critical behavior/test increments, broader checks and required docs; identify the next action at a stop.

**Acceptance criteria**

Observable behavior and contract evidence, required tests/docs, scope preservation and failure/stop conditions.
Acceptance criteria, tasks, produced contracts and checks must agree.

**Exclusions and later work**

Protected components, unrelated behavior and explicitly deferred ownership. No generic cleanup/upgrade allowance.

## Quality audit and save

Audit requirement coverage, one-phase atomic ownership, live paths/commands, minimal dependency edges,
complete provider contracts, bounded repairs, project-specific docs/design/database/E2E rules, execution-size
limits, checkpoints, resolved decisions and preserved source/unrelated changes. Simulate every phase as a
fresh worker reading only its supplied context; no phase can invent a missing provider or unresolved decision.

Check every core-task label, maximum phase complexity, semantic ownership and ordered routing rationale.
Verify settings membership AND actual runtime/model capability. Check verification ownership and the five
Markdown/JSON values. Unavailable capabilities or unresolved material decisions prevent finalization.

After all audit items pass, save both artifacts. Read them back, then run:

```text
python <SCRIPT_DIR>/workflow_config.py --config <WORKFLOW_CONFIG_PATH> --plan <OUTPUT_PLAN_PATH> --tracker <OUTPUT_TRACKER_PATH>
```

The utility checks structural invariants, not semantic classification or provider availability; report those
separately from the planner's reviewed audit. Run the project's whitespace/review checks on the two outputs
(git diff --check when available), confirm only authorized outputs changed, and summarize saved paths, phase
counts/assignments, verification ownership, audit results and external acceptance limits. Do not execute phases.
