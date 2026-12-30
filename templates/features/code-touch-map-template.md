# Code Touch Map template

A Code Touch Map tells the next person which files to open first. It is not a file inventory.

## Rules

- Four columns: `Area`, `Path`, `Key symbol`, `Watch out for`. In a sub-feature, add `Called by` and `Reads or writes`
  when a change has to be traced through several callers or touches shared data.
- List the entry point of each layer the change passes through, usually 5 to 15 rows.
- List only the components that are involved. No "Not applicable" rows.
- Paths are repository-relative, written in full, and must exist. Name a symbol, not only a folder, when there is one.
- "Key symbol" holds identifiers from that file, each in backticks, so the checker can verify them. Use plain words otherwise.
- Every screen and route in the feature's own folders has a row, even when another document owns its behavior.
- "Watch out for" is the rule a change must not break, in a few words.
- When code moves, edit the row. When it is removed, delete the row. Do not add a new section for each change.
- Catalogs, ADRs and runbooks are linked under "Related documents", not copied into the map.

## Code Touch Map

| Area | Path | Key symbol | Watch out for |
| --- | --- | --- | --- |
| Page / screen | `<frontend-dir>/src/...` | `<page export>` | <auth or render rule> |
| Component | `<frontend-dir>/src/...` | `<component>` | <UI or accessibility rule> |
| Hook / state | `<frontend-dir>/src/...` | `<hook>` | <cache or concurrency rule> |
| API client | `<frontend-dir>/src/...` | `<function>` | <contract or error handling> |
| Route handler | `<frontend-dir>/src/...` | `<GET/POST>` | <secret or rate limit rule> |
| Controller / handler | `<backend-dir>/src/...` | `<method>` | <authorization> |
| Service / domain | `<backend-dir>/src/...` | `<method>` | <transaction or ownership rule> |
| Migration / schema | `<migrations-dir>/...` | `<schema object>` | <constraint or lifecycle> |
| Worker / job | `<worker-dir>/src/...` | `<function>` | <contract or logging rule> |
| Test | `<test path>` | `<test name>` | <what it proves> |
