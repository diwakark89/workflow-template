# Sub-Feature: Data Retention Scheduler - Cleanup Execution

## Human Orientation

### Overview

Cleanup execution applies a stored policy. It finds the oldest matching root rows, then either counts
them or deletes them with their child rows. A daily sweep runs enabled policies, and an internal
caller can dry-run or run one.

[Policy Management](policy-management.md) defines what a run does. The
[parent feature](README.md) gives the whole picture.

### Sub-Feature Snapshot

| Field | Summary |
| --- | --- |
| Parent feature | [Data Retention Scheduler](README.md) |
| Primary actors | The scheduler and internal callers |
| User value | Old rows are removed in bounded, repeatable runs |
| Current state | `MVP`: implemented with container tests; off by default in production Compose |
| Main trigger or entry point | The daily cron, or the `dry-run` and `run-now` routes |
| Turned on by | A running service. Sweeps need `enabled`; deletion needs `dryRun` false and database grants. |
| Result | Deleted rows, or none, and a latest-run record on the policy |
| Key boundaries | One run per policy, one transaction per chunk, UUID root ids only |

### Current User Experience

- A dry run reports how many root rows match, up to `maxRowsPerRun`. It deletes nothing.
- A live run reports the root rows selected and the rows its steps deleted.
- The result is stored on the policy and replaces the previous one. A skipped run is not stored.
- A failed run still answers `200`, with status `FAILED` and the error message.

### Scope and Boundaries

#### In Scope

- Claiming a policy, selecting rows, counting or deleting them, recording and scheduling.

#### Out of Scope

- Defining policies, owned by [Policy Management](policy-management.md).
- Cascade and restrict rules, which each target table's schema sets.

### User Journey

1. The sweep or a caller starts a run for one policy.
2. The run claims the policy. A policy already running is skipped.
3. The policy is validated again.
4. The oldest matching root rows are counted, or deleted chunk by chunk.
5. The result is stored on the policy.

### Current Status and Direction

#### Current Implementation

- Dry run, chunked deletion, rollback of a failed chunk, duplicate-run protection and the daily sweep.

#### Known Gaps or Limitations

- The grant script covers no processing-job, user exam or upload batch table. Those seeded policies fail, even dry runs.
- A database set up only by `skillify-dev.ps1` also lacks the invitation claim grant.
- The processing-job policy cannot delete a job that `core_concept_support_evidence` references. The chunk rolls back.
- Matches are taken oldest first, so later runs hit that job again. Its chunk and newer jobs stay.
- A dry run computes per-step counts and discards them, so child rows are not reported.
- A process stop, or a failed result write, leaves a policy `RUNNING`. The API cannot reset it.
- Only the latest run is kept. A dry run overwrites the record of the last live run.
- No row security policy for `cleanup_user` is committed. Where row security applies, reads return no rows and no error.
- Container tests connect as a superuser, not as `cleanup_user`.

#### FUTURE or Deferred

- `FUTURE`: scheduled cleanup on the production host, which the Compose file defers past the initial launch.

## Engineering Reference

### Business Rules

- A root row matches when its date column is older than now minus `retentionDays`, and every condition holds.
- The cutoff uses the UTC clock. A row with an empty date never matches.
- Matches are taken oldest first, then by id.
- A live run stops at `maxRowsPerRun` root rows or when none match.
- Each chunk holds at most `batchSize` root rows and runs every step in `stepOrder` in one transaction.
- `deletedRows` counts the rows the steps delete. Rows removed by cascade are not counted.
- The sweep takes enabled policies in name order. `dry-run` and `run-now` also work on disabled ones.
- `run-now` deletes when the policy has `dryRun` false. `dry-run` never deletes.

Cascades remove rows in tables that no step lists:

| Deleted root | Cascades can also remove |
| --- | --- |
| Exam attempts | Explanation feedback and access records, question quality reports and ratings, readiness and study plan links |
| Processing jobs | Job attempts, batch jobs and items, callback deliveries, ingestion work items and failures |
| Draft user exams | Question options, set membership, attempt answers, AI generation jobs and generated questions |

