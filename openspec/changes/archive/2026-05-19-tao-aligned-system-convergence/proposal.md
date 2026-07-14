# Change: tao-aligned-system-convergence

---

## Why

The current LTS governance and capability rails have landed, but the next design wave still risks
turning into a long checklist: taxonomy phases, subject closure, gate readiness, proof evidence,
OpenSpec upgrade posture, and agentic efficiency can drift into separate mental models.

This change makes the global execution capsule carry one Tao-aligned convergence projection so the
next actor sees the four anchors, taxonomy coordinates, subject closure rows, shared gate graph
posture, Chronicle-first evidence posture, OpenSpec upgrade boundary, and residual evolution signal
without reading long chat history or inventing a new authority.

## What Changes

- Add a bounded Tao convergence projection to the global execution capsule.
- Represent taxonomy as coordinates: `subject_kind`, `rail`, `lifecycle_stage`, and
  `evidence_state`.
- Project current governance, capability, extraction corpus, and promotion-readiness surfaces as
  subject closure rows with owner and proof refs.
- Expose the promotion gate graph as one stage-projected graph rather than a push-only concern.
- Keep OpenSpec upgrade as a governed evaluation posture, not a current-LTS implementation claim.
- Render the coordinate model in the generated OpenSpec taxonomy overview.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=tao-convergence-projection; reuse=extend; change=DI and Effect remain derived
  grammar under the four Tao anchors rather than becoming new anchors; facet:lifecycle=runtime
- `taxonomy-governance`: subject=taxonomy-coordinate-model; reuse=extend; change=taxonomy
  projections expose coordinate axes instead of adding owner layers; facet:lifecycle=validation
- `agent-surface-contracts`: subject=global-execution-tao-convergence; reuse=extend; change=the
  execution capsule carries bounded Tao convergence, subject closure, and residual evolution refs;
  facet:lifecycle=runtime
- `proof-lane-execution`: subject=single-stage-gate-graph-projection; reuse=extend; change=readiness
  and strict publication gates are described as stage projections of one gate graph;
  facet:lifecycle=validation,runtime
- `data-platform`: subject=capability-pack-governed-subject-coordinate; reuse=extend;
  change=capability packs retain current-LTS local evidence boundaries through subject coordinates;
  facet:lifecycle=authoring,runtime

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/execution_capsule.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/tao_convergence.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/sources/taxonomy/`
  - `tests/unit/di_effect_tooling/repo/autonomy/test_execution_capsule.py`
  - `tests/unit/di_effect_tooling/repo/autonomy/test_tao_convergence.py`
  - `tests/unit/di_effect_tooling/repo/openspec_spec/cli/test_taxonomy_commands.py`

- Interfaces, migrations, or operational risks:

  - Execution capsule JSON gains an additive `tao_convergence` object.
  - Execution capsule summary gains one compact Tao convergence line.
  - OpenSpec taxonomy README generated block gains a coordinate-model section.
  - No provider execution, mutation runtime, rollback adapter, target backend, or OpenSpec version
    upgrade is implemented.

## Non-Goals

- Replacing Tao with a new DI+Effect ontology.
- Making OpenSpec upgrade current-active support.
- Adding central capability registries or forwarding wrappers.
- Executing target data-platform backends or post-LTS deferred extraction corpus material.
