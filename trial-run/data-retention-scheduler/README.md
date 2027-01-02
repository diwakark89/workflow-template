# Feature: Data Retention Scheduler

## Human Orientation

### Overview

The Data Retention Scheduler removes database rows that Skillify no longer needs, such as abandoned
drafts and finished jobs. It is for the operators and engineers who decide what is kept and for how
long. It has no screen for learners or administrators.

A retention policy names a table, an age limit, filters and the delete order. A separate service,
`cleanup-service`, runs every enabled policy once a day by default. An internal caller can also
preview or run one policy. A new policy starts in dry-run mode, which reports what it would select
and deletes nothing.

The production Compose file starts the service only when the `cleanup` profile is chosen. All seeded
policies are disabled and in dry-run mode.

### Feature Snapshot

| Field | Summary |
| --- | --- |
| Business capability | Delete rows past a per-policy age, child tables first, in bounded chunks. |
| Primary actors | The daily scheduler, and operators or services holding the internal token. |
| User value | Stale drafts, finished jobs and lapsed holds can be removed on a fixed rule. |
| Current state | `MVP`: implemented, with no UI. Off by default in production Compose; deployment was not checked. |
| Main entry points | The daily sweep and internal routes under `/internal/retention-policies`. |
| Turned on by | A running service. Sweeps need an enabled policy; deletion needs dry-run off and database grants. |
| Primary components | `cleanup-service/` and PostgreSQL. |
| Key boundaries | No browser-facing route, no raw SQL in policies, no route that deletes a policy. |

### Actors and User Value

| Actor | Need or goal | Value provided |
| --- | --- | --- |
| Operator | Decide what is removed and check it first | Policies, dry runs and a latest-run record for each policy |
| Scheduler | Apply enabled policies without supervision | A daily sweep that continues after a policy fails |
| Learner | Not a direct user | Old drafts and unused invitation holds can be removed without any action |

### Current User Experience

There is no screen. Work happens through the internal API, the daily sweep and the service logs.

- An operator lists, reads, creates and replaces policies, and switches each one on or off.
- An operator can dry-run a policy, or run it now in the mode the policy is set to.
- Each policy shows the status, times, counts and error of its latest run only.

Five policies are seeded:

| Seeded policy | Removes |
| --- | --- |
| Delete old draft exam attempts | In-progress attempts with no linked test, created over 30 days ago |
| Delete old terminal question-processing jobs | Jobs neither queued nor processing, completed over 10 days ago |
| Delete abandoned draft user exams | Private exams still in draft, created over 30 days ago |
| Delete orphaned user exam upload batches | Upload batches with no exam, created over 30 days ago |
| Delete lapsed anonymous invitation-link holds | Held invitation claims whose reservation expired over 7 days ago |

### Scope and Boundaries

#### In Scope

- Policy storage, validation and the internal management API.
- Dry runs, live deletion and the daily sweep.

#### Out of Scope

- Scheduled work that runs inside the Web Service.
- Soft deletion and lifecycle rules owned by each business feature.
- Backups, restore and log retention.

### Capability Map

One sub-feature defines what may be deleted and the other runs it.

| Sub-feature or capability slice | Document | Purpose | Current state |
| --- | --- | --- | --- |
| Policy management | [Policy Management](policy-management.md) | Define, check, switch and inspect policies | `MVP` |
| Cleanup execution | [Cleanup Execution](cleanup-execution.md) | Preview and delete rows, on schedule or on request | `MVP` |

### End-to-End Journey

1. An operator picks a seeded policy or creates one.
2. The operator dry-runs it and reads how many root rows it selects.
3. A database administrator confirms the service role can read and delete every table involved.
4. The operator replaces the policy with dry-run off, and enables it.
5. The daily sweep deletes matching rows and records the result on the policy.

### Current Status and Direction

#### Current Implementation

- Policy API, validation, dry run, chunked deletion, duplicate-run protection and the daily sweep.
- Unit and PostgreSQL container tests cover the runner, validator, seeds and sweep.

#### Known Gaps or Limitations

