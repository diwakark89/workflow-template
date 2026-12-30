# Adapt the implementation workflow to this project

## Inputs

TEMPLATE_ROOT: <absolute path to this repository's prompts directory>
PROJECT_ROOT: <absolute path to target project root>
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

This prompt adapts the implementation workflow only. It does not adapt the
documentation templates or write documentation; use
`documentation-adaptation-prompt.md` for that.

If the session is in Plan Mode or read-only, inspect and present the proposed
changes without writing files.

## Required destination layout

```text
<PROJECT_ROOT>/<PROJECT_PROMPTS_DIR>/
  README.md
  ai-chat/                                      (optional)
    brainstorming-feature.md
    tdd-handoff.md
  coding-agent/
    implementation-phase-create-prompt.md
    implementation-phase-sub-agent-executor.md
    implementation-plan-phase-exec.md
    phased-implementation-execution-tracker.json
    chatgpt-workflow-config.json
    claude-workflow-config.json
    gemini-workflow-config.json
  script/
    phase_invocation.py
    workflow_config.py
    worker_result.py
    run-antigravity-phase.py
    run-phase-command.py
    test_workflow_config.py
    test_worker_result.py
    test_run_antigravity_phase.py
    test_run_phase_command.py
  legacy/
    <UTC migration timestamp>/
      <preserved original files and migration manifest>
```

Use these path meanings consistently:

- `PROMPTS_ROOT`: the destination prompts directory.
- `WORKFLOW_DIR`: `PROMPTS_ROOT/coding-agent`.
- `SCRIPT_DIR`: `PROMPTS_ROOT/script`.
- `WORKFLOW_CONFIG_PATH`: `WORKFLOW_DIR/chatgpt-workflow-config.json`, `WORKFLOW_DIR/claude-workflow-config.json`,
  or `WORKFLOW_DIR/gemini-workflow-config.json` (strictly one runtime per file).

Do not assume that prompts, scripts, and settings are all siblings.

## 1. Inspect before editing

Read:

- Applicable root and nested `AGENTS.md` (or equivalent instruction) files.
- Architecture and documentation entrypoints identified by the project.
- Existing project-specific workflow prompts and scripts.
- Relevant package manifests, build files, and test configurations.
- Documentation, database, design-system, and E2E ownership rules.
- The complete source workflow package.

Capture Git status and hashes of files that must remain unchanged.

Determine the actual project name, components, protected paths, documentation
locations, plan/checkpoint conventions, toolchain requirements, and validation
commands. Verify cited paths and commands through repository evidence.

Do not read private environment files or credentials. A file whose name suggests
a credential or secret is never opened, hashed, copied, moved or archived, even
inside `PROMPTS_ROOT`. Report its path, and whether Git tracks it, in the final
report.

## 2. Preserve existing versions

Identify only workflow files being replaced or relocated. Do not archive the
entire prompts directory.

Match existing files to destination files by purpose, not only by name. An older
prompt saved under another name (for example a numbered brainstorming prompt) is
archived with its replacement, so two active copies do not remain.

If more than one workflow version exists (for example `coding-agent` and
`coding-agent-v2`), establish which is active from instruction files, trackers,
plans and Git history. Merge project requirements from the active one. If the
evidence does not settle it, ask before replacing or archiving any of them.

Before replacement, preserve their exact bytes under:

```text
PROMPTS_ROOT/legacy/<UTC timestamp>/<original relative path>
```

Create a migration manifest recording:
- Original path.
- Canonical replacement path.
- Archive path.
- Original SHA-256.
- Migration reason.

Preserve unrelated sections of an existing prompts README. Do not overwrite
unrelated files or discard dirty edits. Never reset, relocate, or archive a
nonempty active tracker, plan, or checkpoint. Remove obsolete active workflow
copies only after archived bytes are verified and replacements pass validation.

## 3. Tailor the prompts

Use the reusable templates for workflow capabilities and the destination
project's current instructions for project requirements. Where a template default
differs from an established project convention, the project's convention wins;
record the difference in the final report. Replace generic
discovery guidance with verified project-specific references where established:

- Production component boundaries and protected components.
- Documentation indexes, feature templates, and ownership maps.
- Design/accessibility guidance and existing UI patterns.
- Database schema, migration, and test-database policies.
- Existing unit, integration, and E2E infrastructure.
- Exact validation commands, working directories, and pinned toolchain.

Keep prompts reusable across features within the target project. Do not import
requirements from another project or leave hardcoded paths/feature names from
an unrelated repo.

