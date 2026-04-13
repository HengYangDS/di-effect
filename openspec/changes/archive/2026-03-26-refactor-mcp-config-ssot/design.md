# Design: Refactor MCP Configuration SSOT

______________________________________________________________________

## Context

The repository's current MCP model combines several different concerns into one effective
runtime truth:

- `assembly.toml` decides profile composition and also embeds component resource and
  exported-server ownership.
- `pkgdata/mcp/*.json` stores the concrete server payloads consumed by render and install
  flows.
- `sanitize_local_client_mcp_payload` and `scripts/sync/sync_local_mcp_config.py`
  encode target-specific compatibility behavior in Python.

This makes the real owner graph hard to reason about. Composition, concrete server
materialization, and target export adaptation are all mixed together, so maintainers must
remember override order and helper behavior instead of reading one declarative model.
The immediate highest-risk layer is target adaptation because it changes under client
constraints but currently requires code edits.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Give MCP configuration governance one stable owner capability.
- Separate profile composition, target adaptation, runtime policy, and future concrete
  server cataloging into distinct tracked surfaces.
- Remove Python-only target adaptation branches from install, doctor, and repo-local sync
  flows.
- Keep the migration incremental so current MCP install and smoke flows remain usable.

**Non-Goals:**

- Replace every packaged MCP JSON resource in this phase.
- Rename profile slugs or change the existing MCP client registry.
- Add new runtime transports or change the official OpenSpec CLI authority model.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`
  - `openspec status --change <slug> --json`
  - `openspec instructions <artifact> --change <slug> --json`
  - `openspec validate`

- Repo-local extensions retained:

  - tracked MCP configuration surfaces under `.config/tooling/mcp/`
  - repo-local MCP CLI helpers that render, install, doctor, and sync local client configs
  - compatibility wrappers such as `sanitize_local_client_mcp_payload` while migration is
    incomplete

- Rejected parallel workflow:

  - keeping target adaptation in Python and treating `.ai/` or `.junie/` configs as truth
    was rejected because host-local payloads are consumers of tracked config, not owners.

______________________________________________________________________

## Decisions

- Decision: Create a new capability, `mcp-configuration-governance`.
  Rationale: the owner object is the MCP configuration model itself, not bridge behavior,
  generic defaults precedence, or runtime health.
- Decision: Use a four-surface end-state model.
  Rationale: `assembly.toml` owns capability/provider/profile/gate composition,
  `targets.toml` owns target adaptation, `runtime.toml` owns runtime policy, and a future
  `catalog.toml` will own concrete server identities and exports.
- Decision: Implement `targets.toml` first.
  Rationale: target adaptation is the most dynamic and currently the least declarative
  layer, so moving it out of Python gives immediate architecture value with low blast
  radius.
- Decision: Keep `sanitize_local_client_mcp_payload` as a compatibility wrapper.
  Rationale: existing callers should not break while the rule source moves to tracked
  config.
- Decision: Treat current packaged JSON overlays as temporary materialized outputs.
  Rationale: phase 1 should stop creating new configuration truth in Python without
  requiring a risky big-bang catalog rewrite.
- Decision: Separate capability slot, concrete server identity, and exported server name
  in the target end-state.
  Rationale: MECE breaks when one name tries to represent all three concepts; future
  catalog work must make conflicts explicit instead of depending on component order.

______________________________________________________________________

## Risks / Trade-offs

- Risk: phase 1 does not yet eliminate all duplicated truth because concrete server
  payloads still live in packaged JSON.
  Mitigation: make the remaining gap explicit in proposal/tasks and avoid expanding the old
  pattern further.
- Risk: target rules could become an unstructured mutation bucket.
  Mitigation: give `targets.toml` a constrained schema with explicit remove/replace rule
  fields and focused tests.
- Risk: future catalog migration may expose latent export-name conflicts.
  Mitigation: define that explicit conflict modeling as part of the capability now so the
  follow-up change has a stable semantic contract.
- Risk: compatibility wrappers can obscure whether the migration is really complete.
  Mitigation: keep wrappers thin and track catalog migration as a remaining task instead of
  silently treating the phase-1 model as the final state.

______________________________________________________________________

## Migration Plan

- Phase 1: add tracked target rules, wire install/doctor/repo-local sync flows through
  the new target-rule loader, and retain the existing local-client wrapper as a thin
  facade.
- Phase 2: introduce `catalog.toml` and migrate concrete component and exported-server
  ownership out of `assembly.toml` and Python helper assumptions.
- Phase 3: generate or validate packaged MCP JSON materializations from the catalog plus
  composition surfaces, removing implicit override semantics.
- Phase 4: add stronger explain/doctor/validation surfaces for SSOT drift and remove the
  remaining compatibility shims when the catalog is canonical.

Rollback posture:

- If target-rule application proves unstable, the repository can temporarily restore the
  previous wrapper behavior because phase 1 keeps the wrapper entrypoint and does not yet
  remove packaged JSON overlays.

______________________________________________________________________

## Open Questions

- Should the future catalog model identify concrete servers directly, or start one level up
  at component-provided exports and split into concrete IDs in a second pass?
- Should PyCharm server enablement eventually consume target rules as well, or remain an
  installation-only projection over rendered payloads?
