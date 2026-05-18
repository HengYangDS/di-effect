# Design: resolve-design-prep-meta-root-config-residue

---

## Context

The final six config-policy retained paths mix repo ontology, capability routing, and repo-root
layout material. Each path was compared against current `dev` code and documentation before this
decision:

- `.config/tooling/repo/meta/surface_roles.toml` is consumed by repo ontology loading, validation,
  generated views, and guidance checks. The retained variant removes the current
  `[coverage_taxonomy]` block and nearly all `[[coverage]]` entries.
- `.config/tooling/repo/repo_root_layout.toml` is parsed by the root-artifact policy loader. The
  current parser requires `required_entrypoint_readmes`, `[root_groups]`,
  `[local_root_runtime_exceptions]`, and `[local_root_host_state]`; the retained variant removes
  those sections and downgrades `meta.version`.
- `.config/tooling/repo/openspec_capability_registry.toml` is no longer the capability-profile
  owner. Current specs require profile metadata to live in
  `openspec/specs/<capability>/capability.toml`, and tooling loads those capability-local profiles.

---

## Goals / Non-Goals

**Goals:**

- Close the last config-policy residue paths through exact tracked decisions.
- Preserve current executable repo ontology, taxonomy, and root-layout contracts.
- Keep future vocabulary or root-migration work governed through fresh proposals.

**Non-Goals:**

- Bulk-merging retained design-prep config.
- Replacing current `control plane` terminology with `registry` terminology.
- Creating `scripts/`, `ops/`, `proof/`, or `workspace/` roots.
- Deleting the historical retained worktree.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change folder under `openspec/changes/`.
  - Capability deltas for `repo-ontology-governance` and `taxonomy-governance`.
  - Official archive workflow for closeout.

- Repo-local extensions retained:

  - `.config/tooling/repo/design_prep_resolutions.toml` as the exact-path resolution ledger.
  - Design-prep terminal and triage reports as read-only accounting evidence.

---

## Decisions

- Reject the repo-meta README/projection wording changes because accepted ADR/spec surfaces still
  use `control plane` for this authority model and no current vocabulary proposal changed that
  contract.
- Reject the retained surface-role file because deleting coverage taxonomy and coverage contracts
  would remove executable governance facts consumed by repo ontology validators and generated views.
- Reject central OpenSpec capability-registry alias edits because taxonomy governance now requires
  capability-local `capability.toml` profiles instead of a separate central owner.
- Reject retained repo-root target classification because the current v3 root-layout parser and docs
  use root groups, required READMEs, and local-state exception sections; the retained variant
  removes those fields and adds absent or retired roots.

---

## Risks / Trade-offs

- Risk: a rejected retained variant contains a useful future concept. Mitigation: the locked
  design-prep worktree remains evidence; future vocabulary or root migration can cite it through a
  fresh proposal with code and docs updated together.
- Risk: rejecting sidecar metadata feels like losing BP-030 context. Mitigation: BP-030-style target
  roots are not executable under the current py36+ LTS repo layout; they should re-enter as a
  dedicated root-migration design, not as stale sidecar metadata.

---

## Migration Plan

- Add six exact rejected resolution rows.
- Update the design-prep terminal absorption narrative.
- Validate OpenSpec specs/change, design-prep reports, repo ontology generation, and repo root
  layout.
- Archive through official OpenSpec workflow and close out the task branch.

---

## Open Questions

- None.
