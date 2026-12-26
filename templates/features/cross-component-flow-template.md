# Cross-Component Flow Template

Use this template for a stable, implemented business flow that crosses component, process, or durable-state boundaries. It complements feature, API, database, and runbook documentation; it does not replace those sources of truth.

## Authoring Contract

- Describe implementation-backed behavior only. Label deferred, manual, or unverified behavior explicitly; do not present a stub or planned integration as complete.
- Name the owner of every state transition, authorization decision, side effect, retry, and manual recovery action. Link to the authoritative Code Touch Map rather than duplicating all paths.
- Complete every section. For unused components or concerns, record `Not applicable — <reason>`; do not omit the section or leave a generic placeholder.
- Use repository-relative paths and relative Markdown links. Do not include secrets, tokens, personal data, request bodies, prompts, or other sensitive content in examples or observability guidance.

## Flow Name

<short, business-recognizable flow name>

## Status and Purpose

| Field | Value |
| --- | --- |
| Status | `<COMPLETED/MVP/FUTURE/IDEA/FINALIZED>` with implementation evidence |
| Purpose | `<end-to-end business behavior this flow guarantees>` |
| Scope | `<included business outcome and start/end boundary>` |
| Explicit exclusions | `<adjacent capability, component, or behavior not on this flow>` |
| Source-of-truth links | `<feature, API, database, ADR, and/or runbook links>` |

## Trigger, Actor, and Request Context

| Concern | Record |
| --- | --- |
| Trigger | `<UI action, API call, scheduler, callback, or event>` |
| Actor / initiator | `<learner, admin, system, worker, or internal service>` |
| Authorization and ownership context | `<permission, authenticated actor, tenant/creator scope, or internal identity>` |
| Correlation and idempotency context | `<request/job/event ID, idempotency key, dedupe key, or Not applicable — reason>` |
| User-visible result | `<success, pending, recovery, or rejection outcome>` |

## Components and Ownership

| Component | Role and owned state | Entry point / authoritative map | Boundary or exclusion |
| --- | --- | --- | --- |
| Frontend | `<initiates/renders/polls; or Not applicable — reason>` | `<route/client or Code Touch Map link>` | `<what it must not own>` |
| Web Service | `<API/orchestration/transaction ownership; or Not applicable — reason>` | `<handler/service or map link>` | `<authority and downstream boundary>` |
| AI Engine | `<fixed internal capability; or Not applicable — reason>` | `<route/service or map link>` | `<stateless/provider boundary>` |
| Data Processor | `<processing/job/callback; or Not applicable — reason>` | `<route/job or map link>` | `<official-processing or other boundary>` |
| Cleanup Service | `<retention/scheduled work; or Not applicable — reason>` | `<job/service or map link>` | `<retention boundary>` |
| Database | `<durable records, constraints, and transaction source; or Not applicable — reason>` | `<objects or map link>` | `<integrity/ownership boundary>` |
| External dependency | `<provider, email, cache, or Not applicable — reason>` | `<client/config or map link>` | `<timeout, credential, and fallback boundary>` |

## Normal End-to-End Sequence

Use one row per material handoff. Include internal calls, durable writes, events, callbacks, and the final user-visible outcome; omit only trivial in-memory helpers.

| Step | Caller | Owner / entry point | Handoff | Contract or validation | Durable state effect and transaction boundary | Response / event | Failure handoff |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `<actor/component>` | `<component + symbol>` | Sync / async `<action>` | `<authorization, DTO, or business validation>` | `<read/write and transaction, or no durable state>` | `<response/event>` | `<typed rejection, retry owner, or recovery path>` |

## Validation and Authorization Decisions

| Decision point | Owner / entry point | Rule | Reject or fallback behavior | Evidence to preserve |
| --- | --- | --- | --- | --- |
| `<route, service, worker, or database policy>` | `<component + symbol>` | `<permission, ownership, quota, input, lifecycle, or integrity rule>` | `<status/error/fallback>` | `<test, API contract, ADR, or feature rule>` |

## State, Concurrency, and Side Effects

### State Transitions

| From state | To state | Owner | Durable record | Guard, transaction, and concurrency rule | Resulting event or user-visible state |
| --- | --- | --- | --- | --- | --- |
| `<state>` | `<state>` | `<component + symbol>` | `<table/event or Not applicable — reason>` | `<lock/version/unique key/transaction>` | `<response, notification, or next work>` |

### Side Effects and Asynchronous Work

