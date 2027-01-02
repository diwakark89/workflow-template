# Sub-Feature: Data Retention Scheduler - Policy Management

## Human Orientation

### Overview

An operator uses policy management to say which rows may be deleted, and when. A policy holds a root
table, an age limit, optional filters, ordered delete steps and run limits. Policies are managed
through internal API calls or seeded by database scripts. There is no screen.

The result is a stored policy that [Cleanup Execution](cleanup-execution.md) reads. The
[parent feature](README.md) gives the whole picture.

### Sub-Feature Snapshot

| Field | Summary |
| --- | --- |
| Parent feature | [Data Retention Scheduler](README.md) |
| Primary actors | Operators or internal callers holding the service token |
| User value | Retention rules can change without a code change |
| Current state | `MVP`: API and validation are implemented; there is no UI |
| Main trigger or entry point | A call to `/internal/retention-policies` |
| Turned on by | A running `cleanup-service` with a non-blank internal token |
| Result | A saved policy with its conditions and steps |
| Key boundaries | No raw SQL, no blocked table names, no policy deletion through the API |

### Current User Experience

- List policies, newest first, 20 per page by default and at most 100.
- Read one policy with its conditions, steps and latest-run record.
- Create a policy. It is saved in dry-run mode whatever the request says.
- A new policy is disabled unless the request sets `enabled` to true.
- Replace a policy with a full new definition. An omitted `enabled` keeps the current switch.
- Enable or disable a policy for the daily sweep.

### Scope and Boundaries

#### In Scope

- Defaults, validation, storage, enable and disable, and the seeded definitions.

#### Out of Scope

- Running and deleting, owned by [Cleanup Execution](cleanup-execution.md).
- Database role grants, applied by a database administrator.

### User Journey

1. The operator sends a policy with its table, date column, age and steps.
2. The service applies defaults and lower-cases table and column names.
3. Validation returns every error it finds, or the policy is saved.
4. The operator dry-runs it, then replaces it with `dryRun` set to false.
5. The operator enables it for the daily sweep.

### Current Status and Direction

#### Current Implementation

- Create, read, list, replace, enable and disable, stored in three tables.

#### Known Gaps or Limitations

- No route deletes a policy.
- Nothing records who changed a policy; only the update time is kept.
- Validation does not check that tables and columns exist. A wrong name fails the run.
- Filter values are bound as text. Comparing a non-text column is expected to fail; no test covers it.
- A missing or unreadable body, or a malformed policy id, reaches the catch-all handler and returns `500`.
- No test calls the create, replace, enable or disable routes over HTTP.

#### FUTURE or Deferred

- `FUTURE`: None currently documented.

## Engineering Reference

### Business Rules

| Field | Default when omitted | Allowed |
| --- | --- | --- |
| `rootIdColumn` | `id` | A safe identifier |
| `retentionDays` | 30 | At least 1 |
| `batchSize` | 500 | 100 to 1000, and not above `maxRowsPerRun` |
| `maxRowsPerRun` | 10000 | 1000 to 50000 |
| `dryRun` | true | Always true on create |
| `enabled` | false on create, unchanged on replace | true or false |

- `policyName`, `rootTable` and `dateColumn` are required. The name is unique.
- Identifiers start with a letter and hold only lower-case letters, digits and underscores.
- Conditions are optional and target the root table only.
- Operators are `EQUALS`, `NOT_EQUALS`, `IS_NULL` and `IS_NOT_NULL`. All conditions must hold.
- Value operators need a value; null operators reject one.
- At least one step is required, using `DELETE_BY_ROOT_IDS` or `DELETE_ROOT_BY_IDS`.
- Exactly one root step targets the root table and id column, and runs last.
- Condition and step orders are unique and not negative.
- Root, condition and step tables are checked against built-in blocked names plus `cleanup.blocked-tables`.
- Enabling validates the policy again. Disabling does not.
- A replace that omits `dryRun` returns the policy to dry-run mode.
- A replace that omits `conditions` removes them all, so every row older than the cutoff matches.
- Re-applying the seed script resets a seeded policy to disabled and dry-run.

