# Design: Whole-Repo DI-Effect Kernel Convergence

---

## Boundary

This change does not introduce a new kernel. It tightens the interpretation of the existing kernel:

```text
Tao -> Subject -> Contract -> IR -> Transition -> EffectProgram -> Evidence -> Chronicle
```

The repository already has the required substrate in `di-effect-core` and the governance planning
slice in `di-effect-governance`. The missing piece is authority that says every new terminal runtime
surface must converge on that substrate instead of retaining local command, policy, runner, adapter,
or package-specific execution grammars.

## Runtime Grammar

The terminal runtime grammar is:

```text
declaration
  -> normalized artifact or typed contract
  -> typed IR
  -> EffectProgram
  -> injected handler environment
  -> Result
  -> EventBus
  -> EvidenceBundle
  -> ChronicleFact
```

`EventBus` and `Clock` are runtime services, not semantic owners. They must be injected so tests,
proof lanes, MCP streams, evidence publishers, OTel/OpenLineage projections, and Chronicle writers
observe the same lifecycle without depending on raw local time or ad hoc log files.

## Package Topology

Physical packages are realization shells. They are allowed to change only when the move preserves or
improves the kernel grammar:

1. `di-effect-core` owns the execution substrate.
1. `di-effect-contracts` owns provider-neutral declarations and IR contracts.
1. `di-effect-governance` owns subject, transition, policy, evidence, and Chronicle meaning.
1. `di-effect-surface` owns invocation shape.
1. `di-effect-adapters` owns provider payload translation.
1. `di-effect-tooling` owns automation after semantic ownership has been assigned elsewhere.

This rejects the current failure mode where a package or directory owns semantics because the code
happened to be implemented there first.

## Migration Shape

Each future migration subject must provide:

1. current local execution dialect;
1. target DI-Effect owner;
1. package owner before and after;
1. contract and IR authority;
1. event and clock binding;
1. proof closure; and
1. deletion target.

## Alternatives

- Rewrite packages immediately. Rejected because package moves without a stricter runtime contract
  preserve the same mixed semantics under new paths.
- Keep BP-034 prose only. Rejected because agents and checks need capability requirements, not only
  narrative guidance.
- Put event bus and clock directly into Chronicle. Rejected because Chronicle stores judged facts;
  runtime events are pre-judgment evidence and telemetry.
