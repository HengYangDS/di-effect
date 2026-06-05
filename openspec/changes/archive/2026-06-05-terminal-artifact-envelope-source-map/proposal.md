# Proposal: terminal-artifact-envelope-source-map

---

## Why

The terminal architecture now names `ArtifactEnvelope` in the DI-Effect lowering flow, but the repo
does not yet expose a reusable contract shape for carrying declaration, IR, projection, proof,
evidence, and Chronicle references as one bounded agent-facing artifact.

Without that contract, transition workcells, framework membrane pilots, and future native hot-path
proof packs can drift back into ad hoc payload maps or full-repo rediscovery. This change adds the
first shared envelope/source-map contract without activating any target framework.

---

## What Changes

In scope:

- Add a repo-owned artifact envelope and source-map contract under `di-effect-contracts`.
- Require envelopes to carry bounded source refs, derived artifact refs, proof/evidence refs,
  Chronicle refs, owner refs, and token-budget notes.
- Add focused tests proving normalization, validation, summary projection, and source-map coverage.
- Extend `agent-surface-contracts` so terminal agent surfaces use bounded envelopes instead of
  implicit chat memory or provider session state.

Out of scope:

- Do not add provider execution, storage backends, framework adapters, generated registries, or
  dependency groups.
- Do not replace transition workcells or terminal framework membranes.
- Do not promote Pants, Dagger, Rust/PyO3, Arrow, Parquet, Zarr, Icechunk, SeaTunnel, DolphinDB, or
  any other target framework into current support.
- Do not create a new IR family or move semantic ownership away from existing DI-Effect contracts.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=terminal-artifact-envelope-source-map; reuse=extend;
  change=terminal agent-facing artifacts must expose bounded artifact envelope and source-map
  contracts that preserve repo-owned refs, proof/evidence refs, Chronicle refs, and token-budget
  boundaries; facet:surface=schema; facet:consumer=agent

---

## Impact

- Affected code/tests:

  - `packages/di-effect-contracts/src/di_effect_contracts/repo/artifacts/envelopes.py`
  - `tests/unit/di_effect_contracts/test_artifact_envelopes.py`
  - `openspec/changes/terminal-artifact-envelope-source-map/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - This introduces a reusable contract surface only; existing workcell payloads remain unchanged.
  - Subsequent implementation slices can adopt this envelope incrementally when they publish
    agent-facing artifacts.
