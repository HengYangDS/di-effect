# Proposal: Whole-Repo DI-Effect Kernel Convergence

---

## Why

BP-034 states that terminal work should use the DI-Effect implementation grammar, and ADR-041 states
that packages are derived shells below the kernel skeleton. The current authority surfaces still
leave two gaps:

1. the rule is not explicit enough that all repository execution semantics must lower through
   `Result`, `Effect`, `Computation`, injected handler environments, evidence, and Chronicle; and
1. package placement rules do not yet say that physical package moves are derived from that runtime
   grammar rather than from technology families, CLI convenience, or historical directory shape.

Without this change, `tooling`, `cli`, policy checks, governance runtimes, adapters, and capability
packages can continue to converge locally while preserving multiple execution dialects.

---

## What Changes

In scope:

- Clarify BP-034 with a whole-repo DI-Effect kernel convergence law.
- Clarify package placement rules so physical packages serve the kernel grammar.
- Add runtime-readiness requirements for DI-Effect execution grammar, event bus, and clock
  discipline.
- Add package-isolation requirements for logical and physical package topology convergence.

Out of scope:

- No bulk package move.
- No provider or framework activation.
- No immediate rewrite of every existing command, runner, adapter, policy check, or package.
- No claim that current packages already satisfy the terminal execution grammar everywhere.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=runtime-di-effect-execution-grammar; reuse=extend; change=make
  DI-Effect execution grammar, EventBus, and Clock discipline mandatory for new terminal runtime
  semantics; facet:lifecycle=authoring,validation,runtime; facet:surface=docs,schema;
  facet:authority=repo-local; facet:consumer=agent,human,hybrid
- `package-isolation`: subject=package-topology-kernel-grammar; reuse=extend; change=bind logical
  and physical package topology to kernel grammar rather than technology-family or historical shell
  placement; facet:lifecycle=authoring,validation; facet:surface=docs,schema;
  facet:authority=repo-local; facet:consumer=agent,human,hybrid

---

## Impact

- Affected docs/specs:

  - Path:

    ```text
    docs/operations/blueprint/bp-034-dual-rail-perfect-terminal-architecture.md
    packages/README.md
    openspec/specs/runtime-readiness/spec.md
    openspec/specs/package-isolation/spec.md
    ```

- Interfaces, migrations, or operational risks:

  - This is an authority and planning clarification. It creates future implementation obligations
    but does not move package files in this slice.
  - Future runtime and package migration slices must prove they preserve subject, contract, IR,
    transition, evidence, and Chronicle authority while deleting local execution dialects.
