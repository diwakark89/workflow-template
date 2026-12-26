# Feature: <Human-readable feature name>

<!--
Authoring guidance:
- Write for a human who does not already know this feature, then provide engineering routing details.
- Keep the Overview to two or three short paragraphs. Explain the capability, problem, current
  experience, and outcome; do not merely restate the feature name or list components.
- Describe only evidence-backed behavior. Never present planned behavior as implemented.
- Label current, limited, unresolved, and FUTURE behavior separately.
- Link to detailed sub-feature, API, database, and data-flow documents instead of duplicating them.
- Replace every placeholder. For an irrelevant component or concern, write
  "Not applicable — <reason>" rather than leaving an empty or generic row.
-->

## Human Orientation

### Overview

<In two or three short paragraphs, explain what this business capability is, who it serves, the
problem it solves, what users can do today, and the outcome it creates. Mention an important
boundary or relationship to another feature only when it is necessary to understand the big
picture. Do not use this section as a component inventory or implementation history.>

### Feature Snapshot

| Field | Summary |
| --- | --- |
| Business capability | <One-sentence description of the capability> |
| Primary actors | <Users, administrators, operators, or systems that interact with it> |
| User value | <The practical outcome or problem solved> |
| Current state | <Use the relevant project labels, such as `COMPLETED`, `MVP`, `FUTURE`, `IDEA`, or `FINALIZED`, followed by a short evidence-based explanation> |
| Main entry points | <Primary user-visible routes, workflows, jobs, or operational entry points> |
| Primary components | <Components that own the current behavior> |
| Key boundaries | <Most important exclusions, ownership boundaries, or protected invariants> |

### Actors and User Value

| Actor | Need or goal | Value provided |
| --- | --- | --- |
| <Actor> | <What the actor needs to accomplish> | <How this feature helps> |

### Current User Experience

<Describe the observable experience that exists now. Focus on what the actor can see, do, or
receive rather than classes, endpoints, or tables. Include important administrator or operator
behavior when it materially affects the capability.>

- <Current observable behavior>
- <Current observable behavior>

### Scope and Boundaries

#### In Scope

- <Current behavior owned by this feature>

#### Out of Scope

- <Behavior owned elsewhere, intentionally excluded, or not part of the current delivery>

### Capability Map

<Explain in one sentence how the sub-features combine to deliver the parent capability. If there
are no sub-feature documents, say so and summarize the capability slices directly.>

| Sub-feature or capability slice | Document | Purpose | Current state |
| --- | --- | --- | --- |
| <Sub-feature> | [<Document title>](<sub-feature>.md) | <Business purpose, not an implementation description> | <Current/FUTURE status> |

### End-to-End Journey

<Describe the normal business journey from the actor's trigger to the resulting outcome. Keep the
steps technology-neutral; put controllers, services, and tables in Technical Data Flow.>

1. <Actor starts the journey.>
2. <The capability validates or resolves the relevant business context.>
3. <The actor completes the main interaction or the system performs the core work.>
4. <The feature records or returns the business result.>
5. <The actor sees the outcome or proceeds to the next capability.>

### Current Status and Direction

#### Current Implementation

- <What is implemented and verifiable now, with links to evidence where useful>

#### Known Gaps or Limitations

- <Known limitation, unresolved decision, incomplete integration, or "None currently documented">

#### FUTURE or Deferred

- `FUTURE`: <Planned or possible capability that is explicitly not current behavior, or "None currently documented">

## Engineering Reference

### Components Involved

| Component | Current role |
| --- | --- |
| Frontend (Next.js) | <Concrete role or Not applicable — reason> |
| Web Service (Spring Boot) | <Concrete role or Not applicable — reason> |
| AI Engine (FastAPI/Python) | <Concrete role or Not applicable — reason> |
| Data Processor (FastAPI/Python) | <Concrete role or Not applicable — reason> |
| Cleanup Service (Spring Boot) | <Concrete role or Not applicable — reason> |
| Database (PostgreSQL/pgvector) | <Concrete role or Not applicable — reason> |

### Technical Data Flow

