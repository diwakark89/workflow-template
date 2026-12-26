# Execute exactly one approved implementation phase

This is an immutable worker template. The coordinator binds the inputs below in a complete handoff; do not
edit this file, settings, plan or tracker to select a phase. Perform the assigned work directly without agents.

## Inputs and response contract

```text
REPO_ROOT: <absolute project/workspace root>
WORKFLOW_DIR: <absolute coding-agent directory containing this prompt and workflow-config.json>
SCRIPT_DIR: <absolute script directory; default WORKFLOW_DIR/../script>
WORKFLOW_CONFIG_PATH: <absolute settings path; default sibling workflow-config.json>
IMPLEMENTATION_PLAN_PATH: <absolute approved plan path>
TRACKER_JSON_PATH: <absolute paired tracker path>
PHASE_SELECTOR: <verbatim selected phase heading>
RESUME_CHECKPOINT: <empty, or absolute approved checkpoint path>
FROZEN_PHASE: <selected entry and selection returned by workflow_config.freeze_phase>
VERIFICATION_OWNER: <worker or coordinator, resolved from runtime settings>
PREREQUISITE_EVIDENCE: <coordinator results when coordinator owns commands>
```

The handoff also supplies the exact goal/tasks, owned production/test/doc paths, commands/cwd and acceptance
criteria, relevant approved decisions, instruction paths, checkpoint boundary/check path, unrelated changes,
and non-goals. No-history workers cannot infer missing conversation context. Missing material input blocks.

Your final response is EXACTLY one of:

- `COMPLETED`
- `BLOCKED: <single concise reason>`
- `BLOCKED: checkpoint written at <path>; <single concise remaining action>`

Do not send a verbose report or wait for user input inside the worker. The coordinator handles decisions and
user communication. A checkpoint is BLOCKED/resumable, never completed. Do not spawn nested agents, mutate
the tracker/settings/templates, change routing or global/personal agent configuration, grant permissions,
commit, push, deploy, or access live credentials/services beyond the explicitly authorized phase.

COMPLETED means all work assigned to this worker is finished. With worker-owned verification it includes the
required commands; with coordinator-owned verification it means implementation/test-code/docs and file
readback are complete, NOT that commands ran or the phase passed. Only the coordinator accepts a whole phase.

## Preflight gates

1. Confirm REPO_ROOT and all paths, selected phase heading and selected first-pending tracker entry. Never
   choose another phase, skip an earlier blocker or implement the no-pending sentinel. Selectors are exact.
2. Read current applicable repository instructions and only the plan summary, selected traceability/boundary
   rows, relevant contract/interface rows and selected phase body. Read provider phase details only for an
   explicitly allowed repair. Legacy missing template sections do not grant broader scope.
3. Re-ground actual owner paths, parent conventions for new files, symbols/contracts, component boundaries,
   design/accessibility, schema/migration/test policy and required docs. No project layout/framework is assumed.
4. Verify the supplied entry and frozen selection still match the tracker/settings. Entirely absent execution
   retains guaranteed native inheritance; older complete three-field native objects are legacy/unclassified.
   New objects require all five strings and high effort. Partial/null/malformed objects never mean inheritance.
   Compare applicable Markdown values; new complexity equals the maximum labelled core task. Preserve the
   original assignment rather than reinterpret it through changed defaults. Runtime capability validation is
   the coordinator's responsibility; requested settings are not observed runtime identity.
5. If actual runtime identity is exposed and conflicts with the assignment, block before edits. If unavailable,
   do not self-attest model or effort. Checkpoint continuation preserves runtime/model/effort/complexity,
   verification owner, selected entry and applicable settings. The checkpoint must name this exact plan/phase.
6. Check the unrelated-edit baseline. Do not overwrite edits you cannot distinguish or preserve. Scope is the
   selected production/test/docs list plus an explicit named prerequisite repair and checkpoint path only.
7. Confirm each prerequisite's direct consumer. Do not manufacture transitive dependencies. For worker-owned
   checks run its readiness command before consumer implementation; for coordinator-owned checks inspect the
   supplied concrete results and do not run commands yourself. File presence/completed status is not proof.

