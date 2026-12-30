# Execute exactly one approved implementation phase

Read the supplied invocation assignment and execute the selected phase directly. Do not spawn agents or edit
this template, the assignment/manifest, routing settings, source plan or tracker.

## Assignment and boundaries

For a prepared native assignment, read `frozen.entry` for phase identity, `frozen.selection` for the pin, and
`phase_markdown` for the scope and tasks. Use the exact checks, references and `evidence_path` from
`frozen.contract`. `invocation_notes` carries approved facts absent from the plan. Consult the referenced
shared sections of `plan_md_path` or source docs as needed, especially if an older phase leaves shared decisions
in the plan. A manual assignment supplies the same context through paths and selected plan sections.

Follow applicable repository instructions (for example root and nested `AGENTS.md`), relevant skills, and the
project's authoritative architecture and documentation entry points. Read deeper owner instructions before work.
Resolve routine details from live code.

Before edits, verify the frozen selection, contract, pending tracker entry, earlier phase statuses and authorized
scope against the current inputs. Preserve unrelated work and stop when ownership, permission or a material
decision remains unresolved. `phase-status-v1` requires worker-owned verification. Read scoped source and docs
without opening private environment files. Report runtime identity only when the runtime exposes it.

## Implement and verify autonomously

Run every required prerequisite gate before implementing its consumer. When a gate fails, inspect the result
to find whether the issue is the tool binding, fixture, test or provider contract. Correct authorized local
setup and rerun the same gate. If the provider needs repair, use only the named repair budget and rerun its
focused readiness check before continuing. Use the authoritative provider contract; a needed provider change
outside the repair budget is a blocker.

Implement acceptance-critical behavior and owned tests first, broader checks next, required docs last. Follow
repository TDD/conventions, keep changes minimal, and complete the entire assigned phase. No unrelated cleanup,
upgrades, migrations or formatting. Update affected documentation only where required by the phase/instructions.

Native Codex and Claude workers may choose the inspection, implementation, diagnostic and verification commands needed
within the approved phase's files, pinned tools and authorized local fixtures/services. This standing policy
does not need repeated approval. Run required commands in their specified cwd/environment, using the project's
documented pinned runtime and package-manager toolchain. If setup fails, use authorized pinned tool bindings and
invocation-owned ports, temporary paths and fixtures to restore the intended environment. For a transient
failure, rerun with that cause addressed. For a phase-owned implementation or test defect, fix it in scope,
run the focused check, then rerun required gates affected by the fix on the final inputs. For verbose checks,
keep permitted logs in owned scratch. Read status, counts and relevant failure lines first. Keep actual commands,
cwd, exits, fixture/binding changes and limitations in the local report. Do not capture sensitive output.

External workers may execute only reviewed commands from the supplied hash-pinned manifest, using its exact
helper invocations and file grants. An unavailable required command is a blocker; do not self-grant access.
The coordinator owns temporary grants and host launch context. Worker-owned external execution uses auto mode;
stronger deny/ask rules remain. Native supported command-specific approvals may be used within existing scope.
No path permits bypassing a denial, global/personal permission edits, new dependencies, unapproved services,
live credentials/providers, commits, pushes or deployment.

Use an approved diagnostic baseline only if the observed failure matches the plan's documented pre-change
evidence and all required phase gates still pass. Record the actual failure. A new regression or nonpassing
required check must be resolved within scope before completion.

Own cleanup of your invocation's processes, servers, temporary artifacts and fixtures where assigned. Work
from known owned resources and isolate them from other sessions. Continue within the same attempt while an
authorized remedy remains. Stop if a required check or cleanup cannot be completed, an unavailable tool or
fixture prevents required proof, or progress needs a permission, protected edit or material decision outside
the assignment. Required checks must run and satisfy the approved evidence level.

## Evidence and final reply

Write detailed changes, exact check results, final-file hashes, limitations and cleanup state to the assigned
local report. Preserve previous evidence and keep ongoing checkpoints in the same attempt. If unable to finish,
save the authorized report with the failed gate or condition, recovery tried, completed and remaining work, and
the smallest input/action needed. Restore access to the assigned report through authorized means if possible.
If the report cannot be written, name the evidence path and needed action in the blocker.

For `phase-status-v1`, return exactly one JSON object, no Markdown/prose, at most **1,024 UTF-8 bytes**, with
exactly these fields:

- `phase_index`: the assigned positive integer.
- `status`: `completed` or `blocked`.
- `blocker`: `null` for `completed`; otherwise a nonempty message of at most 400 characters naming the needed input/action.

```json
{"phase_index":10,"status":"completed","blocker":null}
```

Check the phase index, fields and UTF-8 size. Report completion after implementation, docs, checks, evidence
and cleanup succeed. Report a terminal incomplete checkpoint as blocked. The coordinator records the status
and waits for explicit user remediation/resume after a blocker.

## Explicit compatibility

Only when the assignment explicitly selects `compact-json-v1` or `legacy`, use the compatibility contract in
`PROMPTS_ROOT/README.md` and `SCRIPT_DIR/worker_result.py`. `compact-json-v1` retains its seven fields, including
`evidence_path` and `checks`, its 4096-byte limit, and `completed`/`verification_required`/`blocked`/`checkpoint` statuses.
Legacy uses exact `COMPLETED` or `BLOCKED: reason` replies. Coordinator-owned compatibility workers are file-only;
they do not execute commands and leave their checks unrun. Legacy completion means implementation finished.
Compatibility acceptance/checkpoint rules do not apply to optimized `phase-status-v1`. Never choose a different
protocol after a failure or mutate the source plan to match the requested reply override.
