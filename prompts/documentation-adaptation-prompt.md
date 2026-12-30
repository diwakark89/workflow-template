# Adapt the documentation templates and write the documentation

## Inputs

TEMPLATE_ROOT: <absolute path to this repository's templates directory>
PROJECT_ROOT: <absolute path to target project root>
DOCS_ROOT: docs
SCOPE: structure
REFERENCE_DOCS: []
ADDITIONAL_AUTHORIZED_REFERENCE_FILES: []

- `DOCS_ROOT` is relative to `PROJECT_ROOT`.
- `SCOPE` is `structure` (templates, indexes and rules only), `features: <name>, <name>` or `all`.
- `REFERENCE_DOCS` are optional example documents. Use them to judge depth and coverage, never as evidence.
  Where they disagree with this prompt or the project's templates, the prompt and templates win.
- Below, `TEMPLATES_DIR` is `DOCS_ROOT/templates` and `CHECKER` is `TEMPLATES_DIR/tools/check_docs.py`.

## Objective

Fit the reusable templates to this project, then write documentation that states what the code does today.

This is documentation work only. Do not change application code, tests, schema, configuration or runtime
behavior. Do not stage, commit or push. In Plan Mode or a read-only session, present the proposed changes
without writing files.

When this prompt says to ask or to show something first and nobody can answer, take the choice that changes
the least and list it under decisions in the final report.

## 1. Inspect before writing

Read:

- Root and nested agent instruction files.
- The existing documentation index, templates and writing rules, wherever they live.
- Manifests, routes, screens, controllers, jobs, schema or migrations, and tests.
- How behavior is switched: feature flags, visibility constants, plan entitlements and environment settings.

Capture Git status. Keep unrelated uncommitted changes as they are. Never open, copy or move credential or
private environment files; report them by path.

## 2. Settle conventions

The project's established conventions win over template defaults. Before writing, record a table:

| Topic | Template default | Project uses | Decision |
| --- | --- | --- | --- |

Cover at least: status labels, unused components, locations of operations references and runbooks,
decision record numbering, product naming, which folders hold history, and identifier prefixes the project
keeps in living documents.

Where the project already has a template for the same kind of document, inside `TEMPLATES_DIR` or elsewhere,
that file stays the template:

- Keep its headings, table columns and labels. Add only the sections ours has that it lacks.
- Keep every project section ours lacks unless the user approves removing it.
- Do not add a second template for the same job.

Ask when two sources conflict and neither is clearly current.

## 3. Install the templates

1. For each file in `TEMPLATE_ROOT`, find the project's counterpart: its template for the same kind of
   document. For a document a project has only once (documentation index, feature index, update rules,
   architecture, local development, testing strategy, gap tracker), the existing document counts too: leave our
   template for it out.
2. Copy into `TEMPLATES_DIR` only the files with no counterpart, keeping the layout, including `README.md` and
   `tools/`, without `__pycache__`. Never copy over an existing template.
3. Before merging into an existing template, preserve it. A tracked, unmodified file is preserved by Git; record
   the commit. Copy anything else to `TEMPLATES_DIR/legacy/<UTC timestamp>/`. The checker and its tests are
   tools, not templates: replace older copies after preserving them.
4. Fill in real component names and directories. Remove rows for components that do not exist.
5. Apply the convention decisions to the templates and to `TEMPLATES_DIR/README.md`. Point its rows at the
   project's own template or document where one was kept, and rewrite or remove links that leave `TEMPLATES_DIR`.
6. Keep each edited file's line endings.
7. Run `python -B -m unittest discover -s <TEMPLATES_DIR>/tools -p "test_*.py"`.
8. Before writing any document, run the docs-wide check in section 6, step 1, and keep its output. It separates
   what was already wrong from what you add.

## 4. Build the structure

- With `features:` scope, write only those features' documents, their feature index entries and the updates the
  project's rules require for them, such as gap tracker rows. Do not create other documents; list missing ones
  in the report.
- Otherwise, create or update the documentation index, the feature index and the update rules. Add
  architecture, component guides, local development, testing strategy and the gap tracker only where the
  project has no document that already does that job.
