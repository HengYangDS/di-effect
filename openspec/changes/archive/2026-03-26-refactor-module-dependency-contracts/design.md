# Design: Refactor Module Dependency Contracts

______________________________________________________________________

## Context

The repository already moved away from one package-tier ladder toward typed RepoOS governance.
`assembly_dependency_contracts.toml` governs `Assembly -> Assembly` edges, and
`import_boundary_contracts.toml` governs non-package `SourceScope -> Assembly` edges for
`tests/`, `examples/`, `scripts/`, and `tools/`.

The remaining blind spot is assembly-internal structure. Today, package internals can accumulate
cross-cutting imports without a canonical contract layer, which makes overloaded assemblies hard to
decompose and turns future package surgery into architecture rewriting instead of controlled
migration.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Complete dependency governance with a third MECE contract family for `Module -> Module` edges.
- Bind module contracts to RepoOS `Module` identities plus owning assembly IDs rather than raw
  paths alone.
- Use `di-effect-tooling` as the first governed assembly because it currently carries the most
  mixed responsibilities.
- Keep cross-assembly imports governed only by assembly contracts, not by duplicate module rules.

**Non-Goals:**

- Do not redefine repo-wide `layer` terminology.
- Do not split `di-effect-tooling` into multiple packages in this change.
- Do not require every package to define module contracts immediately.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`
  - `openspec status --change`
  - `openspec instructions <artifact>`
  - `openspec validate`

- Repo-local extensions retained:

  - `.config/tooling/repo/*.toml` remains the canonical machine-policy surface for dependency
    contracts.
  - `scripts/checks/*.py` remains the proof lane that enforces those contracts locally and in CI.

- Rejected parallel workflow:

  - A second hand-maintained architecture registry or package-split plan was rejected because it
    would duplicate RepoOS/OpenSpec truth and drift from the existing control plane.

______________________________________________________________________

## Decisions

- Dependency governance is partitioned into three non-overlapping contract families:

  - `Assembly -> Assembly`: `assembly_dependency_contracts.toml`
  - `SourceScope -> Assembly`: `import_boundary_contracts.toml`
  - `Module -> Module` inside one assembly: `module_dependency_contracts.toml`

- Module contracts bind each scope row to:

  - a RepoOS `mod:` ID
  - an owning `pkg:` assembly ID
  - one or more owned repo paths
  - an allowlist of target `mod:` IDs

- Module contracts govern only same-assembly internal imports. Once an import resolves to another
  assembly, the checker defers to package metadata plus assembly dependency contracts.

- Initial rollout is opt-in by assembly. The first governed assembly is `di-effect-tooling`, with
  explicit scopes for shared support, MCP runtime/servers/CLI, tools, and work-tracking slices.

- Shared support modules are modeled explicitly instead of being left as accidental transitive
  dependencies inside unrelated directories.

______________________________________________________________________

## Risks / Trade-offs

- Risk: module-scope authoring adds upfront policy maintenance.

  - Mitigation: keep rows coarse enough to be stable, use RepoOS IDs, and enforce non-overlapping
    owned-path matching.

- Risk: the first governed assembly may expose previously hidden coupling.

  - Mitigation: treat that as intended signal, add explicit shared support scopes where coupling is
    real, and keep the first landing limited to one assembly.

- Risk: directory-only ownership is too coarse for mixed folders.

  - Mitigation: allow explicit owned paths instead of forcing one-directory-per-scope.

______________________________________________________________________

## Migration Plan

- Add the canonical module dependency contract file plus sidecar metadata.
- Implement reusable module-scope policy loading and scope-resolution helpers.
- Add a proof gate for same-assembly internal import validation.
- Land initial `di-effect-tooling` module scopes and fix any violated edges found by the new gate.
- Extend to other overloaded assemblies only after the first contract model stabilizes.

______________________________________________________________________

## Open Questions

- Should module contracts become mandatory for every assembly once the first wave settles?
- Should RepoOS later publish a generated module-topology view from the same contract inputs?