- Under the committed grant script, three seeded policies fail: processing jobs, draft user exams and upload batches.
- The processing-job policy cannot delete a job that concept-support evidence still references.
- A dry run reports selected root rows only, not the child rows.
- A run cut off by a process stop stays `RUNNING`, and later runs are skipped until the row is corrected.
- [Cleanup Execution](cleanup-execution.md#current-status-and-direction) and [Policy Management](policy-management.md#current-status-and-direction) list the rest.

#### FUTURE or Deferred

- `FUTURE`: scheduled cleanup on the production host, which the Compose file defers past the initial launch.

## Engineering Reference

### Components Involved

| Component | Current role |
| --- | --- |
| Frontend (Next.js) | Not applicable — no retention page, client or proxy |
| Web Service (Spring Boot) | Not applicable — writes some target rows but never calls the retention API |
| AI Engine (FastAPI/Python) | Not applicable — not involved |
| Data Processor (FastAPI/Python) | Not applicable — its job rows are a deletion target only |
| Cleanup Service (Spring Boot) | Owns the policy API, validation, scheduler and deletion |
| Database (PostgreSQL/pgvector) | Holds policies, latest-run results and the target rows |

### Technical Data Flow

```text
Daily cron, or internal API call with X-Internal-Service-Token
  -> CleanupScheduler or InternalRetentionPolicyController
  -> RetentionPolicyRunner: claim the policy, validate it
  -> RootRecordSelector: oldest matching root ids
  -> DryRunExecutor (count) or DeletionExecutor (delete steps, chunk by chunk)
  -> latest-run columns on retention_policy
```

### Shared Business Rules

- Every route except health, info and metrics needs the `X-Internal-Service-Token` header.
- A blank configured token rejects all of those routes.
- A new policy is always saved in dry-run mode.
- Policies name tables and columns as plain identifiers. Filter values are bound parameters.
- The validator rejects table names on a configured blocked list.
- The root table is deleted last, after every child step.
- The database role's grants limit direct deletes. Database cascades also remove linked rows.
- Only one run of a policy proceeds at a time.

### Failure and Edge-Case Behavior

| Scenario | Expected behavior | Owner |
| --- | --- | --- |
| Missing or wrong token | `401` `INTERNAL_TOKEN_REQUIRED`; nothing runs | Cleanup Service |
| Unknown policy id | `404` `RESOURCE_NOT_FOUND` | Cleanup Service |
| Invalid policy on save or enable | `400` `VALIDATION_FAILED` with each error | Cleanup Service |
| Delete fails during a run | That chunk rolls back, earlier chunks stay deleted, the policy records `FAILED` | Cleanup Service |
| Policy already running | `SKIPPED_ALREADY_RUNNING`; the stored record is unchanged | Cleanup Service |
| One policy fails in the sweep | The sweep continues with the next policy | Cleanup Service |

### Code Touch Map

| Area | Primary path or authoritative map | Purpose |
| --- | --- | --- |
| Frontend | Not applicable — no retention UI | No entry point |
| Web Service | Not applicable — no caller | No entry point |
| AI Engine | Not applicable — not involved | No entry point |
| Data Processor | Not applicable — not involved | No entry point |
| Cleanup Service | `cleanup-service/src/main/java/com/skillify/cleanup/scheduler/CleanupScheduler.java` | Daily sweep |
| Cleanup Service | `cleanup-service/src/main/java/com/skillify/cleanup/api/InternalRetentionPolicyController.java` | Internal policy and run routes |
| Cleanup Service | [Execution map](cleanup-execution.md#code-touch-map) and [policy map](policy-management.md#code-touch-map) | Full file maps |
| Database | `common/db/ddl/01_schema.sql` | Policy tables and the keys that shape deletion |
| Tests | `cleanup-service/src/test/java/com/skillify/cleanup` | Unit and container tests |

### Related APIs

| Method | Endpoint | Owner | Purpose |
| --- | --- | --- | --- |
| `GET`, `POST` | `/internal/retention-policies` | Cleanup Service | List or create policies |
| `GET`, `PUT` | `/internal/retention-policies/{policyId}` | Cleanup Service | Read or replace a policy |
| `PATCH` | `/internal/retention-policies/{policyId}/enable` | Cleanup Service | Enable for the sweep |
| `PATCH` | `/internal/retention-policies/{policyId}/disable` | Cleanup Service | Disable for the sweep |
| `POST` | `/internal/retention-policies/{policyId}/dry-run` | Cleanup Service | Preview one policy |
| `POST` | `/internal/retention-policies/{policyId}/run-now` | Cleanup Service | Run one policy now |

The [API documentation](../../api/README.md#data-retention-scheduler-apis) lists the routes and run result fields.

### Related Database Objects

| Table/View/SQL/Index | Purpose |
| --- | --- |
| `retention_policy` | Policy header, switches and latest-run result |
| `retention_policy_condition` | Filters on the root table |
| `retention_policy_step` | Ordered delete steps |
| `common/db/ddl/03_seed.sql` | The five seeded policies |
| `cleanup-service/src/main/resources/db/admin/cleanup_user_grants.sql` | Service role and table grants |

### Tests and Acceptance Evidence

| Scenario or acceptance signal | Expected result | Evidence |
| --- | --- | --- |
| Dry run | Records `DRY_RUN_SUCCESS`; target rows stay | `cleanup-service/src/test/java/com/skillify/cleanup/runner/RetentionPolicyRunnerIntegrationTest.java` |
| Live run | Child rows then root rows are deleted and counted | `cleanup-service/src/test/java/com/skillify/cleanup/runner/RetentionPolicyRunnerIntegrationTest.java` |
| Sweep with a failing policy | Later policies still run | `cleanup-service/src/test/java/com/skillify/cleanup/scheduler/CleanupSchedulerTest.java` |
| Missing or wrong token | Request is rejected | `cleanup-service/src/test/java/com/skillify/cleanup/config/InternalServiceTokenFilterTest.java` |

**Not proven yet:** behavior under the real `cleanup_user` role, most policy routes over HTTP, and the
seeded processing-job policy.

### Related Docs

- [Master Feature Index](../README.md)
- [Policy Management](policy-management.md)
- [Cleanup Execution](cleanup-execution.md)
- [API documentation](../../api/README.md#data-retention-scheduler-apis)
- [Database schema](../../database/schema.md)
- [Requirements](../../software-requirements-specification.md#512-data-retention-and-lifecycle-management)
- [Gap tracker](../../implementation-gap-and-drift-tracker.md)
- [Local development](../../local-development.md)

### AI Agent Notes

- Read Cleanup Execution before changing a step or seed: cascades remove more than the listed tables.
- `run-now` deletes when a policy has dry-run off, even if the policy is disabled.
- Update this README and the Master Feature Index when scope, status or sub-features change.
