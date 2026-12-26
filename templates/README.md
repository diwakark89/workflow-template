# Templates

This folder is the canonical template index. See the repository root [README.md](../README.md) for how these
documentation templates fit alongside the coding-agent workflow.

## Current Template Sources

- Feature templates:
  - [features/feature-readme-template.md](features/feature-readme-template.md) — Parent business-feature overview, actors, capabilities, rules, and routing links.
  - [features/sub-feature-template.md](features/sub-feature-template.md) — Focused workflow or behavior slice under a parent feature.
  - [features/code-touch-map-template.md](features/code-touch-map-template.md) — Implementation-backed change-routing map listing concrete paths, entry points, and invariants.
  - [features/cross-component-flow-template.md](features/cross-component-flow-template.md) — End-to-end flow documentation across component, process, or durable-state boundaries.

## Notes

- Use business-feature documentation structure for all new feature docs.
- Do not use legacy component-level feature folders for new docs.
- No ADR template is currently included in this repository.
