# Proposal: resolve-design-prep-meta-root-config-residue

---

## Why

The retained design-prep config-policy queue is down to six paths. Direct file comparison shows
these are not ready-to-absorb current design facts:

- repo-meta README/projection/surface-role variants rename accepted control-plane vocabulary without
  updating the ADR, blueprint, specs, validators, or generated views;
- the retained surface-role variant removes current executable coverage taxonomy and coverage
  contracts;
- the retained OpenSpec capability registry variant edits a central registry even though live
  capability metadata now lives beside each `openspec/specs/<capability>/spec.md`;
- the retained repo-root layout variant downgrades the current schema, removes current root entries
  and parser-backed sections, and pre-admits future roots plus a retired `scripts/` root.

Closing these exact paths removes stale queue noise while preserving the locked design-prep worktree
as historical evidence.

---

## What Changes

In scope:

- Reject retained `.config/tooling/repo/meta/README.md` as an unadopted vocabulary rewrite.
- Reject retained `.config/tooling/repo/meta/projection_contracts.toml` because it adds the absent
  and retired `scripts/` root and renames authority language without matching accepted truth.
- Reject retained `.config/tooling/repo/meta/surface_roles.toml` because it deletes current coverage
  taxonomy, coverage contracts, and key current surface rows.
- Reject retained `.config/tooling/repo/openspec_capability_registry.toml` because central
  capability registry aliases are stale now that capability-local `capability.toml` files own
  profile metadata.
- Reject retained `.config/tooling/repo/repo_root_layout.toml` because it regresses the current
  parser-backed v3 root layout contract and pre-admits unimplemented future roots.
- Reject retained `.config/tooling/repo/repo_root_layout.toml.meta.toml` because its sidecar claim
  depends on that rejected target-classification variant.
- Record the closeout boundary in the design-prep terminal absorption note.

Out of scope:

- Deleting current tracked config files.
- Renaming accepted ADR or spec vocabulary from `control plane` to `registry`.
- Reintroducing a top-level `scripts/` tree.
- Implementing BP-030 future root migration while py36+ LTS remains active.
- Mutating or deleting the locked design-prep worktree.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repo-ontology-governance`: subject=design-prep-meta-root-config-residue; reuse=extend;
  change=tracked design-prep decisions reject stale repo-meta and repo-root config variants that
  would remove current ontology, coverage, or root-layout contracts; facet:lifecycle=authoring;
  facet:surface=config,docs
- `taxonomy-governance`: subject=design-prep-central-capability-registry-residue; reuse=extend;
  change=tracked design-prep decisions reject central capability-registry alias residue in favor of
  capability-local profiles; facet:lifecycle=authoring; facet:surface=schema

---

## Impact

- Affected docs/config:

  - `.config/tooling/repo/design_prep_resolutions.toml`
  - `docs/operations/closeout/design-prep-terminal-absorption.md`

- Interfaces, migrations, or operational risks:

  - Current runtime and policy behavior is unchanged.
  - The `config_policy` design-prep triage bucket should drop to zero open paths.
  - Future repo-root or vocabulary migration must be proposed as a new governed design, not copied
    from the retained quarry variant.
