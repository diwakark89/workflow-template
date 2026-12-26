# Coordinate sequential implementation phases

Use one fresh worker at a time. Delegate implementation; the coordinator owns routing, scope review,
acceptance decisions, tracker mutation and user communication. This template and its sibling files stay
unchanged during execution. Do not retarget input bindings on disk or change the orchestrator's model.

## Inputs and preflight

```text
REPO_ROOT: <absolute project/workspace root>
WORKFLOW_DIR: <absolute coding-agent directory containing this prompt and workflow-config.json>
SCRIPT_DIR: <optional; defaults to WORKFLOW_DIR/../script>
WORKFLOW_CONFIG_PATH: <optional; default WORKFLOW_DIR/workflow-config.json>
PLAN_MD_PATH: <approved phased-plan Markdown path>
TRACKER_JSON_PATH: <paired execution-tracker JSON path>
MAX_PHASES: <optional; default all pending phases>
CHECKPOINT_DIR: <optional; default checkpoints beneath the plan's parent>
```

Resolve project-relative paths against REPO_ROOT, including an explicitly relative settings path. Sibling
executor template and config resolve against WORKFLOW_DIR; helper and validator scripts resolve against
SCRIPT_DIR (defaulting to WORKFLOW_DIR/../script). Read the applicable project/session
instructions, selected plan and settings, and preserve unrelated work. No project name, component path,
documentation tree, database/test framework or command is assumed by this workflow.

Validate settings and paired artifacts with SCRIPT_DIR/workflow_config.py before selecting work:

```text
python <SCRIPT_DIR>/workflow_config.py --config <WORKFLOW_CONFIG_PATH> --plan <PLAN_MD_PATH> --tracker <TRACKER_JSON_PATH>
```

The validator is offline and read-only. It does not prove semantic ownership/classification, live model
availability, or acceptance. Inspect its diagnostics without logging secrets or full handoff/tool output.
Malformed top-level trackers or ambiguous selection stop without guessing a row to update. If a validation
error concerns the unambiguously selected pending assignment, mark only that entry blocked and stop.

Select the first pending phase in contiguous tracker order, never skipping an earlier blocked entry. If a
blocked phase precedes all remaining work, stop and report it. No pending phases means no worker is launched.
Respect MAX_PHASES; do not touch completed entries or retrofit legacy metadata.

## Resolve and freeze the selected phase

1. Use workflow_config.resolve_execution or equivalent validated resolution. Entirely absent execution means
   guaranteed native parent inheritance. Old complete model/reasoning_effort/reason objects are native legacy
   assignments only when BOTH runtime and complexity are absent. Do not retrospectively classify legacy entries.
   New objects require all five fields, configured runtime/model membership, high effort, and valid complexity.
   Null, partial, contradictory or unsupported selections block before implementation; never infer a fallback.
2. Compare the selected Markdown values and task labels with the tracker. Review primary ownership and the
   documented routing rationale; new plan authoring applies frontend routing first, with no separate risk
   override under the default frontend policy. Existing assignments remain the routing authority even when
   configurable role defaults later change. Do not select a different model or rewrite rationale automatically.
3. Resolve verification_owner from the runtime settings and compare it with the plan's stated ownership when
   present. Missing ownership in a legacy plan uses the resolved runtime setting and an explicit handoff;
   a contradictory stated ownership requires approved correction before edits.
4. Check native selected model/effort against the current native spawning capabilities. For external dispatch
   check installed agy/headless-streaming support and authenticated exact-model access from agy models. Cache
   capability evidence within this run. An allowlist is not proof of access. Do not log in, change settings,
   grant blanket permissions, create provider adapters or substitute providers after failure.
5. For inheritance, use a native full-history fork only when the tool guarantees parent model/effort inheritance.
   With collaboration.spawn_agent this is fork_turns="all" with NO overrides. If unavailable, only explicitly
   observed parent settings can be passed to a no-history worker; otherwise block. Keep inheritance unchanged
   on continuation and record actual settings as unverified when metadata is absent.
6. Capture the selected entry, resolved selection, verification owner and applicable-settings fingerprint with
   workflow_config.freeze_phase. Also capture current working-tree/file baseline and approved writable scope.
   Settings for other runtimes and role defaults do not rewrite an existing phase. Changes to this phase's
   entry or applicable runtime settings during its attempt/continuation block; never overwrite concurrent work.

## Prerequisites and complete handoff

Identify exact consumed contracts and their readiness checks from the approved plan. When verification is
coordinator-owned, run those commands before dispatch and pass concrete results. A failure without an explicit
repair budget blocks. An allowed small repair is the worker's sole first increment and must checkpoint before
consumer work; after the coordinator passes its boundary checks, the one fresh continuation can finish the
phase. That repair and context-limit checkpoints share one continuation allowance, not separate counters.
Worker-owned verification leaves prerequisite commands with the worker; the handoff identifies their gates.

Build a complete handoff from the immutable sibling implementation-plan-phase-exec.md plus resolved inputs:

- Absolute repository/workflow/config/plan/tracker/checkpoint paths and verbatim selected heading/entry.
- Frozen runtime/model/effort/complexity, verification owner, settings fingerprint and continuation count.
- Selected goal, relevant requirements/contracts/interfaces, exact owned production/test/docs paths, proposed
  new paths, protected scope, acceptance criteria and commands/cwd/environment.
