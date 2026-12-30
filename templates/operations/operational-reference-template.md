# <Operational area> reference

<!--
Delete this comment in the finished document. Rules: templates/README.md (or the repo's copy of it)
Use this for a committed configuration baseline: settings, catalogs, permissions, routing and
who may change them.

Not for feature behavior (features/), procedures (operational-runbook-template.md) or the reason
for a design (adr/).

- Describe the committed baseline only. Live values belong to the system that holds them.
- Never include secrets, credentials, personal data, prompts or request bodies.
-->

<One or two sentences: what this reference covers and who needs it.>

| Field | Value |
| --- | --- |
| Owner | <team, component or role> |
| Source of truth | `<repository path>` |
| Related | <feature document and runbook links> |

## Scope

**In scope:** <settings or catalogs covered>

**Out of scope:** <neighbouring items, with where they live>

## Baseline

| Item | Default | Changed by | Source | Effect |
| --- | --- | --- | --- | --- |
| <setting or entry> | <committed value> | <migration, admin screen or environment> | `<path>` | <what it does> |

## Authorization, dependencies and impact

| Field | Value |
| --- | --- |
| Who may change it | <role or permission, and where it is enforced> |
| Depends on | <services, settings or data this baseline needs> |
| Blast radius | <who and what a wrong value affects> |
| Audit evidence | <where a change is recorded, without sensitive values> |

## Environment differences

| Setting | Local | Deployed | Where to read the live value |
| --- | --- | --- | --- |
| <name> | <value or rule> | <value or rule> | <dashboard, database or command> |

## Changing it safely

- <What to check first.>
- <Who must authorize it.>
- <How to confirm the change, and how to undo it.>

## Related documents

- <runbook, ADR, feature and query catalog links>

## Notes for agents

<!-- Optional. -->

- <what not to infer from this baseline, or which paths are protected>