### Failure and Edge-Case Behavior

| Scenario | Expected behavior | Owner |
| --- | --- | --- |
| Missing or wrong token | `401` `INTERNAL_TOKEN_REQUIRED` | Token filter |
| Validation error | `400` `VALIDATION_FAILED` with `validationErrors` | Validator |
| Name already used | `400` `DUPLICATE_RESOURCE` | Policy service |
| Unknown policy id | `404` `RESOURCE_NOT_FOUND` | Policy service |
| Database constraint violation | `400` `DATA_CONSTRAINT_VIOLATION` | Error handler |
| Page or size out of range | Page is at least 0; size is held between 1 and 100 | Policy service |
| Policy changed during its run | The run keeps the definition it loaded | Runner |

### Code Touch Map

#### Frontend

| Area | Path | Entry point or symbol | Caller / dependency | State access | Contract or invariant | Change impact |
| --- | --- | --- | --- | --- | --- | --- |
| Not applicable — no retention UI | — | — | — | — | — | — |

#### Web Service - Spring Boot

| Area | Path | Entry point or symbol | Caller / dependency | State access | Contract or invariant | Change impact |
| --- | --- | --- | --- | --- | --- | --- |
| Not applicable — no policy caller | — | — | — | — | — | — |

#### AI Engine - FastAPI/Python

| Area | Path | Entry point or symbol | Caller / dependency | State access | Contract or invariant | Change impact |
| --- | --- | --- | --- | --- | --- | --- |
| Not applicable — not involved | — | — | — | — | — | — |

#### Data Processor - FastAPI/Python

| Area | Path | Entry point or symbol | Caller / dependency | State access | Contract or invariant | Change impact |
| --- | --- | --- | --- | --- | --- | --- |
| Not applicable — not involved | — | — | — | — | — | — |

#### Cleanup Service - Spring Boot

| Area | Path | Entry point or symbol | Caller / dependency | State access | Contract or invariant | Change impact |
| --- | --- | --- | --- | --- | --- | --- |
| Controller | `cleanup-service/src/main/java/com/skillify/cleanup/api/InternalRetentionPolicyController.java` | `listPolicies`, `getPolicy`, `createPolicy`, `updatePolicy`, `enablePolicy`, `disablePolicy` | Internal callers | Orchestrates | Success is `200` in the `ApiResponse` envelope | API documentation and callers |
| Service | `cleanup-service/src/main/java/com/skillify/cleanup/policy/RetentionPolicyService.java` | `createPolicy`, `updatePolicy`, `setEnabled` | Controller | Reads / writes | Validates before save; replace keeps an omitted `enabled` | Service tests |
| Validator | `cleanup-service/src/main/java/com/skillify/cleanup/policy/RetentionPolicyValidator.java` | `validate`, `validateOrThrow` | Service and runner | No durable state | The same rules apply on save and before each run | Seeds must still pass |
| Mapper | `cleanup-service/src/main/java/com/skillify/cleanup/policy/RetentionPolicyMapper.java` | `fromRequest`, `toDto` | Service | No durable state | Create forces dry-run; an omitted `dryRun` means true | API callers |
| Repository | `cleanup-service/src/main/java/com/skillify/cleanup/policy/RetentionPolicyRepository.java` | `create`, `update`, `replaceChildren`, `findPage` | Service | Reads / writes | A policy and its children save in one transaction | Schema changes |
| Request DTO | `cleanup-service/src/main/java/com/skillify/cleanup/api/dto/RetentionPolicyRequest.java` | `RetentionPolicyRequest` | Controller | No durable state | The validator is the only input check | API callers |
| Config | `cleanup-service/src/main/java/com/skillify/cleanup/config/CleanupProperties.java` | `effectiveBlockedTables` | Validator | No durable state | Configuration adds blocked names and removes none | Deployment settings |

#### Database

