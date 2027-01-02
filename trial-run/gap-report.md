# Trial run: template adaptation against Skillify

This records the trial before the fixes. The prompt and template gaps below are since addressed in the working tree.

## Verdict

`prompts/template-adaptation-prompt.md` cannot produce documentation or project templates. It only adapts the implementation workflow (prompts, configs and scripts).

- Its objective is "project-specific prompts and scripts".
- `TEMPLATE_ROOT` is the `prompts` directory, so `templates/` is outside its input.
- Its destination layout has no templates and no documentation.
- It mentions feature templates only as something the target project may already have. In Skillify that means the old ones in `common/docs/templates/`.

## What was run

| Step | Result |
| --- | --- |
| Layout and script copy, on a scratch copy of `skillify/prompts` | Done |
| Four config validations | All `VALID` |
| Unit tests | 149 run, 1 error, 1 skipped |
| Tailoring the workflow prompts to Skillify | Not done. It does not affect documentation. |
| Documentation from the templates | One feature (favorite exams), written from code before reading the reference doc |

The sample was written by following the templates and `templates/README.md` by hand. No prompt exists that does this.

## Gaps in the adaptation prompt

1. **No documentation step.** See the verdict.
2. **Old tests break verification.** Skillify's `script/test_phase_invocation.py` imports a helper from the replaced `test_workflow_config.py`. The prompt does not say what to do with project tests outside its nine files.
3. **Parallel versions are not covered.** Skillify has `coding-agent/` and `coding-agent-v2/`. The prompt does not say which one is current.
4. **Differently named files are not covered.** `ai-chat/1. brainstorming-feature.md` and `ai-chat/2. tddl-hand-off.md` would sit beside the new copies.
5. **Credential files are not covered.** A tracked file named `prompts/credential` sits inside `PROMPTS_ROOT`. It was not opened.

## Gaps in the templates

Skillify's own `common/docs/templates/` differ from this repository's in all seven files. They appear to be the earlier, longer versions, and most reference docs follow them.

### Sections the reference docs use and the new templates drop

| Template | Dropped | Effect |
| --- | --- | --- |
| Feature README | APIs, database objects, tests with scenarios | A feature with no sub-features has nowhere to list endpoints or tables. |
| Feature README | Actors and user value | Folded into one short list. |
| Sub-feature | Scope and boundaries, technical data flow, later work, agent notes | Ownership between neighbouring workflows is harder to see. |
| Cross-component flow | Authorization decisions, observability, change maintenance | Used in 6 of 21 data-flow docs. |
| Operational reference | Authorization and dependencies, blast radius, audit evidence | Skillify's rules require these. |
| ADR | Related docs and code | Used in 29 of 37 records. |

### Document types with no template

| Type | In Skillify |
| --- | --- |
| Feature index and docs index | `features/README.md`, `index.md` |
| Rules for which document to update on which change | `ai-agents/` |
| API contract | 11 docs |
| Database | 5 docs |
| Component guide | 6 docs |
| Architecture, local development, testing strategy | One each |
| Gap and drift tracker | Named in `templates/README.md`, but no template |

### Conflicts with Skillify's conventions

The prompt gives no rule for which side wins.

| Topic | New templates | Skillify |
| --- | --- | --- |
| Status labels | `LIVE`, `LOCAL_ONLY`, `FUTURE`, `IDEA` | `FINALIZED`, `MVP`, `FUTURE`, `IDEA`, `COMPLETED` |
| Unused component | Delete the row | `Not applicable — <reason>` |
| Operational reference location | `runbooks/operations/` | `operations/` |
| ADR file name | `ADR-NNN-<title>.md` | `NNNN-<title>.md` |

## The reference docs are not a safe accuracy bar

`features/favorite-exams/README.md` against the code:

| It says | The code does |
| --- | --- |
| A `FavoriteButton` toggles favorites | No such component; no screen adds a favorite |
| `DELETE /api/v1/favorites/{examId}` | Takes the favorite row id |
| Adding twice succeeds | Returns a conflict |
| Composite primary key on user and exam | Numeric id plus a partial unique index |
| No known gaps | Several |
| Nothing about a limit | At most three |

It cites 11 paths, and 5 do not exist. A later "Hidden from the UI" note was added without correcting the rest.

Across all 170 feature docs (build output and local-only SQL excluded):

| Check | Result |
| --- | --- |
| Cited code paths that do not exist | 114, in 58 docs |
| Over the new line budget | 63 docs |
| Containing phase numbers or plan codes | 79 docs |
| Table cells over 25 words | 462 |

## Sample compared with the reference

| Point | Sample | Reference |
| --- | --- | --- |
| Cited paths that exist | 13 of 13 | 6 of 11 |
| Limit, conflict and remove behavior | Correct | Missing or wrong |
| Endpoint and table lists | Missing (no template slot) | Present, partly wrong |
| Actors, scenario tests, links to neighbours | Thin | Fuller |

The first draft of the sample had two errors: it missed that `SHOW_FAVORITES` is off, and it claimed the home page shows a favorites count. Both are corrected. The template has a "Turned on by" row, but nothing tells the writer to search for flags or to check that a value is actually rendered.

## Recommended changes

1. Add a separate `prompts/documentation-adaptation-prompt.md`. It takes `templates/` as input, fits labels, components and paths to the project, writes the indexes and update rules, then writes each feature doc from code.
2. Give that prompt explicit evidence steps: search for feature flags, trace each screen claim to rendered code, take status codes from handlers and keys from the schema.
3. Add optional APIs, Data and Tests sections to the feature README for features with no sub-features.
4. Restore Scope to the sub-feature template, and blast radius and audit evidence to the operational reference.
5. Add templates for the feature index, update rules, API, database and component docs.
6. Add a stdlib docs checker for paths, links, line budgets and placeholders, so the checklist is enforced.
7. In the adaptation prompt, say how to treat extra project tests, parallel versions and credential files.

## Side finding in Skillify

`FavoriteExamService.addFavorite` checks only that the exam id exists. It does not check visibility, ownership or deletion, and returns the exam name, category and creator. This is from reading the code, not from running it.