<Show the current technical ownership and data movement. Remove unused steps and link to a
dedicated data-flow document when sequencing, retries, callbacks, or async ownership needs detail.>

```text
User or system trigger
  ↓
Frontend route / operational entry point
  ↓
Frontend API client
  ↓
Spring Boot controller and service
  ↓
PostgreSQL / AI Engine / Data Processor / Cleanup Service
  ↓
Response, persisted outcome, or downstream action
```

### Shared Business Rules

- <Authoritative rule, invariant, ownership constraint, authorization rule, or calculation policy>
- <Rule shared by multiple sub-features>

### Failure and Edge-Case Behavior

| Scenario | Expected behavior | Owner |
| --- | --- | --- |
| <Validation, authorization, dependency, empty-state, retry, or partial-failure scenario> | <User-visible and operational outcome> | <Owning component or feature> |

### Code Touch Map

<Keep the parent map concise: list the primary entry points and owners needed to route a human or
agent. Link to authoritative sub-feature Code Touch Maps for detailed file inventories. All paths
must be repository-relative.>

| Area | Primary path or authoritative map | Purpose |
| --- | --- | --- |
| Frontend | `front-end/src/...` or [Sub-feature map](<sub-feature>.md#code-touch-map) | <Primary UI/client entry point or Not applicable — reason> |
| Web Service | `web-service/<module>/src/...` or [Sub-feature map](<sub-feature>.md#code-touch-map) | <Primary API/business owner or Not applicable — reason> |
| AI Engine | `ai-engine/src/...` or [Sub-feature map](<sub-feature>.md#code-touch-map) | <Primary AI owner or Not applicable — reason> |
| Data Processor | `data-processor/src/...` or [Sub-feature map](<sub-feature>.md#code-touch-map) | <Primary processing owner or Not applicable — reason> |
| Cleanup Service | `cleanup-service/src/...` or [Sub-feature map](<sub-feature>.md#code-touch-map) | <Primary retention/job owner or Not applicable — reason> |
| Database | `common/db/ddl/...` or [Sub-feature map](<sub-feature>.md#code-touch-map) | <Primary persistence objects or Not applicable — reason> |
| Tests | `<component>/.../test/...` or [Sub-feature map](<sub-feature>.md#code-touch-map) | <Primary behavioral evidence or known coverage gap> |

### Related APIs

<Summarize feature-owned or feature-consumed contracts. Link to canonical API documentation for
request/response schemas, validation, and versioning details.>

| Method | Endpoint | Owner | Purpose |
| --- | --- | --- | --- |
| `GET`/`POST`/... | `/api/v1/...` | Web Service / AI Engine / Data Processor | <Business purpose> |

### Related Database Objects

<List business-significant persistence objects and canonical SQL ownership. Do not duplicate full
schemas. If persistence is not used, state why.>

| Table/View/SQL/Index | Purpose |
| --- | --- |
| `<table_or_sql>` | <Business data or integrity responsibility> |

### Tests and Acceptance Evidence

| Scenario or acceptance signal | Expected result | Evidence |
| --- | --- | --- |
| <Core happy path, authorization boundary, failure behavior, or business invariant> | <Observable result> | `<test-path>`, manual validation, or documented coverage gap |

### Related Docs

- [Master Feature Index](../README.md)
- [Sub-feature](<sub-feature>.md)
- [API documentation](../../api/README.md)
- [Database documentation](../../database/README.md)
- <Link relevant data-flow, ADR, SRS, drift-tracker, runbook, or implementation-plan documents only when they add context>

### AI Agent Notes

- Read the Overview, Snapshot, Current Status and Direction, and relevant sub-feature document before opening code.
- Start repository exploration from this README's Code Touch Map and linked sub-feature maps.
- Preserve the separation between current behavior, known gaps, and `FUTURE` behavior.
- Update only sections affected by an ordinary incremental change; do not mechanically rewrite the entire document.
- Update this README and the Master Feature Index when capability scope, status, shared rules, component ownership, or child documents change.
- Update controller consolidation and canonical API, database, data-flow, requirement, drift, or ADR documents when their documented triggers apply.