| Object / canonical source | Access and owner | Constraints, indexes, and lifecycle | Protected data or business invariant | Change impact |
| --- | --- | --- | --- | --- |
| `common/db/ddl/01_schema.sql` | Cleanup Service reads and writes the three policy tables | Unique name, limit and status checks; children cascade with the policy | Stored limits match the validator | Schema tests and a new migration |
| `common/db/ddl/02_indexes.sql` | Scheduler and child lookups | Indexes on `enabled` and child `policy_id` | Not applicable — lookup speed only | Query changes |
| `common/db/ddl/03_seed.sql` | Seeds five policies | Re-applying resets the switches | Seeds start disabled and dry-run | Schema and policy tests |
| `common/db/migration/baseline/V3__seed.sql` | Applied by Flyway | Holds the same five seeds | New changes go in `common/db/migration/cleanup-service/` | Migration checks |

#### API Endpoints and Inter-Service Contracts

| Caller | Method / event | Endpoint or contract | Owner | Authorization and input contract | Idempotency / concurrency | Success and failure semantics | Change impact |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Internal caller | `GET` | `/internal/retention-policies` | `listPolicies` | Token; `page` and `size` | Read only | `200` page of policies | API documentation |
| Internal caller | `GET` | `/internal/retention-policies/{policyId}` | `getPolicy` | Token | Read only | `200`, or `404` | API documentation |
| Internal caller | `POST` | `/internal/retention-policies` | `createPolicy` | Token; policy body | Unique name | `200`, or `400` for validation or duplicate name | API documentation |
| Internal caller | `PUT` | `/internal/retention-policies/{policyId}` | `updatePolicy` | Token; full policy body | Last write wins | `200`, `400` or `404` | API documentation |
| Internal caller | `PATCH` | `/internal/retention-policies/{policyId}/enable` | `enablePolicy` | Token | Repeatable | `200`, `400` or `404` | API documentation |
| Internal caller | `PATCH` | `/internal/retention-policies/{policyId}/disable` | `disablePolicy` | Token | Repeatable | `200`, or `404` | API documentation |

#### Configuration, Feature Flags, and External Dependencies

| Concern | Source path / key | Owner | Default and rollout boundary | Safe operational notes | Change impact |
| --- | --- | --- | --- | --- | --- |
| Internal token | `cleanup-service/src/main/resources/application.yml`, `cleanup.internal-service-token` | Cleanup Service | Empty; blank rejects every protected route | Set `CLEANUP_INTERNAL_SERVICE_TOKEN`; never log it | All callers |
| Blocked tables | `cleanup-service/src/main/resources/application.yml`, `cleanup.blocked-tables` | Cleanup Service | Built-in names plus configured names | Names are matched exactly | Validator tests |

#### Asynchronous Work and Side Effects

| Trigger / job | Owner | Durable record or outbox | Idempotency / retry / recovery | Downstream effect | Change impact |
| --- | --- | --- | --- | --- | --- |
| Not applicable — saving a policy starts no work | — | — | — | — | — |

#### Authorization, Ownership, and Protected Boundaries

| Decision point | Owner / entry point | Rule enforced | Evidence or contract | Change impact |
| --- | --- | --- | --- | --- |
| Every policy route | `InternalServiceTokenFilter` in `cleanup-service/src/main/java/com/skillify/cleanup/config/InternalServiceTokenFilter.java` | One shared token; no per-user permission or role | `InternalServiceTokenFilterTest` | Every internal caller |
| Policy tables | `cleanup_user` role | The role may read and write the three policy tables | Grant script | Grants and deployment |

#### Observability and Audit Evidence

| Signal | Owner / source | What it proves | Safe fields and exclusions | Change impact |
| --- | --- | --- | --- | --- |
| Error log | `GlobalExceptionHandler` | An unexpected error; handled `400` and `404` responses are not logged | Includes the exception message and stack | Alerting |
| Rejected token | `InternalServiceTokenFilter` | A warning for a missing or wrong token; an error if none is configured | Logs the request path, never the token | Alerting |
| Request and trace ids | `RequestCorrelationFilter` | Which request a log line belongs to | Ids only | Log format |

