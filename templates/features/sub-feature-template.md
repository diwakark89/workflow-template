# Sub-Feature: <Parent feature name> - <Human-readable sub-feature name>

<!--
Authoring guidance:
- Explain one concrete workflow or behavior slice within the parent feature. Do not repeat the
  parent README's complete overview, actor catalog, capability map, or shared rule catalog.
- Keep the Overview to one or two short paragraphs. Lead with the actor, problem, current
  experience, and outcome; do not use an implementation inventory as the summary.
- Describe only evidence-backed behavior. Never present planned behavior as implemented.
- Keep Current Implementation, Known Gaps or Limitations, and FUTURE behavior separate.
- Link to canonical API, database, ADR, runbook, and data-flow documents instead of duplicating
  their detailed contracts or procedures.
- Replace every placeholder. For an irrelevant component or concern, write
  "Not applicable — <reason>" rather than leaving an empty or generic row.
-->

## Human Orientation

### Overview

<In one or two short paragraphs, explain what this sub-feature does within its parent capability,
who uses it, the specific problem or step it addresses, what exists today, and the resulting user
or operator outcome. Link back to the parent for capability-wide context rather than repeating it.>

### Sub-Feature Snapshot

| Field | Summary |
| --- | --- |
| Parent feature | [<Parent feature name>](README.md) |
| Primary actors | <Users, administrators, operators, or systems that use this workflow> |
| User value | <The concrete outcome or problem solved by this sub-feature> |
| Current state | <Use the relevant project labels, such as `COMPLETED`, `MVP`, `FUTURE`, `IDEA`, or `FINALIZED`, followed by a short evidence-based explanation> |
| Main trigger or entry point | <The action, route, event, job, or condition that starts this workflow> |
| Result | <The observable or persisted outcome> |
| Key boundaries | <Important exclusions, parent-owned rules, ownership constraints, or protected invariants> |

### Current User Experience

<Describe what the actor can see, do, receive, or recover from today. Keep classes, endpoints, and
tables in the Engineering Reference. Include operator behavior only when it is part of this
sub-feature's observable workflow.>

- <Current observable behavior>
- <Current observable behavior>

### Scope and Boundaries

#### In Scope

- <Behavior owned by this sub-feature>

#### Out of Scope

- <Parent-owned behavior, adjacent workflow, deferred behavior, or explicit exclusion>

### User Journey

<Describe the normal workflow from its trigger to its outcome in business language. Keep this
shorter and narrower than the parent feature's End-to-End Journey.>

1. <The actor or system triggers this sub-feature.>
2. <The workflow validates or resolves the required context.>
3. <The actor or system performs the main action.>
4. <The sub-feature records or returns the result.>
5. <The actor sees the outcome or returns to the parent workflow.>

### Current Status and Direction

#### Current Implementation

- <What is implemented and verifiable now, with links to evidence where useful>

#### Known Gaps or Limitations

- <Known limitation, unresolved decision, incomplete integration, or "None currently documented">

#### FUTURE or Deferred

- `FUTURE`: <Planned or possible behavior that is explicitly not current, or "None currently documented">

## Engineering Reference

### Business Rules

- <Rule specific to this sub-feature>
- <Authorization, validation, lifecycle, calculation, ordering, idempotency, or ownership rule>
- <Link to the parent README for capability-wide rules instead of copying them here>

### Failure and Edge-Case Behavior

| Scenario | Expected behavior | Owner |
| --- | --- | --- |
| <Validation, authorization, dependency, empty-state, retry, concurrency, or partial-failure scenario> | <User-visible and operational outcome> | <Owning component or feature> |

### Code Touch Map

<List only the primary paths needed to understand or change this sub-feature. Use repository-relative
paths, keep purposes specific, and mark unused components `Not applicable — <reason>`.>

#### Frontend

| Area | Path | Purpose |
| --- | --- | --- |
| <Page/component/hook/API client/type> | `front-end/src/...` | <Sub-feature responsibility or Not applicable — reason> |

#### Web Service - Spring Boot

| Area | Path | Purpose |
| --- | --- | --- |
| <Controller/service/repository/DTO/config/validator> | `web-service/<module>/src/...` | <Sub-feature responsibility or Not applicable — reason> |

#### AI Engine - FastAPI/Python

| Area | Path | Purpose |
| --- | --- | --- |
| <Router/service/schema/provider/registry> | `ai-engine/src/...` | <Sub-feature responsibility or Not applicable — reason> |

#### Data Processor - FastAPI/Python

| Area | Path | Purpose |
| --- | --- | --- |
| <Router/service/processor/job/schema/embedding helper> | `data-processor/src/...` | <Sub-feature responsibility or Not applicable — reason> |

#### Cleanup Service - Spring Boot

| Area | Path | Purpose |
| --- | --- | --- |
| <Controller/service/repository/DTO/validator/scheduler/job/Flyway migration> | `cleanup-service/src/...` | <Sub-feature responsibility or Not applicable — reason> |

#### Database

| Table/View/SQL/Index | Purpose |
| --- | --- |
| `common/db/ddl/...` or `<table/view/index>` | <Persistence or integrity responsibility, or Not applicable — reason> |

#### API Endpoints

| Method | Endpoint | Owner | Purpose |
| --- | --- | --- | --- |
| `GET`/`POST`/... | `/api/v1/...` | Web Service / AI Engine / Data Processor / Cleanup Service | <Business purpose or Not applicable — reason> |

#### Tests

| Layer | Path | Purpose |
| --- | --- | --- |
| Frontend / Web Service / AI Engine / Data Processor / Cleanup Service | `<component>/.../test/...` | <Behavioral evidence or known coverage gap> |

### Technical Data Flow

<Show only the current technical path for this sub-feature. Remove unused steps and link to a
dedicated data-flow document when sequencing, retries, callbacks, or asynchronous ownership needs
more detail.>

```text
User or system trigger
  ↓
Frontend route / operational entry point
  ↓
Owning API, controller, job, or scheduler
  ↓
Business service and validation
  ↓
PostgreSQL / AI Engine / Data Processor / Cleanup Service
  ↓
Response, persisted result, or downstream action
```

### Tests and Acceptance Evidence

| Scenario or acceptance signal | Expected result | Evidence |
| --- | --- | --- |
| <Happy path, authorization boundary, failure behavior, or sub-feature rule> | <Observable result> | `<test-path>`, manual validation, or documented coverage gap |

### Related Docs

- [Parent feature](README.md)
- [Master Feature Index](../README.md)
- [API documentation](../../api/README.md)
- [Database documentation](../../database/README.md)
- <Link adjacent sub-features, data flows, ADRs, runbooks, requirements, drift items, or implementation plans only when they add context>

### AI Agent Notes

- Read the parent README and this document's human-orientation sections before opening code.
- Start repository exploration from this Code Touch Map; do not scan broadly until mapped paths are checked.
- Keep this file focused on one workflow or behavior slice and leave capability-wide rules in the parent README.
- Preserve the separation between current behavior, known gaps, and `FUTURE` behavior.
- Update only sections affected by an ordinary incremental change; do not mechanically rewrite the entire document.
- Update the parent README and Master Feature Index when this sub-feature's scope, status, component ownership, or document links change.
- Update controller consolidation and canonical API, database, data-flow, requirement, drift, or ADR documents when their documented triggers apply.

