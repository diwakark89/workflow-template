# <Caller> to <provider> API

<!--
Delete this comment in the finished document. Rules: templates/README.md (or the repo's copy of it)
- One document per caller and provider pair, or per resource family.
- Take methods, paths, status codes and error codes from handlers and error mapping, not from names.
- Never include real tokens, personal data or captured request bodies.
-->

<Two sentences: which calls this covers and what they are for.>

| Field | Value |
| --- | --- |
| Provider | <component that owns the contract> |
| Consumers | <components or clients> |
| Base path | `<base path>` |
| Authentication | <scheme and where it is enforced> |
| Versioning | <how a breaking change is introduced> |

## Endpoints

| Method | Endpoint | Purpose | Who may call it |
| --- | --- | --- | --- |
| `<METHOD>` | `<path>` | <purpose> | <role or "any signed-in user"> |

## <Operation in plain words>

**Request:** <parameters and body fields, with required, limits and defaults>

**Response:** <status and fields>

| Status | Error code | When |
| --- | --- | --- |
| <status> | `<error code>` | <condition> |

**Repeat and concurrency:** <what a retry or a second caller gets>

## Compatibility rules

- <what may be added freely and what needs a new version>

## Tests

| Behavior proven | Test |
| --- | --- |
| <contract rule> | `<test path>` |

## Related documents

- <feature, data flow and database links>
