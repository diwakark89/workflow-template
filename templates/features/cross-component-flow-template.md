# <Flow name>

<!--
Delete this comment in the finished document. Rules: templates/README.md (or the repo's copy of it)
Describe the flow as it runs today.
Use this only when a flow has retries, background jobs, callbacks or state that moves between
components. Otherwise the sub-feature template is enough.
-->

## Purpose

<Two or three sentences: what this flow guarantees, where it starts and where it ends.>

| Field | Value |
| --- | --- |
| Status | `LIVE` / `LOCAL_ONLY` / `FUTURE` / `IDEA`: <short reason> |
| Started by | <person, request, schedule or event> |
| Result | <success, pending or rejection outcome> |
| Not covered | <adjacent behavior> |

## Who owns what

| Component | Owns | Must not do |
| --- | --- | --- |
| <Client, API service, worker, database, external service> | <state or decision> | <boundary> |

## Sequence

| Step | Who | Does | Saves |
| --- | --- | --- | --- |
| 1 | <component> | <action> | <record, or nothing> |

## States

| From | To | Guard |
| --- | --- | --- |
| `<STATE>` | `<STATE>` | <lock, version, unique key or condition> |

## Failure and recovery

| Failure | Retry | Outcome |
| --- | --- | --- |
| <timeout, conflict, partial failure, stale work, outage> | <who retries, how often> | <what the person sees, or the operator action> |

## Code and evidence

- Code Touch Map: [<sub-feature>](<sub-feature>.md#code-touch-map)
- Tests: `<test path>`
- Runbook or ADR: <link>
