# <Job the operator does>

<!--
One runbook per job an operator does, such as running a service locally or recovering access.
Name the file for that job, never for a phase. Update the existing runbook in place.

- Write what to do today. No phase history, dates, commit hashes, plan codes or test receipts.
- Check every command, flag and function against the code.
- Remove a step when the code behind it is removed. Say what has not been verified.
- Put each command in a fenced block. State the target it changes.
- Never include secrets, credentials, personal data or request bodies.
- A setting that changes no step belongs in the operational reference, not here.
- Delete any optional section that does not apply.
-->

<One or two sentences: what this runbook lets you do, and what it does not do.>

Related: <links to the closest runbooks and the feature document>.

## Purpose, trigger and ownership

| Field | Value |
| --- | --- |
| Trigger | <change, alert, symptom or scheduled activity> |
| Owner | <role, team or component> |
| Required access | <permission or environment access> |
| Governing references | <feature, ADR or reference links> |

<What has not been verified, such as real providers, devices or deployment.>

## Preconditions and safety checks

- <Environment and authorization to confirm.>
- <Backup or safe fallback before a change.>
- <Condition that means stop and escalate.>

## Flags and keys

<!-- Optional. -->

| Key | Component | Meaning |
| --- | --- | --- |
| <name> | <component> | <effect and default> |

## Procedure

### A. <Task>

1. <One precise action.>
2. <Check to make before the next step.>

```powershell
<command>
```

## Verification

| Check | Expected result |
| --- | --- |
| <command, route, log or query> | <what you should see> |

## Rollback or recovery

1. <Safe reversal, and what it keeps.>
2. <Check that the safe state is restored.>

## Troubleshooting

| Symptom | Action |
| --- | --- |
| <error code or behavior> | <read-only check or fix, and when to escalate> |

## Related documents

- <query catalog, ADR, feature and runbook links>
