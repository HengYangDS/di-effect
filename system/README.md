# Governance Kernel Bootstrap

This directory bootstraps the repository governance kernel described in the active blueprints and
ADRs. It does not replace local owner truth. It binds existing owner surfaces to subjects, proofs,
projections, exceptions, and compiled principles so the repository can move from hand-maintained
gates to one judged transition kernel.

## Design Intent

1. Keep owner truth local.
1. Route every governed change through one semantic resolver.
1. Compile stage-appropriate gates from one pivot registry instead of maintaining parallel lists.
1. Make derived views disposable and reproducible.
1. Turn late failures into earlier construction or commit-time constraints.
1. Make reuse and compaction hard rules instead of advisory review outcomes.

______________________________________________________________________

## Current Scope

- Active kernel truth for Tao, routing, Chronicle policy, and exception policy.
- Owner truth remains distributed across its natural surfaces; `system/` does not replace them with
  a central metadata dump.
- No generated graph or capsules are checked in until a compiler exists.
- Full Tao-system landing is still in progress until subject, transition, Chronicle, evolution, and
  physical surface convergence all close.

______________________________________________________________________

## Layout

- [`tao.md`](tao.md): human source text for the Tao -> Subject -> Transition -> Chronicle kernel;
  it carries constitution, method, truth boundary, and the working grammar around the same kernel.
- [`inscription_ledger.toml`](inscription_ledger.toml): chronicle-derived inscription anchor for
  reflection surfaces; it does not override Chronicle.
- [`kernel.schema.json`](./kernel.schema.json):
  allowed kernel graph node and edge kinds for machines; `subjects` are canonical semantic nodes,
  `transitions` are canonical executable contract nodes, and `claims` remain compatible projection
  nodes during convergence.
- [`pivot.schema.json`](./pivot.schema.json): machine-readable contract for the canonical
  pivot-native routing registry surface.
- [`pivots.toml`](pivots.toml): canonical pivot-native routing and proof registry for machine
  execution.
- [`archive/README.md`](archive/README.md): archive-only historical kernel artifacts retained for
  audit and reconstruction, never for execution.
- [`exceptions.toml`](exceptions.toml): central exception registry policy and empty-state baseline.
  Active entries are authored against `subject_id`; `claim_id` is compatibility projection only.
  Principle-linked `tool_backend_ids` may be waived only through the same central, expiring
  exception path.
- [`universal_gate_mvp.md`](universal_gate_mvp.md): MVP design and rollout path for the compiled
  universal gate.
- [`.config/tooling/repo/meta/principles.toml`](../.config/tooling/repo/meta/principles.toml):
  subject-native principle registry compiled into the kernel graph and plan; governed claim ids are
  derived compatibility projection only.

______________________________________________________________________

## Non-Goals

- Duplicating OpenSpec, DocOS, RepoOS, MCP, or work-tracking truth in a new metadata dump.
- Checking in hand-maintained generated outputs under `system/generated/`.
- Replacing current scripts and gates before the resolver and compiler are proven.

______________________________________________________________________

## Immediate Next Steps

1. Keep historical bootstrap-registry residues only under [`archive/README.md`](archive/README.md);
   execution already resolves from [`pivots.toml`](pivots.toml).
1. Push the now-explicit `Transition`, reuse, and compaction contract from graph-native surfaces
   into registry-native kernel truth.
1. Converge chronicle naming and storage so telemetry is a projection, not a parallel center.
1. Move repetitive late failures into construction wrappers, path-scoped static checks, or both.
1. Continue physical convergence so package, doc, and workflow surfaces increasingly match the
   kernel instead of preserving historical staging shells as if they were permanent roots.
