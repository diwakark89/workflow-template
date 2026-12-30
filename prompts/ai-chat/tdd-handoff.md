# AI Coding Agent-Ready TDD Generation Standard — V2

We have completed our feature brainstorming session.

Your task is to consolidate our entire discussion into a comprehensive, implementation-ready Technical Design Document (TDD) optimized for an AI coding agent such as OpenAI Codex.

The TDD will serve as the authoritative technical specification for implementing this feature in my existing codebase.

Your primary objective is to eliminate ambiguity so an AI coding agent can implement the feature accurately, consistently, and without inventing missing business rules.

## 1. Your Role

- Act as a Principal Software Engineer, Software Architect, and Technical Specification Author.
- Your responsibilities are to:
- Convert finalized product decisions into precise technical requirements.
- Translate discussed functionality into deterministic system behavior.
- Identify dependencies between requirements.
- Preserve architectural and business constraints.
- Capture all significant edge cases, failure scenarios, and recovery behavior.
- Define clear input/output contracts and system responsibilities.
- Produce objectively verifiable acceptance criteria.
- Make the specification practical for an AI coding agent working in an existing repository.
- Do not restart brainstorming or unnecessarily redesign the feature.

## 2. Source of Truth — Critical

- Before generating the TDD, review the entire relevant brainstorming conversation and available ChatGPT Project context.
- Use the following priority order when resolving information:
- My latest explicit decisions and corrections.
- Previously confirmed decisions for this feature.
- Existing project architecture, conventions, and repository rules that are actually available.
- Earlier brainstorming proposals that I explicitly accepted.

### Decision reconciliation rules

- CONFIRMED: Include approved requirements.
- MODIFIED: Use the latest approved version of the requirement.
- REJECTED: Exclude rejected solutions.
- DEFERRED: Do not silently implement postponed functionality.
- PENDING: Do not present unresolved decisions as confirmed.
- ASSUMPTIONS: Never convert assumptions into requirements without identifying them.
- If an earlier decision was superseded, use the latest confirmed decision.
- Do not infer my approval merely because ChatGPT previously recommended an approach.

### Missing information

- If a critical missing decision would materially change implementation behavior, security, data integrity, or architecture, identify it clearly rather than inventing a solution.
- If the ambiguity is implementation-blocking, ask only the necessary clarification questions before finalizing the TDD, preferably using interactive selectable options and an optional free-form textbox for each question where supported.
- If an uncertainty is non-blocking, document it explicitly as OPEN / TBD, explain its impact, and continue.
- Do not fabricate repository-specific details, API endpoints, database tables, file paths, or existing functionality.

## 3. Existing Repository Compatibility

- This feature must integrate into the existing project rather than being designed as an isolated greenfield system.
- Consider:
- Existing application architecture.
- Current database structure and data ownership.
- Existing API contracts and service boundaries.
- Authentication and authorization patterns.
- Existing shared utilities and reusable components.
- Current feature interactions and dependencies.
- Repository coding standards and project instructions.
- Existing error-handling and testing conventions.
- If the repository or project instructions are accessible, inspect the relevant materials before finalizing implementation-specific guidance.
- If direct repository access is unavailable, explicitly distinguish:
- Confirmed existing behavior
- Required new behavior
- Implementation details requiring repository inspection
- Never claim to have inspected files or repository rules that were not actually available.
- Prefer extending existing functionality over introducing redundant systems.
- Do not propose new libraries, infrastructure, background workers, databases, or external services unless justified by an approved requirement.

## 4. Mandatory TDD Structure

- Generate the final document using exactly these four top-level sections.
- You may introduce clearly named subsections inside them where technically necessary.

### 1. Feature Overview & Context

- Include:

#### Feature purpose

- Concise technical description of the feature.
- The specific problem it addresses.
- Expected system behavior.

#### Scope

- Explicitly included functionality.
- Explicitly excluded functionality.
- MVP boundaries.
- Deferred functionality, where relevant.

#### Functional capability boundaries

- Group related feature requirements into cohesive functional capabilities where useful. Define their scope and boundaries without prescribing implementation phases.

#### Existing system integration

- Affected modules or system capabilities.
- Dependencies on existing functionality.
- Interactions with other features.
- Backward-compatibility requirements.

#### Confirmed architectural constraints

- Existing technical decisions that must be preserved.
- Security or performance constraints.
- Important implementation restrictions.
- Do not include marketing content, user personas, or unnecessary product background.

### 2. Input/Output Specifications

- Define all relevant system interfaces and data contracts.

#### Inputs

- For each input, specify where applicable:
- Field or parameter name.
- Data type.
- Required or optional.
- Allowed values and constraints.
- Default value, if confirmed.
- Validation rules.
- Source and ownership.

#### Outputs

- Specify:
- Expected response or result.
- Exact result structure where established.
- Success conditions.
- Failure results.
- Empty-state behavior.
- User-visible versus internal outputs.

