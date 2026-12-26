# Code Touch Map Template

Use this block in feature or sub-feature documentation when the capability touches implementation.

## Authoring Contract

- Record implementation-backed paths and the concrete class, function, route, job, migration, or configuration key that a later agent should inspect first. Do not use a directory-only entry when a stable entry point is known.
- For each applicable entry, identify its caller/callee or data dependency, whether it reads, writes, or only orchestrates state, and the contract or invariant a change must preserve.
- Keep the map focused on change routing, not a complete file inventory. Link canonical API, database, data-flow, ADR, and runbook documents instead of reproducing their full contents.
- Every section below must be completed. For a component or concern not involved, write `Not applicable — <reason>` in a row; do not omit the section or leave placeholders behind.
- Use repository-relative paths only. Mark unverified or deferred behavior as a known gap rather than implying that it exists.

## Code Touch Map

### Frontend

| Area | Path | Entry point or symbol | Caller / dependency | State access | Contract or invariant | Change impact |
| --- | --- | --- | --- | --- | --- | --- |
| Page / Route | `front-end/src/app/...` | `<page or route export>` | `<navigation source or route params>` | Read / orchestrates | `<authorization, route, or rendering rule>` | `<what else to review if this changes>` |
| Component | `front-end/src/...` | `<component>` | `<parent, hook, or provider>` | Read / writes local state | `<UI or accessibility rule>` | `<affected UI behavior>` |
| Hook / State | `front-end/src/...` | `<hook, store, or query key>` | `<component and service>` | Read / writes client state | `<cache, lifecycle, or concurrency rule>` | `<affected callers or cache behavior>` |
| API Client | `front-end/src/services/...` | `<function>` | `<backend endpoint and DTO>` | Reads / writes remote state | `<request/response or error contract>` | `<consumer and endpoint documentation to update>` |
| Types / Validation | `front-end/src/...` | `<type, schema, or parser>` | `<client, component, or route>` | No durable state | `<compatibility or validation rule>` | `<callers that must stay compatible>` |

### Web Service - Spring Boot

| Area | Path | Entry point or symbol | Caller / dependency | State access | Contract or invariant | Change impact |
| --- | --- | --- | --- | --- | --- | --- |
| Controller | `web-service/<module>/src/main/java/.../controller/...` | `<handler method>` | `<public/internal caller and route>` | Orchestrates | `<authorization and HTTP contract>` | `<client, API, and controller-consolidation updates>` |
| Service | `web-service/<module>/src/main/java/.../service/...` | `<service method>` | `<controller, port, or service>` | Reads / writes | `<transaction, business, idempotency, or ownership rule>` | `<downstream services and tests>` |
| Repository / Persistence | `web-service/<module>/src/main/java/.../repository/...` | `<query or method>` | `<service and entity/projection>` | Reads / writes | `<locking, fetch, soft-delete, or query rule>` | `<schema/index and integration-test review>` |
| DTO / Mapper | `web-service/<module>/src/main/java/.../dto/...` | `<DTO or mapper>` | `<controller, service, or client>` | No durable state | `<wire compatibility or mapping rule>` | `<API consumers and contract docs>` |
| Config / Validator / Port | `web-service/<module>/src/main/java/...` | `<property, validator, port, or adapter>` | `<owner and external/internal dependency>` | Varies | `<policy, quota, feature-flag, or boundary rule>` | `<configuration, operations, or dependency impact>` |

### AI Engine - FastAPI/Python

| Area | Path | Entry point or symbol | Caller / dependency | State access | Contract or invariant | Change impact |
| --- | --- | --- | --- | --- | --- | --- |
| Router / Ingress | `ai-engine/src/...` | `<route handler>` | `<allowlisted internal caller>` | Orchestrates | `<internal identity and fixed-capability boundary>` | `<web-service contract and auth review>` |
| Capability Service / Validation | `ai-engine/src/...` | `<service function>` | `<router, provider client, and schema>` | No database state | `<prompt, validation, fallback, or safe-logging rule>` | `<provider behavior and contract consumers>` |
| Schema / Model | `ai-engine/src/...` | `<Pydantic model>` | `<router and caller>` | No durable state | `<structured-output compatibility>` | `<request/response consumers>` |
| Provider / Registry | `ai-engine/src/...` | `<provider client or registry entry>` | `<capability service>` | No database state | `<model selection, credential, or fallback boundary>` | `<configuration and operational evidence>` |

### Data Processor - FastAPI/Python

| Area | Path | Entry point or symbol | Caller / dependency | State access | Contract or invariant | Change impact |
| --- | --- | --- | --- | --- | --- | --- |
| Router / Endpoint | `data-processor/src/...` | `<route handler>` | `<web-service caller or callback>` | Orchestrates | `<internal contract and authorization rule>` | `<gateway/API and callback consumers>` |
| Service / Processor | `data-processor/src/...` | `<processor or service>` | `<router, job, repository, or AI Engine>` | Reads / writes | `<processing, retry, or ownership rule>` | `<jobs, persistence, and tests>` |
| Job / Callback | `data-processor/src/...` | `<job or callback handler>` | `<scheduler, queue, or web-service>` | Reads / writes | `<idempotency, recovery, or callback rule>` | `<flow, operations, and reconciliation>` |
| Embeddings / Vector | `data-processor/src/...` | `<embedding or similarity function>` | `<processor and pgvector object>` | Reads / writes | `<embedding/similarity scope and exclusion rule>` | `<vector index, database, and protected-boundary review>` |
| Schema / Shared Helper | `data-processor/src/...` | `<model or helper>` | `<processor and contract consumer>` | Varies | `<validation or shared behavior rule>` | `<all feature consumers>` |

### Cleanup Service - Spring Boot

