# Governance Kernel Bootstrap

This directory bootstraps the repository governance kernel described in the active blueprints.
It does not replace local owner truth. It binds existing owner surfaces to claims, proofs,
projections, exceptions, and compiled principles so the repository can move from hand-maintained
gates to compiled governance.

## Design Intent

1. Keep owner truth local.
1. Route every governed change through one semantic resolver.
1. Compile stage-appropriate gates from one profile instead of maintaining parallel lists.
1. Make derived views disposable and reproducible.
1. Turn late failures into earlier construction or commit-time constraints.

---

## Current Scope

- Bootstrap only.
- No existing owner surface is displaced.
- No generated graph or capsules are checked in until a compiler exists.
- `system/` is the future semantic center, not yet the merge-time authority.

---

## Layout

- [`charter.md`](charter.md): concise constitutional text for humans.
- [`tao.md`](tao.md): human operating law for the Tao -> Pivot -> Inscription -> Deep chain;
  Chronicle is the only truth anchor.
- [`inscription_ledger.toml`](inscription_ledger.toml): chronicle-derived inscription anchor for
  reflection surfaces; it does not override Chronicle.
- [`kernel.schema.json`](./kernel.schema.json):
  allowed kernel graph node and edge kinds for machines.
- [`profile.toml`](profile.toml): bootstrap-era claim bindings and compatibility routing residue;
  not the truth center.
- [`exceptions.toml`](exceptions.toml): central exception registry policy and empty-state baseline.
  Active entries may waive principle-linked `tool_backend_ids`, but only through the same central,
  expiring exception path.
- [`universal_gate_mvp.md`](universal_gate_mvp.md): MVP design and rollout path for the compiled
  universal gate.
- [`.config/tooling/repo/meta/principles.toml`](../.config/tooling/repo/meta/principles.toml):
  principle registry compiled into the kernel graph and plan.

---

## Non-Goals

- Duplicating OpenSpec, DocOS, RepoOS, MCP, or work-tracking truth in a new metadata dump.
- Checking in hand-maintained generated outputs under `system/generated/`.
- Replacing current scripts and gates before the resolver and compiler are proven.

---

## Immediate Next Steps

1. Implement a resolver in the current repo tooling host that maps changed paths to claim closure.
1. Generate a boot capsule and a machine graph from [`profile.toml`](profile.toml).
1. Introduce a `run_universal_gate` command in observe mode before replacing current hooks.
1. Move repetitive late failures into construction wrappers, path-scoped static checks, or both.
