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

## Checks

| Check | Made by | When it fails |
| --- | --- | --- |
| <authorization, validation or eligibility decision> | <component> | <what is refused and what stays unchanged> |

## States

| From | To | Guard |
| --- | --- | --- |
| `<STATE>` | `<STATE>` | <lock, version, unique key or condition> |

## Side effects and concurrency

- <what else changes: events, messages, counters or caches>
- <what two callers get when they act at the same time>

## Failure and recovery

| Failure | Retry | Outcome |
| --- | --- | --- |
| <timeout, conflict, partial failure, stale work, outage> | <who retries, how often> | <what the person sees, or the operator action> |

## Observability

| Signal | Read it from | Answers |
| --- | --- | --- |
| <log, metric, audit record or trace, without sensitive values> | <tool or table> | <question it answers> |

## When you change this flow

- <contracts, documents and tests that must change with it>

## Code and evidence

- Code Touch Map: [<sub-feature>](<sub-feature>.md#code-touch-map)
- Tests: `<test path>`
- Runbook or ADR: <runbook or ADR link>
