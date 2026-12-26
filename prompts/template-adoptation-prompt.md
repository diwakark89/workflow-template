# Adapt the implementation workflow to this project

## Inputs

TEMPLATE_ROOT: C:\DK_World\IT\MyProjects\Documents-Template\prompts
PROJECT_ROOT: C:\DK_World\IT\MyProjects\simple-german-learn
PROJECT_PROMPTS_DIR: prompts
ADDITIONAL_AUTHORIZED_REFERENCE_FILES: []

PROJECT_PROMPTS_DIR is relative to PROJECT_ROOT.

## Objective

Convert the reusable workflow into project-specific prompts and scripts.

Inspect the actual project first. Preserve its current architecture, ownership,
security restrictions, documentation conventions and verification requirements.

Produce a working, self-contained package that does not depend on TEMPLATE_ROOT
after migration. Perform the adaptation and verification; do not implement any
application feature or execute an implementation plan.

If the session is in Plan Mode or read-only, inspect and present the proposed
changes without writing files.

## Required destination layout

<PROJECT_ROOT>/<PROJECT_PROMPTS_DIR>/
  README.md
  coding-agent/
    implementation-phase-create-prompt.md
    implementation-phase-sub-agent-executor.md
    implementation-plan-phase-exec.md
    phased-implementation-execution-tracker.json
    workflow-config.json
  script/
    workflow_config.py
    run-antigravity-phase.py
    test_workflow_config.py
    test_run_antigravity_phase.py
  legacy/
    <UTC migration timestamp>/
      <preserved original files and migration manifest>

Use these path meanings consistently:

- PROMPTS_ROOT: the destination prompts directory.
- WORKFLOW_DIR: PROMPTS_ROOT/coding-agent.
- SCRIPT_DIR: PROMPTS_ROOT/script.
- WORKFLOW_CONFIG_PATH: WORKFLOW_DIR/workflow-config.json.

Do not continue using the former assumption that prompts, scripts and settings
are all siblings.

## 1. Inspect before editing

Read:

- Applicable root and nested AGENTS.md files.
- Architecture and documentation entrypoints identified by the project.
- Existing project-specific workflow prompts and scripts.
- Relevant package manifests, build files and test configurations.
- Documentation, database, design-system and E2E ownership rules.
- The complete source workflow package.

Capture Git status and hashes of files that must remain unchanged.

Determine the actual project name, components, protected paths, documentation
locations, plan/checkpoint conventions, toolchain requirements and validation
commands. Verify cited paths and commands through repository evidence.

Existing project prompts are useful evidence of local requirements, but their
hardcoded feature selections and older workflow protocols are not automatically
authoritative.

Do not read private environment files or credentials.

## 2. Preserve existing versions

Identify only workflow files being replaced or relocated. Do not archive the
entire prompts directory.

Before replacement, preserve their exact bytes under:

  PROMPTS_ROOT/legacy/<UTC timestamp>/<original relative path>

Create a migration manifest recording:

- Original path.
- Canonical replacement path.
- Archive path.
- Original SHA-256.
- Migration reason.

Preserve unrelated sections of an existing prompts README.

Do not overwrite unrelated files or discard dirty edits. Merge legitimate local
workflow customizations; ask only when a material conflict cannot be resolved
from the current instructions and evidence.

A nonempty tracker may be an active execution artifact. Never reset, relocate
or archive an active plan, tracker or checkpoint merely because its filename
resembles a template. Preserve it and report any compatibility issue.

Remove obsolete active workflow copies only after their archived bytes are
verified and the canonical replacements pass validation. Do not leave two
undocumented canonical versions.

Resolve and verify archive/destination paths before moving files. Never delete
the whole prompts directory.

## 3. Tailor the prompts

Use the reusable templates for workflow capabilities and the destination
project's current instructions for project requirements.

Replace generic discovery guidance with verified project-specific references
where those references are established, including:

- Production component boundaries and protected components.
- Documentation indexes, feature templates and ownership maps.
- Design/accessibility guidance and existing UI patterns.
- Database schema, migration and test-database policies.
- Existing unit, integration and E2E infrastructure.
- Exact validation commands, working directories and toolchain requirements.

Keep the resulting prompts reusable across features within this project.
SOURCE_PLAN_PATH, active plan/tracker paths, selected phase and checkpoint are
per-run inputs. Do not preserve an old feature document or phase selection as
the default.

Do not import requirements from another project. Do not create application
directories, services, database mechanisms or E2E infrastructure simply because
they appeared in a template.

Preserve:

- Requirement reconciliation and atomic phase traceability.
- Minimal provider/consumer contracts and readiness checks.
- One primary writable concern per phase.
- Phase-size limits and bounded prerequisite repairs.
- Core-task complexity labels and maximum-task phase complexity.
- Phase-owned tests and applicable documentation.
- Explicit acceptance criteria and checkpoint boundaries.

Use the current template response/checkpoint protocol consistently across all
three prompts. Document differences from older project versions rather than
mixing incompatible protocols. Leave existing execution artifacts unchanged.

## 4. Migrate and adapt the scripts

Copy all required Python scripts and tests into SCRIPT_DIR.

Repair their paths for the grouped layout:

- workflow_config.py must find its default configuration at
  SCRIPT_DIR/../coding-agent/workflow-config.json.
- Default discovery must be based on __file__, independent of the caller's
  working directory.
- Preserve the explicit --config override and document its resolution.
- Keep Python sibling imports working from SCRIPT_DIR.
- Update every prompt and README command to invoke scripts through SCRIPT_DIR.
- Update tests that previously expected the tracker/config beside the scripts.
- Copied-package fixtures must copy the complete canonical grouped package,
  including coding-agent and script, rather than copying only SCRIPT_DIR.
- Exclude legacy archives and unrelated project prompts from fixture copies.

Do not hide path errors with machine-specific absolute paths, global PYTHONPATH
changes, silent configuration fallbacks or duplicate settings files.

Retain standard-library-only scripts. Keep project business rules and build
commands in the prompts/documentation; do not embed application logic into the
process adapter.

Preserve adapter arguments, structured results, NDJSON transport, timeout,
permission/authentication failure handling and invocation-owned cleanup.

Keep workflow-config.json compatible with its supported schema. Do not add
arbitrary project-context keys that its validator cannot accept.

## 5. Preserve routing and execution guarantees

Retain configured model defaults and high reasoning unless the user has
explicitly approved a project-specific override.

Preserve:

- Frontend complexity routing before non-frontend risk rules.
- Complete five-field execution metadata for new phases.
- Legacy absent-execution inheritance and complete three-field compatibility.
- Tracker authority without automatic reassignment.
- Sequential fresh workers and no nested delegation.
- Coordinator-only tracker mutation and independent acceptance.
- Frozen runtime/model/effort/complexity, verification ownership and applicable
  settings through checkpoint continuation.
- One checkpoint continuation, shared with prerequisite-repair checkpoints.
- No automatic provider fallback, escalation or permission broadening.

By default, Antigravity workers use file tools and the coordinator runs their
checks. Native workers retain their checks plus coordinator verification.

A worker response alone never completes a tracker entry.

## 6. Repair references safely

Find references to the old workflow locations.

Update references inside the authorized prompts directory. Classify historical
references separately; do not rewrite completed plans or historical evidence.

Outside the prompts directory, modify only files explicitly listed in
ADDITIONAL_AUTHORIZED_REFERENCE_FILES.

Otherwise report the exact external references and recommended corrections.
Do not claim all repository references are migrated while unresolved ones remain.

Keep TEMPLATE_ROOT read-only.

## 7. Verify the adapted package

Run from the destination project:

1. Configuration validation without --config, proving default discovery works.
2. Configuration validation with the explicit canonical settings path.
3. All workflow/adapter unit tests under SCRIPT_DIR.
4. Paired Markdown/JSON validation using disposable fixtures.
5. Copied grouped-package tests from different working directories, including
   paths containing spaces and Unicode.
6. Whitespace checks covering new files as well as tracked changes.
7. Hash checks confirming archived originals, source templates and protected
   project files remain intact.

Include regression coverage for grouped paths/imports, legacy trackers,
Markdown/JSON equality, complexity aggregation, configuration overrides,
checkpoint preservation, unsupported selections and failed acceptance.

Use fake providers/local subprocess fixtures only. Do not invoke live models,
run application suites/builds/E2E, deploy, access live databases, install
dependencies or change global configuration.

Inspect application manifests to tailor commands; do not execute those
application commands as part of this prompt migration.

Do not weaken tests merely to accommodate migration failures. Report any
environment limitation precisely.

## Final report

Provide:

- Canonical destination structure and how to invoke each workflow step.
- Project-specific rules incorporated, with evidence.
- Script/path changes and configuration behavior.
- Archived files and manifest location.
- Tests actually run and their results.
- Remaining external references or compatibility blockers.
- Confirmation that source templates, application code, existing execution
  artifacts, credentials and personal agent configuration were preserved.

No staging, commits, pushes, deployments or feature implementation are included.