Preserve:
- Requirement reconciliation and atomic phase traceability.
- Minimal provider/consumer contracts and readiness checks.
- One primary writable concern per phase.
- Phase-size limits and bounded prerequisite repairs.
- Core-task complexity labels and maximum-task phase complexity.
- `phase-status-v1` (with `Worker handoff` and `Worker contract`) plus explicit
  `compact-json-v1` and `legacy` compatibility documentation.

## 4. Migrate and adapt the scripts

Copy all 9 Python files (4 scripts + 5 unit tests, excluding `__pycache__`) into `SCRIPT_DIR`.

Before replacing a script, list every other Python file in `SCRIPT_DIR` and every
file that imports a module being replaced. For each project test outside the nine
files: port it if it covers behavior the new scripts still have, or archive it
with the migration manifest if it only covers replaced behavior. Record the
choice. Verification step 5 must finish with no errors.

Verify their grouped-layout defaults:
- `workflow_config.py` and `phase_invocation.py` default `DEFAULT_CONFIG` to
  `SCRIPT_DIR/../coding-agent/chatgpt-workflow-config.json` via `__file__`;
  `run-antigravity-phase.py` defaults to `gemini-workflow-config.json`.
- Preserve explicit `--config` overrides.
- If the target project uses a different manifest path than
  `<repo-root>/workflow-invocations/<attempt>/commands.json`, update
  `run-phase-command.py` and `test_run_phase_command.py` together while keeping
  all containment, symlink, and SHA-256 checks intact.
- Update `test_workflow_config.py`'s allowlist and path constants if filenames differ.
- Keep all scripts standard-library-only. Do not embed application logic into
  the process adapters.

Keep `chatgpt-workflow-config.json`, `claude-workflow-config.json`, and
`gemini-workflow-config.json` compatible with `schema_version: 1` and strictly
single-runtime (`len(runtimes) == 1`).

## 5. Preserve routing and execution guarantees

Retain configured model defaults and high reasoning unless the user explicitly
approves a project-specific override.

Preserve:
- Frontend complexity routing before non-frontend risk rules.
- Complete five-field execution metadata for new phases.
- Legacy absent-execution inheritance and complete three-field compatibility.
- Tracker authority without automatic reassignment.
- Sequential fresh workers and no nested delegation.
- Pure guarded tracker updates via `with_phase_status`.
- Frozen runtime/model/effort/complexity, verification ownership, and applicable
  settings across invocation/continuation.
- No automatic provider fallback, escalation, or permission broadening.

## 6. Repair references safely

Update references inside `PROJECT_PROMPTS_DIR`. Classify historical references
separately; do not rewrite completed plans or historical evidence. Outside
`PROJECT_PROMPTS_DIR`, modify only files listed in
`ADDITIONAL_AUTHORIZED_REFERENCE_FILES`. Keep `TEMPLATE_ROOT` read-only.

## 7. Verify the adapted package

Run from the destination project:

1. `python -B <SCRIPT_DIR>/workflow_config.py` (default discovery).
2. `python -B <SCRIPT_DIR>/workflow_config.py --config <WORKFLOW_DIR>/chatgpt-workflow-config.json`.
3. `python -B <SCRIPT_DIR>/workflow_config.py --config <WORKFLOW_DIR>/claude-workflow-config.json`.
4. `python -B <SCRIPT_DIR>/workflow_config.py --config <WORKFLOW_DIR>/gemini-workflow-config.json`.
5. `python -B -m unittest discover -s <SCRIPT_DIR> -p "test_*.py" -v`.
6. Default discovery from an unrelated cwd.
7. Whitespace checks (`git diff --check`) covering new and modified files.
8. Hash checks confirming archived originals, source templates, and protected files remain intact.

Use fake providers and local subprocess fixtures only. Do not invoke live models,
run application builds/E2E, deploy, access live databases, install dependencies,
or change global configuration.

## Final report

Provide:
- Canonical destination structure and how to invoke each workflow step.
- Project-specific rules incorporated, with evidence.
- Script/path changes and configuration behavior.
- Archived files and manifest location.
- Project tests ported or archived, and why.
- Credential-like files found, by path only.
- Tests actually run and their results.
- Remaining external references or compatibility blockers.
- Confirmation that source templates, application code, existing execution
  artifacts, credentials, and personal agent configuration were preserved.

No staging, commits, pushes, deployments, or feature implementation are included.