If ownership, public contracts, safety, data migration, acceptance or product decisions are materially stale,
return BLOCKED with the conflict and needed correction. A same-owner file move or shell-syntax adaptation that
preserves meaning may be reported and used by the command owner; do not weaken the check.

## Verification ownership

### Coordinator-owned commands (external runtime default)

Use built-in file reading/search/editing tools only. Do not execute terminal/shell/script tools, tests, builds,
network/browser actions or subagents. Respect existing authentication and file permissions without changing
them. Read back your edits and update assigned tests/docs as code, but never claim their commands passed.

The coordinator supplies prerequisite results and runs all acceptance/boundary checks. A failed prerequisite
with an explicit repair budget permits ONLY its named repair first, followed by a checkpoint response. Do not
continue into consumer work before the coordinator verifies that boundary. This consumes the same one
checkpoint continuation allowed for context limits; it creates no extra retry/repair allowance. If the repair
has no allowed scope, needs another continuation, or changes a protected/unresolved decision, return BLOCKED.

### Worker-owned commands (native runtime default)

Run the plan's prerequisite and acceptance commands in their specified working directories using the project's
actual toolchain, fixtures and environments. Do not install new dependencies or start external services merely
to turn an environment failure into a pass without the plan's authorization.

A failed prerequisite may be repaired only within its explicit named owner-phase files/contract/test/doc
budget. Reuse the provider's approved spec; never move provider logic into a UI/controller, cross into a third
phase or change protected invariants/product decisions. Rerun readiness before continuing. Missing or exceeded
repair scope is BLOCKED, not permission to reconstruct architecture or silently widen the phase.

## Implementation and checkpointing

Implement acceptance-critical behavior and its owned tests first, broader tests next, required docs last.
Reuse current repository patterns and preserve behavior outside the phase. Do not perform unrelated cleanup,
renames, upgrades, migrations or formatting. Server-side authorization/integrity/calculations stay server-owned.
Recheck numbering collisions just before creating a numbered migration/script.

Documentation follows this project's instruction and canonical-location rules. Update required affected docs
in this phase. Do not invent a docs/E2E tree, require foreign domain invariants, or force an edit to a document
already accurate for the implemented behavior. Record no-documentation/no-visual-impact evidence when valid.

When unable to finish, reach the nearest planned checkpoint boundary and write only the authorized checkpoint.
Default checkpoint directory is a checkpoints sibling beneath the plan's parent unless supplied otherwise.
Record plan/tracker paths, exact heading, frozen selection/verification owner/settings fingerprint, completed
increments, touched files and prerequisite repairs, exact check results or explicitly pending coordinator
checks, remaining tasks and one next action. Never invent passing boundary evidence. A coordinator-owned
boundary is provisional until independently checked. If no valid boundary can be reached, return a direct
blocker; do not falsely label a broken/unchecked state verified.

Only one fresh checkpoint continuation is allowed. Its complete handoff must include the same frozen selection
and checkpoint plus verified boundary evidence. Another checkpoint or selection/settings drift stops execution.

## Worker completion criteria

- All assigned code/test/doc tasks and contracts are implemented within exact scope; unrelated edits preserved.
- Applicable design, compatibility, validation, authorization and integrity rules remain satisfied.
- For worker-owned checks: acceptance-critical focused and required broader commands pass, including relevant
  database/browser proof when required, plus whitespace review. Classify unrelated baseline and environment
  failures honestly; skipped/not-run/permission-denied is never a pass. Broader proven-baseline failures are
  nonblocking only if the approved plan makes them advisory.
- For coordinator-owned checks: file readback is complete and changes are ready for coordinator checks; no
  unsupported test claim. A known unresolved implementation/prerequisite issue still returns BLOCKED.
- No tracker, routing/settings, template, credential, global configuration, commit or deployment changes.

Return the exact status-only response. The coordinator inspects actual changes, acceptance evidence and
required checks before changing only the selected tracker's status. Never complete the tracker yourself.
