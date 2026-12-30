# Documentation update rules

<!--
Delete this comment in the finished document. Rules: templates/README.md (or the repo's copy of it)
- Save beside the documentation and point the project's agent instructions at it.
- Keep only the rows whose destination exists in this project.
-->

A change is not finished until the documents it affects are true again.

| When this changes | Update |
| --- | --- |
| What people see or can do | The feature and sub-feature documents, and the feature index |
| An endpoint, request, response or error | The API contract and the feature documents that list it |
| A table, index, constraint or retention rule | The database document |
| A sequence, retry, callback or background job | The data flow document |
| A role, permission, plan, limit or setting baseline | The operational reference |
| How to deploy, operate or recover | The runbook |
| A lasting architecture choice | A new decision record; accepted records are not rewritten |
| What a component owns, or where its code lives | The component guide and architecture |
| Setup or test commands | Local development and testing strategy |
| Work left unfinished, or drift you found | The gap and drift tracker |

## How to update

- Rewrite the sentence or row that changed. Delete what describes removed code.
- One change often affects several rows above.
- Name the documents you changed when you report the work.

## Check before finishing

```powershell
python -B <tools-dir>/check_docs.py <docs-root>
```

The checker finds broken paths and links. Read each changed claim against the code yourself.
