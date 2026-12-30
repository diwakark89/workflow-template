# <Feature name>: <workflow name>

<!--
Delete this comment in the finished document. Rules: templates/README.md (or the repo's copy of it)
- One workflow or behavior slice. Do not repeat the parent README.
- Describe how it works today. No history, phase numbers or plan codes.
- When code is removed, delete what describes it.
- About 300 lines at most. Table cells: two sentences, about 25 words.
- Write from the code. Before "Turned on by", search for flags, visibility constants and plan limits.
- Delete an optional section rather than fill it with filler.
-->

## Human Orientation

### Overview

<One or two short paragraphs: who uses this, which problem or step it covers, what happens today and what comes out of it.>

### Snapshot

| Field | Summary |
| --- | --- |
| Parent | [<Feature name>](README.md) |
| Status | `LIVE` / `LOCAL_ONLY` / `FUTURE` / `IDEA`: <short reason> |
| Used by | <actors> |
| Starts when | <action, route, job or event> |
| Ends with | <visible or saved result> |
| Turned on by | <flags, or "always on"> |

### What the person sees

- <observable behavior>
- <observable behavior>

### Scope

**In scope:** <behavior this workflow owns>

**Out of scope:** <neighbouring behavior, with the document that owns it>

### Journey

1. <trigger>
2. <check>
3. <main action>
4. <result saved>
5. <what comes next>

### Known gaps

- <limitation, or "None known">

### Later

<!-- Optional. -->

- `FUTURE`: <planned, not built>

## Engineering Reference

### Business rules

- <authorization, validation, lifecycle, timing, ordering or idempotency rule, in plain words>

### When things go wrong

| Situation | What happens |
| --- | --- |
| <error, conflict, timeout, retry or partial failure> | <what the person sees and what stays safe> |

### How data moves

<!-- Optional. Delete when the parent's diagram already covers this workflow. -->

```text
<trigger>
  -> <entry point>
  -> <service>
  -> <database or external service>
  -> <result>
```

### APIs

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/v1/...` | <purpose> |

### Data

| Table or catalog | Holds |
| --- | --- |
| `<schema.table>` | <what it stores or protects> |

### Code Touch Map

| Area | Path | Key symbol | Watch out for |
| --- | --- | --- | --- |
| <Page, component, hook, API client> | `<frontend-dir>/src/...` | `<symbol>` | <invariant> |
| <Controller, service, repository> | `<backend-dir>/src/...` | `<symbol>` | <invariant> |
| <Migration> | `<migrations-dir>/...` | `<schema object>` | <invariant> |
| <Tests> | `<test path>` | `<test name>` | <what it proves> |

### Flags and configuration

| Key | Default | Effect |
| --- | --- | --- |
| `<FLAG_NAME>` | off | <what it turns on> |

### Tests

| Behavior proven | Test | Level |
| --- | --- | --- |
| <rule or scenario> | `<path>` | unit / container / browser / real provider |

**Not proven yet:** <gap, or "None known">

### Related documents

- [Parent feature](README.md)
- <ADR, runbook, query catalog, adjacent sub-feature>

### Notes for agents

<!-- Optional. -->

- <a trap, a protected path or an order of reading specific to this workflow>
