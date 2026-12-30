# Architecture

<!--
Delete this comment in the finished document. Rules: templates/README.md (or the repo's copy of it)
- The system as deployed or runnable today. Reasons for choices belong in decision records.
-->

<Two short paragraphs: what the system does and how it is divided.>

## Components

| Component | Technology | Responsibility | Path |
| --- | --- | --- | --- |
| <name> | <framework and version> | <what it owns> | `<component-dir>/` |

## How a request flows

```text
<person or job>
  -> <entry point>
  -> <service>
  -> <data store or external service>
```

## Data stores and external services

| Service | Used for | Used by |
| --- | --- | --- |
| <database, cache, queue or provider> | <purpose> | <components> |

## Rules that must not change

| Rule | Enforced by |
| --- | --- |
| <invariant or ownership boundary> | `<path>` |

## Related documents

- <component guides, decision records and data flows>