### Failure and Edge-Case Behavior

| Scenario | Expected behavior | Owner |
| --- | --- | --- |
| Unknown policy id | `404` `RESOURCE_NOT_FOUND` | Runner |
| Policy already running | `SKIPPED_ALREADY_RUNNING`; the stored record is unchanged | Runner |
| Policy no longer valid | `VALIDATION_FAILED` is recorded and nothing is selected | Runner |
| SQL, key or permission error | `FAILED` is recorded with the message; the failing chunk rolls back | Runner |
| Failure after earlier chunks | Earlier deletions stay. Selected rows include the failed chunk; deleted rows do not. | Runner |
| One policy throws in the sweep | The error is logged and the next policy runs | Scheduler |
| Service down at the scheduled time | The missed sweep is not replayed | Scheduler |

### Code Touch Map

#### Frontend

| Area | Path | Entry point or symbol | Caller / dependency | State access | Contract or invariant | Change impact |
| --- | --- | --- | --- | --- | --- | --- |
| Not applicable — no retention UI | — | — | — | — | — | — |

#### Web Service - Spring Boot

| Area | Path | Entry point or symbol | Caller / dependency | State access | Contract or invariant | Change impact |
| --- | --- | --- | --- | --- | --- | --- |
| Not applicable — no run caller | — | — | — | — | — | — |

#### AI Engine - FastAPI/Python

| Area | Path | Entry point or symbol | Caller / dependency | State access | Contract or invariant | Change impact |
| --- | --- | --- | --- | --- | --- | --- |
| Not applicable — not involved | — | — | — | — | — | — |

#### Data Processor - FastAPI/Python

| Area | Path | Entry point or symbol | Caller / dependency | State access | Contract or invariant | Change impact |
| --- | --- | --- | --- | --- | --- | --- |
| Not applicable — its job rows are a target only | — | — | — | — | — | — |

#### Cleanup Service - Spring Boot

| Area | Path | Entry point or symbol | Caller / dependency | State access | Contract or invariant | Change impact |
| --- | --- | --- | --- | --- | --- | --- |
| Application | `cleanup-service/src/main/java/com/skillify/cleanup/CleanupServiceApplication.java` | `CleanupServiceApplication` | Spring Boot | No durable state | Scheduling is enabled here | Every sweep |
| Scheduler | `cleanup-service/src/main/java/com/skillify/cleanup/scheduler/CleanupScheduler.java` | `runEnabledPolicies` | Spring cron | Orchestrates | Enabled policies only; one failure does not stop the sweep | Scheduler test |
| Controller | `cleanup-service/src/main/java/com/skillify/cleanup/api/InternalRetentionPolicyController.java` | `dryRun`, `runNow` | Internal callers | Orchestrates | `dry-run` forces preview; both ignore `enabled` | API documentation |
| Runner | `cleanup-service/src/main/java/com/skillify/cleanup/runner/RetentionPolicyRunner.java` | `runPolicy` | Scheduler and controller | Writes the run record | Claim, validate, run, record; run errors are stored | Runner tests |
| Selector | `cleanup-service/src/main/java/com/skillify/cleanup/runner/RootRecordSelector.java` | `selectEligibleRootIds` | Runner | Reads | UTC cutoff from `retentionDays` | Row eligibility |
| SQL builder | `cleanup-service/src/main/java/com/skillify/cleanup/runner/RetentionSqlBuilder.java` | `selectRootIds`, `countStepRows`, `deleteStepRows` | Selector and executors | No durable state | Identifiers are checked and values bound | SQL builder test |
| Dry run | `cleanup-service/src/main/java/com/skillify/cleanup/runner/DryRunExecutor.java` | `estimate` | Runner | Reads | Never deletes | Runner discards the result |
| Deletion | `cleanup-service/src/main/java/com/skillify/cleanup/runner/DeletionExecutor.java` | `deleteChunk` | Runner | Writes | One transaction per chunk | Partial-failure behavior |
| Repository | `cleanup-service/src/main/java/com/skillify/cleanup/policy/RetentionPolicyRepository.java` | `findEnabled`, `tryClaimRun`, `recordRunResult` | Scheduler and runner | Reads / writes | The claim is one conditional update | Concurrency |