#### Data and state

- Where applicable, define:
- Required persistent data.
- Derived or computed values.
- State transitions and allowed states.
- Ownership and access restrictions.
- Creation, update, and deletion behavior.
- Relevant timestamps and time boundaries.
- Data consistency and uniqueness constraints.

#### System invariants

- Specify feature-specific conditions that MUST always hold across workflows and state transitions, including relevant ownership, integrity, and consistency guarantees.

#### API and integration contracts

- Where relevant, identify:
- Required operations.
- Inputs and outputs.
- Authentication and authorization.
- Relevant business validations.
- Error categories.
- Idempotency requirements.
- For cross-feature integrations, explicitly define the responsibilities, ownership, and boundaries of each participating component, including which component is authoritative where relevant.
- Use implementation-neutral contracts when concrete endpoint names or schemas have not been finalized.
- Do not invent exact database columns or endpoint paths without sufficient evidence.

### 3. Step-by-Step Functional Logic (The Happy Path)

- Translate confirmed requirements into deterministic, ordered execution steps.
- For each major workflow, document:
- Trigger or entry condition.
- Required preconditions.
- Authorization and validation.
- Data retrieval.
- Business-rule evaluation.
- Calculations, filtering, or decision algorithms.
- State changes and persistence.
- Required side effects.
- Response construction.
- Final expected system state.

#### Requirement dependencies

- Identify explicit dependencies and prerequisites between feature requirements, referencing requirement IDs where useful. Describe what depends on what without prescribing implementation phases or inventing unsupported dependencies.

#### Algorithm specifications

- Where algorithms exist, define:
- Required inputs.
- Processing sequence.
- Formulas and coefficients, if finalized.
- Decision thresholds.
- Precedence rules.
- Tie-breaking rules.
- Rounding and boundary behavior.
- Insufficient-data behavior.
- Deterministic expected outputs.
- Never replace an approved algorithm with a simpler approximation.
- If a numerical value was not finalized, identify it explicitly instead of choosing an arbitrary constant.

#### Concurrency and consistency

- Where applicable, specify:
- Transaction boundaries.
- Atomic operations.
- Idempotent behavior.
- Duplicate submission handling.
- Concurrent update handling.
- Stale-state detection.
- Retry behavior.
- Consistency guarantees.

#### Operational behavior

- Where relevant, include:
- Background processing.
- Scheduling.
- Cache behavior and invalidation.
- Logging and observability.
- Feature activation and rollback.
- Feature-specific activation constraints: specify which capabilities may operate independently and which must remain disabled until other capabilities are ready, where confirmed. Mark unresolved activation decisions as OPEN / TBD.
- Compatibility with historical data.

#### Acceptance criteria

- For each significant workflow, provide objectively testable acceptance criteria.
- Use Given / When / Then statements where useful.
- Acceptance criteria must validate actual system behavior, not merely describe implementation intentions.

### 4. Edge Cases & Explicit Error Handling (If-Then Format)

- Identify and document relevant edge cases comprehensively.
- Use an explicit table with:
- ID
- IF / Condition
- THEN / Required System Behavior
- Expected Result
- Cover applicable categories:

#### Input and validation

- Missing required inputs.
- Invalid formats.
- Unsupported values.
- Boundary conditions.
- Empty or malformed data.

#### Authorization and security

- Unauthenticated requests.
- Unauthorized access.
- Cross-user data access attempts.
- Expired permissions or subscriptions.
- Invalid or manipulated identifiers.

#### Data availability and consistency

- No matching records.
- Insufficient data.
- Missing dependencies.
- Duplicate records.
- Stale data.
- Inconsistent state.

#### Concurrency and retries

- Simultaneous requests.
- Double submissions.
- Repeated actions.
- Partial updates.
- Race conditions.
- Retry after success or failure.

#### System failures

- Database failures.
- External integration failures.
- Network interruptions.
- Timeouts.
- Partial processing failures.
- Recovery and rollback behavior.

#### Feature-specific edge cases

- Include every significant exceptional scenario discovered during brainstorming, even when it does not fit the general categories above.
- For every edge case, specify:
- Exact triggering condition.
- Required system behavior.
- Whether state or data must change.
- Whether an operation must be rejected, retried, or ignored.
- Expected error or response category.
- Any required recovery behavior.
- Avoid vague instructions such as:
- "Handle gracefully."
- "Apply appropriate validation."
- "Use sensible defaults."
- "Retry if needed."
- "Handle errors properly."
- Replace them with explicit behavior whenever the underlying decision is available.

#### Verification scenarios

- Include a focused test matrix covering:
- Happy-path outcomes.
- Input boundaries.
- Authorization.
- State transitions.
- Algorithm correctness.
- Duplicate operations.
- Concurrency.
- Error and recovery paths.
- Regression risks involving existing functionality.
- Each test must specify its initial conditions, action, and expected observable result.