| Trigger | Owner | Durable handoff / outbox | Idempotency and retry rule | Downstream effect | Reconciliation or manual recovery |
| --- | --- | --- | --- | --- | --- |
| `<event, schedule, callback, or Not applicable — reason>` | `<component + symbol>` | `<record/event or Not applicable — reason>` | `<dedupe key and retry owner>` | `<external call, callback, cache invalidation, email, or Not applicable — reason>` | `<operator action or Not applicable — reason>` |

## Contracts

| Caller | Method / event | Endpoint or typed contract | Owner | Authentication / authorization | Idempotency / concurrency | Success semantics | Failure semantics | Canonical reference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `<component>` | `GET` / `POST` / `<event>` | `/api/v1/...` or `<contract>` | `<component + handler>` | `<actor/permission/internal identity>` | `<key, version, lock, or Not applicable — reason>` | `<status/payload/event>` | `<typed error, retryability, and consumer behavior>` | `<relative API/feature link>` |

## Failure, Retry, and Recovery

| Scenario | User-visible or downstream outcome | Owner | Retry conditions and owner | Idempotency / deduplication | Compensation / reconciliation / manual recovery |
| --- | --- | --- | --- | --- | --- |
| `<validation, auth, conflict, timeout, partial failure, stale work, or dependency outage>` | `<response/status/recovery UI/event>` | `<component + symbol>` | `<none, bounded automatic retry, worker retry, or operator>` | `<key/record/guard>` | `<rollback, release, replay, reconciliation, or runbook>` |

## Configuration, Rollout, and Operations

| Concern | Source path / key | Owner | Default / rollout boundary | Operational risk and safe fallback | Canonical reference |
| --- | --- | --- | --- | --- | --- |
| `<feature flag, property, schedule, timeout, provider, or Not applicable — reason>` | `<repository-relative path + key>` | `<component>` | `<default and activation/rollback condition>` | `<dependency failure, capacity, secret handling, or fallback>` | `<runbook/component doc>` |

## Observability and Audit Evidence

| Signal | Owner / source | What it proves | Correlation fields | Safe fields and exclusions | Alert or operator response |
| --- | --- | --- | --- | --- | --- |
| `<structured log, metric, trace, audit record, dashboard, or Not applicable — reason>` | `<component + path/symbol>` | `<transition, latency, failure, access, or reconciliation evidence>` | `<request/job/event/aggregate ID>` | `<safe IDs/counts/statuses only; exclude secrets, PII, bodies, prompts, and answers>` | `<runbook, alert, or Not applicable — reason>` |

## Authoritative Code Touch Map and Evidence

- Code Touch Map: [<feature or sub-feature map>](../../features/<feature>/<sub-feature>.md#code-touch-map)
- Primary implementation evidence: `<repository-relative path or Not applicable — reason>`
- Primary test or operational evidence: `<repository-relative path, runbook, or Not applicable — reason>`

## Change Maintenance

Complete every row when this flow changes.

| Change trigger | Update required? | Canonical destination | What to refresh |
| --- | --- | --- | --- |
| Feature behavior or component ownership | Yes / Not applicable — reason | `common/docs/features/<feature>/...` and `common/docs/features/README.md` | `<journey, rules, map, status, and evidence>` |
| Endpoint, controller, proxy, or inter-service contract | Yes / Not applicable — reason | `common/docs/features/controller-consolidation.md` and `common/docs/api/...` | `<caller, owner, contract, and failure behavior>` |
| State, retry, callback, async work, or operational recovery | Yes / Not applicable — reason | `common/docs/data-flow/...` and `common/docs/runbooks/...` | `<sequence, ownership, recovery, and observability>` |
| Schema, index, retention, or versioning | Yes / Not applicable — reason | `common/docs/database/...` and `common/db/ddl/...` | `<canonical persistence and test evidence>` |
| Requirement, rollout state, known drift, or architecture decision | Yes / Not applicable — reason | `common/docs/software-requirements-specification.md`, `common/docs/implementation-gap-and-drift-tracker.md`, or `common/docs/adr/...` | `<scope, status, unresolved gap, or supersession>` |

## Related Docs

- [Feature documentation](../../features/<feature>/README.md)
- [API documentation](../../api/README.md)
- [Database documentation](../../database/README.md)
- [Data-flow index](../README.md)
- `<additional ADR, component guide, runbook, or implementation-plan link when relevant>`

## AI Agent Notes

- Start with the status, scope, authorization decisions, normal sequence, and linked Code Touch Map before opening implementation files.
- Preserve the owner of each durable transition and retry; do not move responsibility across components without documenting the decision and required companion updates.
- If the flow becomes historical, archive it under `common/docs/archive/legacy-component-feature-docs/cross-component-feature-flow/` and retain an active pointer.