#### Database

| Object / canonical source | Access and owner | Constraints, indexes, and lifecycle | Protected data or business invariant | Change impact |
| --- | --- | --- | --- | --- |
| `common/db/ddl/01_schema.sql` | Target tables, owned by other features | Cascade and restrict keys decide what a delete removes or refuses | Step order must respect foreign keys | Review seeds when keys change |
| `retention_policy` | Cleanup Service writes the latest-run columns | Status values are check constrained | One latest record per policy | API responses |
| `cleanup-service/src/main/resources/db/admin/cleanup_user_grants.sql` | Role `cleanup_user` | Grants on attempt tables, invitation claims and policy tables | The role needs access to every root and step table | Add grants with each target |

#### API Endpoints and Inter-Service Contracts

| Caller | Method / event | Endpoint or contract | Owner | Authorization and input contract | Idempotency / concurrency | Success and failure semantics | Change impact |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Internal caller | `POST` | `/internal/retention-policies/{policyId}/dry-run` | `dryRun` | Token; no body | One run per policy | `200` with a run status, or `404` | API documentation |
| Internal caller | `POST` | `/internal/retention-policies/{policyId}/run-now` | `runNow` | Token; no body | One run per policy | `200` with a run status, or `404` | API documentation |

#### Configuration, Feature Flags, and External Dependencies

| Concern | Source path / key | Owner | Default and rollout boundary | Safe operational notes | Change impact |
| --- | --- | --- | --- | --- | --- |
| Schedule | `cleanup.cron` in `cleanup-service/src/main/resources/application.yml` | Cleanup Service | `0 0 3 * * *`; override with `CLEANUP_CRON` | Six fields, seconds first | Operations |
| Time zone | `cleanup.default-timezone` | Cleanup Service | `UTC`; override with `CLEANUP_DEFAULT_TIMEZONE` | Sets the cron zone only | Sweep time |
| Database login | `CLEANUP_DB_URL`, `CLEANUP_DB_USER`, `CLEANUP_DB_PASSWORD` | Cleanup Service | User `cleanup_user` by default | Supply the password from the environment | Grants |
| Production start | `deployment/docker-compose.yml`, profile `cleanup` | Deployment | Not started unless the profile is chosen | Starting it enables the sweep, not any policy | Deployment documentation |

#### Asynchronous Work and Side Effects

| Trigger / job | Owner | Durable record or outbox | Idempotency / retry / recovery | Downstream effect | Change impact |
| --- | --- | --- | --- | --- | --- |
| Daily sweep | `runEnabledPolicies` | Latest-run columns on the policy | No retry; the next sweep selects again | Rows are deleted by live policies | Operations |

#### Authorization, Ownership, and Protected Boundaries

| Decision point | Owner / entry point | Rule enforced | Evidence or contract | Change impact |
| --- | --- | --- | --- | --- |
| Run routes | `InternalServiceTokenFilter` | One shared token; no per-user permission | `InternalServiceTokenFilterTest` | Internal callers |
| Database | `cleanup_user` role | Direct reads and deletes need a grant; cascades run regardless | Grant script and schema | New targets |

#### Observability and Audit Evidence

| Signal | Owner / source | What it proves | Safe fields and exclusions | Change impact |
| --- | --- | --- | --- | --- |
| Sweep log | `CleanupScheduler` | Status, mode and counts for each policy swept | Policy id and counts | Alerting |
| Failure log | `RetentionPolicyRunner` | A run failed during selection or deletion | Includes the database error message | Alerting |
| Health and metrics | `/actuator/health`, `/actuator/info`, `/actuator/prometheus` | The service is up | Metrics need their own bearer token; no run metrics | Monitoring |

#### Tests and Acceptance Evidence

