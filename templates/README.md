# Templates and documentation writing rules

See the repository root [README.md](../README.md) for how these templates fit alongside the coding-agent
workflow. This file is the single source of the writing rules for documentation.

## Which template to use

| You are writing | Template | Suggested destination |
| --- | --- | --- |
| A new feature | [feature-readme-template.md](features/feature-readme-template.md) | `<docs-root>/features/<feature>/README.md` |
| One workflow inside a feature | [sub-feature-template.md](features/sub-feature-template.md) | `<docs-root>/features/<feature>/<sub-feature>.md` |
| A Code Touch Map | [code-touch-map-template.md](features/code-touch-map-template.md) | A section inside the two documents above |
| A flow with retries, jobs or state across components | [cross-component-flow-template.md](features/cross-component-flow-template.md) | `<docs-root>/features/<feature>/<name>-flow.md` |
| A verified, repeatable procedure | [operational-runbook-template.md](operations/operational-runbook-template.md) | `<docs-root>/runbooks/engineering/` or `operations/` |
| A governed configuration baseline | [operational-reference-template.md](operations/operational-reference-template.md) | `<docs-root>/runbooks/operations/` |
| An architecture decision | [adr-template.md](adr-template.md) | `<docs-root>/adr/ADR-NNN-<title>.md`, listed in its README |

## Writing rules

Feature documents, runbooks, architecture and setup guides, requirements state tables and gap trackers answer
one question: **how is this today?** None of them is a diary of how it was built. Design documents, plans and
decision records are history and are not rewritten.

1. **Present tense, current behavior only.** No "since Phase 4", dated banners, notes about removed files, commit hashes or SHA digests.
2. **No plan codes.** Leave out requirement, test and decision identifiers such as `T-001`, `AC-12`, `D-22` or `A-03`, and roadmap phase numbers. Name the behavior instead.
3. **Update in place.** Rewrite the sentence or row that changed. Never append a "Phase N" or "handoff" section. When code is removed, delete what describes it. A banner calling old text historical is not an update.
4. **Plain words first.** Short sentences. Explain a term the first time you use it.
5. **Short table cells.** At most two sentences, about 25 words. Longer content becomes a bullet list under the table.
6. **A real overview.** Parent: two or three short paragraphs. Sub-feature: one or two. Say who it is for, what problem it solves and what they can do today. Never list components or files there.
7. **Say it once.** Link to ADRs, runbooks, query catalogs and other documents instead of copying them.
8. **Stay within budget.** About 250 lines for a parent README and 300 for a sub-feature. Over budget means split, not squeeze.
9. **Never present planned work as done.** Unverified behavior is a known gap.
10. **Portable paths.** Repository-relative paths for code (`<component>/src/...`), written in full, relative Markdown links between documents, no `C:\...` or `file://`.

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

- The overview makes sense to someone who has never seen the feature.
- No phase numbers, plan codes, dates or placeholders are left.
- Every command, script and file named still exists.
- Every path in the Code Touch Map exists.
- Every endpoint, route and flag named is in the code.
- Links and anchors resolve.
- The feature index matches the document.