#### Tests and Acceptance Evidence

| Layer | Path | Coverage level and runtime | Business rule or scenario | Known gap / change impact |
| --- | --- | --- | --- | --- |
| Cleanup Service | `cleanup-service/src/test/java/com/skillify/cleanup/policy/RetentionPolicyValidatorTest.java` | Unit | Limits, blocked tables, unsafe names, step order | Table existence is not checked |
| Cleanup Service | `cleanup-service/src/test/java/com/skillify/cleanup/policy/RetentionPolicyMapperTest.java` | Unit | Create is forced to dry-run | Omitted conditions are not tested |
| Cleanup Service | `cleanup-service/src/test/java/com/skillify/cleanup/policy/RetentionPolicyServiceTest.java` | Unit with mocks | Enable revalidates; replace keeps the switch | Duplicate name is not tested |
| Database | `cleanup-service/src/test/java/com/skillify/cleanup/db/RetentionSchemaTest.java` | PostgreSQL container; skipped without Docker | Tables, indexes and seeded policies | Loads the canonical DDL, not the migrations |

#### Change Impact and Documentation Updates

| Change type or companion record | Update required? | Authoritative destination | What to refresh or verify |
| --- | --- | --- | --- |
| Feature or sub-feature behavior | Yes | `common/docs/features/data-retention-scheduler/` and `common/docs/features/README.md` | Rules, defaults and status |
| Public/internal endpoint, controller, or proxy | Yes | `common/docs/features/controller-consolidation.md` and `common/docs/api/README.md` | Routes and contract |
| Async flow, retry, callback, or ownership | Not applicable — saving starts no work | Not applicable — no flow | Not applicable — no flow |
| Schema, index, retention, or versioning | Yes | `common/docs/database/schema.md`, `common/db/ddl/` and `common/db/migration/cleanup-service/` | Constraints and seeds |
| Requirement, rollout, or known drift | Yes | `common/docs/software-requirements-specification.md` and `common/docs/implementation-gap-and-drift-tracker.md` | Scope and open gaps |
| Architecture decision or operational procedure | Yes | `common/docs/adr/` or `common/docs/runbooks/` | Decisions and operator steps |

### Technical Data Flow

```text
Internal API call
  -> InternalServiceTokenFilter
  -> InternalRetentionPolicyController
  -> RetentionPolicyService (RetentionPolicyMapper, RetentionPolicyValidator)
  -> RetentionPolicyRepository
  -> retention_policy, retention_policy_condition, retention_policy_step
```

### Tests and Acceptance Evidence

| Scenario or acceptance signal | Expected result | Evidence |
| --- | --- | --- |
| Create asks for live deletion | Saved as dry-run | `cleanup-service/src/test/java/com/skillify/cleanup/policy/RetentionPolicyMapperTest.java` |
| Blocked or unsafe names, bad limits or step order | Rejected | `cleanup-service/src/test/java/com/skillify/cleanup/policy/RetentionPolicyValidatorTest.java` |
| Replace omits `enabled` | Current switch is kept | `cleanup-service/src/test/java/com/skillify/cleanup/policy/RetentionPolicyServiceTest.java` |
| Fresh database | Seeded policies are disabled and dry-run | `cleanup-service/src/test/java/com/skillify/cleanup/db/RetentionSchemaTest.java` |

**Not proven yet:** create, replace, enable and disable over HTTP, duplicate names and error responses.

### Related Docs

- [Parent feature](README.md)
- [Master Feature Index](../README.md)
- [Cleanup Execution](cleanup-execution.md)
- [API documentation](../../api/README.md#data-retention-scheduler-apis)
- [Database documentation](../../database/schema.md)

### AI Agent Notes

- A replace is a full definition. Send every condition and step, and `dryRun`, each time.
- A new target table needs a policy, a grant and, where row security is enforced, a row security policy.
