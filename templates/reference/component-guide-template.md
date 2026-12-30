# <Component> guide

<!--
Delete this comment in the finished document. Rules: templates/README.md (or the repo's copy of it)
- One guide per deployable component. It routes people to code; feature behavior stays in features/.
-->

## Responsibility

<What this component owns, in two or three sentences.>

**Does not own:** <neighbouring duties, with the component that has them>

## Important paths

| Path | Holds |
| --- | --- |
| `<component-dir>/...` | <what lives there> |

## APIs

| Direction | Contract | Notes |
| --- | --- | --- |
| Serves / Calls | [<document title>](<api-document>.md) | <rule> |

## Data it owns

- <tables, caches, queues or files, with links>

## Rules for changing it

- <pattern to follow, boundary not to cross, protected path>

## Commands

| Task | Command | Run from |
| --- | --- | --- |
| <build, lint, test, start> | `<command>` | `<directory>` |

## Documents to update

- <which documents change when this component changes>