| Layer | Path | Coverage level and runtime | Business rule or scenario | Known gap / change impact |
| --- | --- | --- | --- | --- |
| Cleanup Service | `cleanup-service/src/test/java/com/skillify/cleanup/runner/RetentionPolicyRunnerTest.java` | Unit with mocks | Skip, validation failure, dry run, partial failure | No stale `RUNNING` case |
| Cleanup Service | `cleanup-service/src/test/java/com/skillify/cleanup/runner/RetentionSqlBuilderTest.java` | Unit | Bound values and root id array | Value types are not covered |
| Database | `cleanup-service/src/test/java/com/skillify/cleanup/runner/RetentionPolicyRunnerIntegrationTest.java` | PostgreSQL container | Dry run, delete order, rollback, running claim | Superuser connection |
| Database | `cleanup-service/src/test/java/com/skillify/cleanup/runner/InvitationLinkHoldRetentionPolicyIntegrationTest.java` | PostgreSQL container | Seeded hold policy removes only old held claims | Superuser connection |
| Database | `cleanup-service/src/test/java/com/skillify/cleanup/runner/UserExamRetentionPolicyRunnerIntegrationTest.java` | PostgreSQL container | Draft exam and upload batch deletion | Builds its own policies |
| Cleanup Service | `cleanup-service/src/test/java/com/skillify/cleanup/scheduler/CleanupSchedulerTest.java` | Unit with mocks | Sweep continues after a failure | Cron timing is not covered |

#### Change Impact and Documentation Updates

| Change type or companion record | Update required? | Authoritative destination | What to refresh or verify |
| --- | --- | --- | --- |
| Feature or sub-feature behavior | Yes | `common/docs/features/data-retention-scheduler/` and `common/docs/features/README.md` | Run rules, gaps and status |
| Public/internal endpoint, controller, or proxy | Yes | `common/docs/features/controller-consolidation.md` and `common/docs/api/README.md` | Run routes and results |
| Async flow, retry, callback, or ownership | Yes | `common/docs/data-flow/` | A retention flow, if retries or recovery are added |
| Schema, index, retention, or versioning | Yes | `common/docs/database/schema.md` and `common/db/ddl/` | Keys that affect delete order |
| Requirement, rollout, or known drift | Yes | `common/docs/software-requirements-specification.md` and `common/docs/implementation-gap-and-drift-tracker.md` | Scope and open gaps |
| Architecture decision or operational procedure | Yes | `common/docs/adr/` or `common/docs/runbooks/` | Recovery of a stuck run |

### Technical Data Flow

```text
Daily cron, or dry-run / run-now call
  -> RetentionPolicyRunner.runPolicy
  -> claim the policy (status RUNNING)
  -> RetentionPolicyValidator
  -> RootRecordSelector
  -> DryRunExecutor, or DeletionExecutor chunk by chunk
  -> latest-run status, counts and error on the policy
```

### Tests and Acceptance Evidence

| Scenario or acceptance signal | Expected result | Evidence |
| --- | --- | --- |
| Policy already marked running | Run is skipped | `cleanup-service/src/test/java/com/skillify/cleanup/runner/RetentionPolicyRunnerIntegrationTest.java` |
| A delete chunk fails | Its deletions roll back and the policy is `FAILED` | `cleanup-service/src/test/java/com/skillify/cleanup/runner/RetentionPolicyRunnerIntegrationTest.java` |
| Draft user exam run | Child rows, root and cascaded rows are removed | `cleanup-service/src/test/java/com/skillify/cleanup/runner/UserExamRetentionPolicyRunnerIntegrationTest.java` |

**Not proven yet:** runs as `cleanup_user`, the seeded processing-job policy, recovery of a stuck run
and the run routes over HTTP.

### Related Docs

- [Parent feature](README.md)
- [Master Feature Index](../README.md)
- [Policy Management](policy-management.md)
- [API documentation](../../api/README.md#data-retention-scheduler-apis)
- [Database documentation](../../database/schema.md)
- [Gap tracker](../../implementation-gap-and-drift-tracker.md)

### AI Agent Notes

- Check every foreign key into a target table before adding or reordering a step.
- A dry run does not preview child or cascaded rows, so read the schema as well.
