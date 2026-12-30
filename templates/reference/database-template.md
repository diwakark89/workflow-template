# <Data area> data

<!--
Delete this comment in the finished document. Rules: templates/README.md (or the repo's copy of it)
- Describe the schema as committed. Take keys and constraints from schema or migration files, not from code models.
- Link to the schema instead of copying column lists.
-->

<Two sentences: what this data records and why it matters.>

| Field | Value |
| --- | --- |
| Source of truth | `<schema or migration path>` |
| Owning component | <component that writes it> |

## Tables

| Table | Holds | Written by | Read by |
| --- | --- | --- | --- |
| `<schema.table>` | <what one row means> | <component> | <components> |

## Keys and constraints

| Object | Rule it enforces |
| --- | --- |
| `<constraint or unique index>` | <rule in plain words> |

## Access paths

| Query or job | Served by |
| --- | --- |
| <what is looked up> | `<index>` |

## Lifecycle

- <how rows are created, changed, removed and retained>

## Changing the schema

- <migration steps, order of deployment and how to roll back>

## Tests

| Behavior proven | Test |
| --- | --- |
| <constraint or query rule> | `<test path>` |

## Related documents

- <feature, API and runbook links>
