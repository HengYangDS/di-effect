# Delta for runtime-readiness

---

## ADDED Requirements

### Requirement: Whole-Repo Runtime Semantics Use DI-Effect Grammar

New terminal runtime semantics MUST lower through the repository DI-Effect execution grammar instead
of preserving command-local, runner-local, policy-local, adapter-local, or package-local execution
dialects. The grammar is declaration, normalized artifact or typed contract, typed IR,
`EffectProgram`, injected handler environment, `Result`, event publication, evidence bundle, and
Chronicle fact.

#### Scenario: terminal runtime surfaces keep parser and semantics separate

- GIVEN maintainers add or migrate a CLI command, MCP tool, policy gate, proof runner, governance
  runtime, adapter call, or capability execution surface
- WHEN the surface owns semantic decisions rather than pure presentation or provider translation
- THEN the semantic behavior MUST be represented as a pure function, `Computation`, or
  `EffectProgram` that returns `Result`
- AND parser shells, projection shells, and provider adapters MUST NOT own subject meaning,
  transition semantics, policy authority, or Chronicle facts

#### Scenario: event and clock services are injected runtime capabilities

- GIVEN a terminal runtime path emits lifecycle events, evidence refs, stream descriptors,
  OpenLineage or OTel projections, or Chronicle candidate facts
- WHEN the path needs time or event publication
- THEN it MUST use an injected clock and event bus or a documented bridge over the core event
  envelope and hook surfaces
- AND raw local time, ad hoc log lines, or provider event streams MUST NOT become semantic authority
  or Chronicle truth

#### Scenario: existing imperative surfaces migrate by subject and deletion target

- GIVEN an existing command, runner, policy, adapter, or capability package still uses imperative
  local sequencing
- WHEN maintainers migrate it toward terminal style
- THEN the migration MUST name the subject owner, target DI-Effect owner, contract or IR authority,
  event and clock binding, proof closure, and local mechanism deletion target
- AND broad mechanical rewrites without subject ownership and proof closure MUST NOT be treated as
  terminal convergence
