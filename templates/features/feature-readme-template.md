# <Feature name in plain words>

<!--
Delete this comment in the finished document. Rules: templates/README.md (or the repo's copy of it)
- Describe how the feature works today. No history, phase numbers or plan codes.
- When code is removed, delete what describes it.
- About 250 lines at most. Table cells: two sentences, about 25 words.
- Replace every placeholder. Delete an optional section rather than fill it with filler.
- Write from the code. Before "Turned on by", search for flags, visibility constants and plan limits.
-->

## Human Orientation

### Overview

<Paragraph 1: what this capability is, who it is for and what problem it solves.>

<Paragraph 2: what those people can do today, and what they get out of it.>

<Paragraph 3, only if needed: the one limit a reader must know first, such as "local only".>

### Feature Snapshot

| Field | Summary |
| --- | --- |
| Status | `LIVE` / `LOCAL_ONLY` / `FUTURE` / `IDEA`: <short reason> |
| Used by | <actors> |
| Value | <the practical outcome> |
| Where it starts | <screens, routes or jobs> |
| Turned on by | <flags, or "always on"> |
| Never does | <the most important boundary or invariant> |

### What people can do today

<Grouped by actor. Observable behavior only: what they see, do and receive.>

- **<Actor>**, who wants <goal>: <what they can do>
- **<Actor>**, who wants <goal>: <what they can do>

### Scope

**In scope:** <short list>

**Out of scope:** <short list, with where it lives instead>

### Capability Map

| Capability | Document | What it does | Status |
| --- | --- | --- | --- |
| <name> | [<document title>](<sub-feature>.md) | <business purpose> | `LOCAL_ONLY` |

### The normal journey

1. <The person starts.>
2. <The system checks what it must.>
3. <The person or system does the main work.>
4. <The result is saved.>
5. <The person sees the outcome.>

### Current status

**Works today**

- <verified behavior>

**Known gaps**

- <limitation or missing piece, or "None known">

**Later**

- `FUTURE`: <planned, not built>

## Engineering Reference

### Components

<List only the components this feature uses.>

| Component | Role |
| --- | --- |
| <Frontend / client> | <role> |
| <Backend / API service> | <role> |
| <Worker / background service> | <role> |
| <Database> | <role> |
| External services | <auth, storage, email, payment or AI provider> |

### How data moves

```text
<person or job>
  -> <page or route>
  -> <API>
  -> <service>
  -> <database or external service>
  -> <result>
```

### Shared business rules

- <rule that more than one sub-feature depends on>

### When things go wrong

| Situation | What happens |
| --- | --- |
| <not signed in, not allowed, dependency down, empty state, retry> | <what the person sees and what stays safe> |

### Code Touch Map

<Entry points only. Detail belongs in the sub-feature maps. See code-touch-map-template.md.>

| Area | Path | Key symbol | Watch out for |
| --- | --- | --- | --- |
| <Frontend / client> | `<frontend-dir>/src/...` | `<symbol>` | <invariant> |
| <Backend / service> | `<backend-dir>/src/...` | `<symbol>` | <invariant> |

<!--
APIs, Data and Tests: keep these three only when the feature has no sub-feature documents.
Otherwise delete them; the sub-feature documents own that detail.
-->

### APIs

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `<METHOD>` | `/api/...` | <purpose> |

### Data

| Table or catalog | Holds |
| --- | --- |
| `<schema.table>` | <what it stores or protects> |

### Tests

| Behavior proven | Test | Level |
| --- | --- | --- |
| <rule or scenario> | `<test path>` | unit / container / browser / real provider |

**Not proven yet:** <gap, or "None known">

### Related documents

- [Feature index](../README.md)
- <ADR, runbook, query catalog, architecture section: only the useful ones>

### Notes for agents

- <Only what is specific to this feature: a trap, a protected path, an order of reading. Delete if empty.>