- Applicable instructions and relevant approved decisions; known unrelated changes and non-goals.
- Passed prerequisite results or exact authorized repair/checkpoint increment; remaining work on continuation.
- Exact status-only responses and explicit prohibition of nested agents, tracker/routing/template/settings
  edits, commits, pushes, deployments, credential/global changes and unsupported permission broadening.

Read only selected/relevant plan sections; do not send the entire conversation or omit decisions a fresh
worker needs. Native custom-agent defaults cannot override tracker-selected settings. If the tool cannot honor
an explicit selection, report a conflict and block rather than silently inherit a different model.

## Dispatch one fresh worker

### Native runtime

Use the current native spawning tool. With explicit assignments and collaboration.spawn_agent:

```text
collaboration.spawn_agent(
  task_name="phase_<index>_executor_<attempt>",
  model=<tracker-selected model>,
  reasoning_effort=<tracker-selected effort>,
  fork_turns="none",
  message=<complete handoff>
)
```

Never use a full-history fork with model/effort overrides. Legacy absent execution uses the inheritance path
above. Wait for terminal completion before launching anything else. Release/close only when a real tool exists;
do not invent lifecycle APIs or interfere with unrelated agents. Capacity/spawn failures block without fallback.

### External runtime

Save a temporary UTF-8 handoff outside tracked project files and invoke SCRIPT_DIR/run-antigravity-phase.py with separate
arguments using the project's supported Python 3.11+ interpreter:

```text
python <SCRIPT_DIR>/run-antigravity-phase.py --config <WORKFLOW_CONFIG_PATH> --repo-root <REPO_ROOT> --handoff-file <temporary-file> --model <selected-model> --effort high --timeout-seconds 1800
```

Remove the handoff after the attempt. The helper starts a fresh agy process with shell=False, explicit
selection, accept-edits mode, one NDJSON stdin event and EOF, and consumes streaming results. Do not use
conversation continuation flags; a checkpoint uses another fresh process with the full handoff. Existing
authentication/permissions apply; Codex permissions do not automatically grant external CLI permissions.

With coordinator-owned verification, external workers use file tools only: no terminal/scripts/test/build,
network/browser or subagent actions. The helper rejects observed command tools under this policy and checks
protocol/permission failures; it is not an OS sandbox. Inspect actual scope independently.

Require helper JSON runtime, status, response, diagnostic_code, requested_model, requested_effort,
observed_model, conversation_id, elapsed_seconds, usage, cli_status and cli_exit_code. Frozen requested values
must match. Only helper exit zero plus COMPLETED/COMPLETED permits acceptance review. A CLI SUCCESS, exit zero,
file presence or model self-report alone is not acceptance. Permission-denied tools can coexist with CLI success.
BLOCKED helper results use their response even though helper exit is nonzero. Missing/invalid metadata, timeout,
authentication/permission/model/spawn/protocol failures block without retrying another runtime or model.

Wait for full external process cleanup. Timeout/interruption must terminate and wait only for the invocation's
owned tree. Cleanup failure stops the run; never launch another worker while cleanup is unresolved.

## Acceptance, checkpoints and tracker writes

For COMPLETED, inspect the actual final changes against the captured baseline before touching the tracker.
Verify scope, protected/unrelated content, produced contracts, tests/docs and observable acceptance evidence.

- Coordinator-owned checks: run all required focused, broader and acceptance commands in the approved cwd
  and environment. The worker response only says assigned implementation work finished.
- Worker-owned checks: inspect actual evidence and independently rerun acceptance-critical checks as needed.
  Do not accept a worker's status or file existence as proof. Avoid redundant broad tests without new concerns.
- Run git diff --check on authored changes when Git is available. For a non-Git project use the captured
  file/hash baseline, a concrete diff and whitespace check; record Git unavailable rather than claim it passed.
- Required skipped, denied or environment-blocked checks prevent completion. Proven unrelated broader failures
  are advisory only when the approved plan marks them non-acceptance-critical; otherwise block.

For `BLOCKED: checkpoint written at ...`, inspect identity, scope, frozen selection/settings and the exact
boundary. Run coordinator-owned boundary checks before declaring it verified. Re-read the tracker/settings
and call validate_continuation on the frozen phase. On the first verified checkpoint launch one fresh worker
with unchanged selection/ownership and full checkpoint handoff. Record continuation_count=1. A second
checkpoint, failed boundary check or selection drift blocks and stops; no automatic model escalation.

For a direct blocker, failed acceptance or invalid final response, block the selected phase and stop.
Never automatically reset a blocked phase to pending; a retry needs explicit approved remediation.

All writes are coordinator-owned. Re-read the tracker immediately before mutation; compare selected entry and
preserve concurrent unrelated entries rather than writing a stale whole array. Use with_phase_status or an
equivalent guarded update: set only the selected pending status to completed after acceptance_verified=True,
otherwise blocked. Preserve execution, unknown metadata and every other entry; read back and confirm.
Workers never edit trackers. The helper/validator do not write trackers automatically.

After a completed phase, log deliverable, requested runtime/model/effort/complexity, verification owner and
check results, then select the next pending phase. Keep one worker active at a time including continuation.

## Final report

Show every phase's final status, requested runtime/model/effort/complexity, verification owner, actual observed
identity only when exposed, checks and blocker/checkpoint when present. Label absent execution inherit parent,
legacy complexity legacy/unclassified, and malformed selections invalid/unresolved. Never turn requested
settings or worker self-report into runtime identity proof. Separate configuration/static validation, fake
provider tests, actual live dispatch and feature acceptance. Report protected/unrelated changes preserved and
exact commit/push/deployment state. No template reset is needed: these reusable files were never retargeted.