| Area | Path | Entry point or symbol | Caller / dependency | State access | Contract or invariant | Change impact |
| --- | --- | --- | --- | --- | --- | --- |
| Controller / Scheduler / Job | `cleanup-service/src/...` | `<handler, schedule, or job>` | `<internal caller or scheduler>` | Orchestrates / writes | `<retention, authorization, or timing rule>` | `<operations schedule and recovery>` |
| Service / Repository / Migration | `cleanup-service/src/...` | `<method, query, or migration>` | `<job and database object>` | Reads / writes | `<transaction, retention, or audit rule>` | `<schema, runbook, and Testcontainers coverage>` |
| DTO / Config / Validator | `cleanup-service/src/...` | `<type, property, or validator>` | `<controller, job, or service>` | Varies | `<contract or policy rule>` | `<callers and configuration documentation>` |

### Database

| Object / canonical source | Access and owner | Constraints, indexes, and lifecycle | Protected data or business invariant | Change impact |
| --- | --- | --- | --- | --- |
| `common/db/ddl/01_schema.sql` | `<owning component; read/write>` | `<table, FK, trigger, soft-delete, or versioning rule>` | `<ownership, isolation, retention, or data-integrity rule>` | `<canonical schema, migrations, and tests to review>` |
| `common/db/ddl/02_indexes.sql` | `<query owner; read>` | `<index, uniqueness, partial predicate, or vector index>` | `<performance or concurrency rule>` | `<affected query and integration-test evidence>` |
| `<table/view/function/migration>` | `<owner; read/write>` | `<constraint/index/lifecycle>` | `<invariant>` | `<related API, flow, and test updates>` |

### API Endpoints and Inter-Service Contracts

| Caller | Method / event | Endpoint or contract | Owner | Authorization and input contract | Idempotency / concurrency | Success and failure semantics | Change impact |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `<frontend, service, job, or callback>` | `GET` / `POST` / `<event>` | `/api/v1/...` or `<typed contract>` | `<component and handler>` | `<actor/permission/internal identity and DTO>` | `<key, lock, version, or Not applicable — reason>` | `<success result and typed rejection/retry outcome>` | `<consumers and canonical API/flow docs>` |

### Configuration, Feature Flags, and External Dependencies

| Concern | Source path / key | Owner | Default and rollout boundary | Safe operational notes | Change impact |
| --- | --- | --- | --- | --- | --- |
| `<property, environment variable, feature flag, provider, scheduler, or external service>` | `<repository-relative path and key>` | `<component>` | `<enabled/default behavior and rollout rule>` | `<secret handling, timeout, fallback, or dependency risk>` | `<runbook, deployment, or consumer updates>` |

### Asynchronous Work and Side Effects

| Trigger / job | Owner | Durable record or outbox | Idempotency / retry / recovery | Downstream effect | Change impact |
| --- | --- | --- | --- | --- | --- |
| `<scheduler, event, callback, or async task>` | `<component and symbol>` | `<table/event or Not applicable — reason>` | `<dedupe key, retry owner, reconciliation>` | `<notification, callback, cache invalidation, or external call>` | `<flow, runbook, and test updates>` |

### Authorization, Ownership, and Protected Boundaries

| Decision point | Owner / entry point | Rule enforced | Evidence or contract | Change impact |
| --- | --- | --- | --- | --- |
| `<route, service method, RLS policy, or job>` | `<component and symbol>` | `<actor permission, tenant/creator scope, isolation, or explicit exclusion>` | `<test, ADR, feature rule, or API contract>` | `<callers and regressions to preserve>` |

### Observability and Audit Evidence

| Signal | Owner / source | What it proves | Safe fields and exclusions | Change impact |
| --- | --- | --- | --- | --- |
| `<log, metric, trace, audit row, dashboard, or alert>` | `<path/symbol or operational document>` | `<state transition, failure, latency, or access evidence>` | `<IDs/counts/statuses allowed; secrets/PII/body content excluded>` | `<runbook, alert, or regression evidence>` |

### Tests and Acceptance Evidence

| Layer | Path | Coverage level and runtime | Business rule or scenario | Known gap / change impact |
| --- | --- | --- | --- | --- |
| Frontend / Web Service / AI Engine / Data Processor / Cleanup Service / Database | `<component>/.../test/...` | `<unit, integration, contract, E2E; fixtures, Testcontainers, or external dependency>` | `<observable behavior, authorization, failure, or invariant>` | `<gap or affected regression suite>` |

### Change Impact and Documentation Updates

Complete every row. State `Not applicable — <reason>` where the trigger does not apply.

| Change type or companion record | Update required? | Authoritative destination | What to refresh or verify |
| --- | --- | --- | --- |
| Feature or sub-feature behavior | Yes / Not applicable — reason | `common/docs/features/<feature>/...` and `common/docs/features/README.md` | `<current behavior, scope, status, map, and evidence>` |
| Public/internal endpoint, controller, or proxy | Yes / Not applicable — reason | `common/docs/features/controller-consolidation.md` and `common/docs/api/...` | `<owner, route, DTO/contract, and caller>` |
| Async flow, retry, callback, or ownership | Yes / Not applicable — reason | `common/docs/data-flow/...` | `<sequence, state transition, recovery, and operations>` |
| Schema, index, retention, or versioning | Yes / Not applicable — reason | `common/docs/database/...` and `common/db/ddl/...` | `<canonical persistence rule and validation>` |
| Requirement, rollout, or known drift | Yes / Not applicable — reason | `common/docs/software-requirements-specification.md` or `common/docs/implementation-gap-and-drift-tracker.md` | `<scope, status, or unresolved gap>` |
| Architecture decision or operational procedure | Yes / Not applicable — reason | `common/docs/adr/...` or `common/docs/runbooks/...` | `<decision, supersession, recovery, or operator action>` |