- Edit agent instruction files, including rule folders written for agents, only when they are listed in
  `ADDITIONAL_AUTHORIZED_REFERENCE_FILES`. Report rules there that need the same change.
- List features by what people can do, not by component folder. Draw the list from screens, routes, jobs and
  existing documents.
- When more than five features are in scope, show the list and the proposed documents before writing them.

## 5. Write each document from the code

Collect the evidence first and write from it. Read the existing document afterwards.

| Before stating | Check |
| --- | --- |
| Where it starts | What links to each route or screen |
| Turned on by, and any screen you name | A search for flags, visibility constants, limits and entitlements that hide or restrict it |
| What people can do | The path from a control the person can reach, through the handler, to storage |
| What people see | That the value is rendered, not only fetched or passed along |
| An endpoint | Method and path from the route definitions |
| What a read returns | Which records and fields, and how ownership, visibility and deletion filter them |
| Who else uses the data | Searches for its entity, table and field names outside the feature's folders |
| A failure | Status and error code from the handler and error mapping |
| A limit or rule | The client, the server, and seed or configuration data agree |
| A key or constraint | The schema or migration files, not the code model |
| Who may do it | The ownership and visibility checks the code performs, and who holds the permission |
| A test proves it | What the test asserts |
| A status label | The project's definition. If it is about deployment, evidence from the repository or the user; otherwise say deployment was not checked |

A component, hook, client function or endpoint that nothing imports or calls is not something people can do.
Cite only paths you have listed and symbols you have seen in the file.

Every screen and route under the feature's own folders gets a Code Touch Map row, even when another document
owns its behavior. Link that document only after opening it and confirming that it covers the screen.

Then read the existing document for the same feature. Treat each statement it adds as a claim to verify:

- Keep it if the code confirms it.
- Remove it if the code contradicts it, and record the claim and the evidence for your report.
- Keep requirements, decisions and intended scope that code cannot show, labelled as not implemented or not
  verified where that applies.

Record as known gaps in the document: screen text promising something that does not work, client and server
values that differ, limits that are configured but not applied, code nothing calls, and behavior without
tests. Add a gap tracker row only where the project's rules require one.

Report security or data exposure problems first in your report. Do not write them into repository documents
or trackers, even a tracker that records others; the user decides where they go.

When a document is over its line budget and nothing can be split out, run over rather than drop facts.

A finished document lets a newcomer answer: what it is, who it is for, what they can do today, how it works,
what rules protect it, what happens when it fails, what is missing and which file to open next.

## 6. Verify

1. From `PROJECT_ROOT`, run `python -B <CHECKER> <DOCS_ROOT> --repo <PROJECT_ROOT>`, adding
   `--allow-code <prefix>` for each prefix the project keeps. Fix every error in new documents and on lines you
   added or changed, and review their warnings. Compare with the run from section 3, made with the same command,
   and report the other errors without fixing them. That run skips the templates, so run the checker on
   `TEMPLATES_DIR` as well.
2. Reread each new or changed document against the code, one statement at a time, looking for a reason it is
   wrong. Start with "Turned on by", "What people can do", screens another feature owns, limits, endpoints and
   status codes. The checker finds broken references; it cannot tell whether a sentence is true.
3. Run `git -c core.whitespace=cr-at-eol diff --check`. It skips untracked files, so for each new file also run
   `git -c core.whitespace=cr-at-eol diff --check --no-index -- /dev/null <file>`. Any output is a problem; the
   exit code is not zero even for a clean file. Then run `git status --short --untracked-files=all` and confirm
   that only documentation and `TEMPLATES_DIR` changed.

## Final report

- Security or data exposure problems, if any.
- The convention table and the decisions made without an answer.
- Files written, updated and preserved.
- Claims removed from existing documents, each with its evidence.
- Checker results for the documents in scope, and counts before and after for the rest.
- What was not verified, including behavior that was read but not run.
- Product problems found in the code.
- Documents outside the scope that look out of date.
