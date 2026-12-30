# Templates and documentation writing rules

See the repository root [README.md](../README.md) for how these templates fit alongside the coding-agent
workflow. This file is the single source of the writing rules for documentation.

## Which template to use

| You are writing | Template | Suggested destination |
| --- | --- | --- |
| A new feature | [feature-readme-template.md](features/feature-readme-template.md) | `<docs-root>/features/<feature>/README.md` |
| The list of all features | [feature-index-template.md](features/feature-index-template.md) | `<docs-root>/features/README.md` |
| One workflow inside a feature | [sub-feature-template.md](features/sub-feature-template.md) | `<docs-root>/features/<feature>/<sub-feature>.md` |
| A Code Touch Map | [code-touch-map-template.md](features/code-touch-map-template.md) | A section inside the two documents above |
| A flow with retries, jobs or state across components | [cross-component-flow-template.md](features/cross-component-flow-template.md) | `<docs-root>/features/<feature>/<name>-flow.md` |
| A verified, repeatable procedure | [operational-runbook-template.md](operations/operational-runbook-template.md) | `<docs-root>/runbooks/engineering/` or `<docs-root>/runbooks/operations/` |
| A governed configuration baseline | [operational-reference-template.md](operations/operational-reference-template.md) | `<docs-root>/operations/` |
| An architecture decision | [adr-template.md](adr-template.md) | `<docs-root>/adr/ADR-NNN-<title>.md`, listed in its README |
| An API contract | [api-contract-template.md](reference/api-contract-template.md) | `<docs-root>/api/` |
| Tables, constraints and retention | [database-template.md](reference/database-template.md) | `<docs-root>/database/` |
| A component's duties and code paths | [component-guide-template.md](reference/component-guide-template.md) | `<docs-root>/components/` |
| The system as a whole | [architecture-template.md](reference/architecture-template.md) | `<docs-root>/architecture.md` |
| The documentation entry page | [docs-index-template.md](project/docs-index-template.md) | `<docs-root>/index.md` |
| Which document each change updates | [documentation-update-rules-template.md](project/documentation-update-rules-template.md) | `<docs-root>/documentation-update-rules.md` |
| Setup and run commands | [local-development-template.md](project/local-development-template.md) | `<docs-root>/local-development.md` |
| Test levels and commands | [testing-strategy-template.md](project/testing-strategy-template.md) | `<docs-root>/testing-strategy.md` |
| Open gaps and drift | [gap-tracker-template.md](project/gap-tracker-template.md) | `<docs-root>/implementation-gap-and-drift-tracker.md` |

A project that already has its own locations, numbering or labels keeps them. To fit these templates to a
project and write its documentation, run `documentation-adaptation-prompt.md` from the template
repository's `prompts` folder.

## Writing rules

Feature documents, runbooks, architecture and setup guides, requirements state tables and gap trackers answer
one question: **how is this today?** None of them is a diary of how it was built. Design documents, plans and
decision records are history and are not rewritten.

1. **Present tense, current behavior only.** No "since Phase 4", dated banners, notes about removed files, commit hashes or SHA digests.
2. **No plan codes.** Leave out requirement, test and decision identifiers such as `T-001`, `AC-12`, `D-22` or `A-03`, and roadmap phase numbers. Name the behavior instead. Gap trackers and links to decision records keep their own numbers.
3. **Update in place.** Rewrite the sentence or row that changed. Never append a "Phase N" or "handoff" section. When code is removed, delete what describes it. A banner calling old text historical is not an update.
4. **Plain words first.** Short sentences. Explain a term the first time you use it.
5. **Short table cells.** At most two sentences, about 25 words. Longer content becomes a bullet list under the table.
6. **A real overview.** Parent: two or three short paragraphs. Sub-feature: one or two. Say who it is for, what problem it solves and what they can do today. Never list components or files there.
7. **Say it once.** Link to ADRs, runbooks, query catalogs and other documents instead of copying them.
8. **Stay within budget.** About 250 lines for a parent README and 300 for a sub-feature. Over budget means split, not squeeze. If nothing can be split out, run over rather than drop facts.
9. **Never present planned work as done.** Unverified behavior is a known gap.
10. **Portable paths.** Repository-relative paths for code (`<component>/src/...`), written in full, relative Markdown links between documents, no `C:\...` or `file://`.
11. **Write from the code.** Read the code before stating a behavior. A function nothing calls, or a value nothing renders, is not something people can do or see.

## Status labels

Use exactly one per feature or capability, with a short reason.

| Label | Meaning |
| --- | --- |
| `LIVE` | Real users can use it on a deployed environment |
| `LOCAL_ONLY` | Built, but default off or proven only on a local setup |
| `FUTURE` | Planned, not built |
| `IDEA` | Not decided |

## Where history and evidence go

| Content | Place |
| --- | --- |
| Implementation plans, phase checkpoints, command receipts | `<docs-root>/implementation-plan/` |
| Design documents | `<docs-root>/technical-design-document/` |
| Why a decision was made | `<docs-root>/adr/` |
| How to operate, recover or roll back | `<docs-root>/runbooks/` |
| Unfinished or drifting work | `<docs-root>/implementation-gap-and-drift-tracker.md`, open items only |

Feature folders hold only feature documents; never place phase receipts or logs inside them.

## Bad and good

**Overview**

Bad: "Roadmap Phase 10 adds user appeals to the local `TEST_ONLY` runner after a valid submission. The backend keeps reviewer decisions private."

Good: "Users can complete a timed workflow and ask for a second look at their result. Today this runs only on a developer machine with a sample fixture."

**Table cell**

Bad: one "Current state" cell that retells every phase, its verdicts and its blockers in 300 words.

Good: "`LOCAL_ONLY`: all sections run on a local sample fixture. No production fixture exists yet."

**Updating after a change**

Bad: adding `### Phase 11: protected uploads` at the end of the README.

Good: changing the Upload row in the Capability Map and the access rule in `<sub-feature>.md`.

## Before you finish

Run the checker on what you wrote. It needs Python 3.11+ and nothing else.

```powershell
python -B <docs-root>/templates/tools/check_docs.py <docs-root> --repo .
```

It reports missing paths, links, anchors and Code Touch Map symbols, unfilled placeholders and machine
paths as errors. Line budgets, plan codes, long cells and unlisted documents are warnings. If the project keeps
its own identifiers, such as `G-12`, pass `--allow-code G` so they are not reported. The checker cannot tell
whether a sentence is true, so check these yourself:

- The overview makes sense to someone who has never seen the feature.
- No phase numbers, plan codes, dates or placeholders are left.
- Every command, script and file named still exists.
- Every path in the Code Touch Map exists.
- Every endpoint, route and flag named is in the code.
- Links and anchors resolve.
- The feature index matches the document.