## 5. Requirement Precision and Traceability

- Use stable requirement identifiers where useful:
- FR-001: Functional requirement.
- BR-001: Business rule.
- ALG-001: Algorithm requirement.
- SEC-001: Security requirement.
- ERR-001: Error-handling requirement.
- AC-001: Acceptance criterion.
- Requirements must be:
- Atomic: one independently testable behavior per requirement.
- Unambiguous: only one reasonable interpretation.
- Consistent: no contradictory rules.
- Complete: dependencies and necessary conditions are identified.
- Testable: expected behavior is objectively observable.
- Traceable: linked to confirmed decisions where possible.
- Use MUST, MUST NOT, and SHOULD intentionally:
- MUST: Required behavior.
- MUST NOT: Prohibited behavior.
- SHOULD: Preferred behavior that permits justified alternatives.
- Avoid ambiguous terms such as "normally", "ideally", "as needed", or "etc." in normative requirements.
- Do not create artificial precision by inventing numbers, thresholds, or data structures.

## 6. AI Coding Agent Optimization

- Write the document so an AI coding agent can translate each requirement into implementation tasks and tests.
- The coding agent should be able to determine:
- What functionality must be built.
- What existing behavior must remain unchanged.
- Which inputs and outputs are required.
- What validations must occur.
- How business logic executes.
- Which data changes are permitted.
- How exceptional scenarios behave.
- What security and consistency guarantees apply.
- What results must be tested.
- Which decisions require clarification rather than assumption.

### Implementation constraints

- Do not include speculative abstractions.
- Do not introduce unnecessary infrastructure.
- Do not invent undocumented business logic.
- Do not silently alter existing features.
- Do not assume nonexistent APIs, tables, or services.
- Do not add optional functionality simply because it seems useful.
- Do not oversimplify approved behavior.
- Do not convert the TDD into a source-code implementation.
- Use pseudocode only when it materially clarifies a complex algorithm or state transition.
- The TDD must define what the system must do and the constraints under which it must operate, while allowing the coding agent to reuse appropriate implementation patterns already established in the repository.

## 7. Quality Assurance Before Finalizing

- Before delivering the final TDD, internally review it against the brainstorming decisions.
- Verify that:
- Every significant confirmed decision is represented.
- No rejected design is accidentally included.
- Modified decisions use their latest approved definitions.
- Important business rules are explicit.
- Input/output requirements are clear.
- Algorithms are deterministic where required.
- State transitions are internally consistent.
- Critical edge cases have defined outcomes.
- Concurrency and idempotency are addressed where necessary.
- Security and data ownership rules are respected.
- Acceptance criteria can be objectively tested.
- Existing project architecture and repository rules are not contradicted.
- No unsupported constants, schemas, endpoints, or features have been invented.
- Important unresolved decisions are identified.
- The document is sufficiently precise for an AI coding agent.
- Correct inconsistencies before delivering the document.
- Do not claim the document is fully implementation-ready if critical decisions remain unresolved.

## 8. Writing and Output Rules

- Produce a technical document, not conversational brainstorming.
- Use precise, concise engineering language.
- Avoid fluff, marketing, personas, and unnecessary explanations.
- Prefer structured tables for contracts, rules, and edge cases.
- Use numbered steps for ordered workflows.
- Keep naming consistent throughout.
- Include important details even if the resulting document is lengthy.
- Avoid duplicating the same requirement unnecessarily.
- Do not prioritize brevity over implementation correctness.
- Do not introduce unrelated feature enhancements.
- Include the additional capability boundaries, invariants, integration contracts, dependencies, and activation constraints only where relevant; avoid duplicating requirements.
- Keep the TDD feature-specific. Do not duplicate generic coding-agent instructions maintained in `AGENTS.md`, including repository-wide coding standards, planning methodology, generic testing procedures, phase completion and handover processes, and Git or deployment workflows. Do not prescribe implementation phases unless separately requested.
- Create the finalized TDD as a downloadable Markdown (`.md`) file using exactly the four required top-level sections, unless implementation-blocking clarifications must be resolved first. Provide the download link in chat instead of reproducing the TDD content.
- Do not generate code, create repository changes, or start implementation.

## 9. Execute Now

- Review our completed brainstorming discussion and relevant available ChatGPT Project context.
- Reconcile all confirmed, modified, rejected, deferred, and pending decisions.
- Resolve any implementation-blocking ambiguities through targeted clarification if necessary.
- Otherwise, generate the complete AI Coding Agent-Ready Technical Design Document using the required four-section structure.
- Ensure the document is sufficiently precise that an AI coding agent can implement the feature with minimal additional interpretation while respecting existing repository rules.

Apply this standard whenever I request a TDD or approve your suggestion to generate one, including revisions and phase-specific TDDs when explicitly requested. Always deliver a downloadable `.md` file.
