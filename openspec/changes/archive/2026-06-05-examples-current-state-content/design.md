# Design: examples-current-state-content

---

## Context

The accepted examples topology already converged on semantic roots: `core`, `pipeline_dsl`, and
`data_platform`. The remaining problem is content authority. The examples docs still emphasize
directory inventory more than current repo truth, so readers can miss that data-platform examples
are bounded by repo-owned transition packs, pipeline lowering, compiled orchestration, projection
bundles, and local evidence refs.

The live specs already require current data-platform support claims to stay separate from target
design and provider execution. This change aligns the examples docs and one test guard with those
existing requirements.

---

## Goals / Non-Goals

**Goals:**

- Make examples docs describe current support through governed subjects, transition packs, proof
  commands, and evidence boundaries.
- Make public example code names, payload fields, and test stories reflect the same governed
  subjects as the docs.
- Keep data-platform provider and target backend claims explicitly downstream or target-design.
- Preserve the semantic examples topology and public module paths.
- Remove obsolete public wording that presents examples as solution layers or stage-numbered product
  progression.

**Non-Goals:**

- Move example files.
- Add provider execution, persistence, mutation, rollback, block mode, auto mode, or target backend
  runtime support.
- Add wrappers or compatibility imports for retired example paths.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change artifacts under `openspec/changes/<slug>/`.
  - Existing `repo-ontology-governance` examples topology requirement.
  - Existing `data-platform` current-LTS capability-pack and provider-boundary requirements.

- Repo-local extensions retained:

  - Dynamic proposal facets in capability bullets.
  - Repo-local task status block in `tasks.md`.
  - `di-effect ...` command-plane validation and workflow commands.

- Rejected parallel workflow:

  - A new examples capability was rejected. The change only extends existing examples topology and
    data-platform support-claim requirements.
  - A new docs-only support registry was rejected. Current support remains discoverable through
    transition packs, readiness output, and existing workflow commands.

---

## Decisions

- Keep topology stable and edit the public content/code contract in place: the previous topology
  work already resolved ownership; further moves would increase churn without improving subject
  closure.
- Use transition packs as the support lookup: this matches current command-plane behavior and avoids
  docs becoming a second support registry.
- Move compile-boundary wording to projection-facing docs: governance examples should explain local
  observe/advise evidence, while quant, hot-path, orchestration, and the data-platform root explain
  `compile_orchestration_source(...)`.
- Rename obsolete public and integration-facing `stageN`/`PoC` identifiers to semantic subjects
  without compatibility wrappers. Callers must import and assert the current names directly.
- Use canonical pipeline plan modules directly (`compiler` and `runner`) instead of restoring
  package-level aliases. The examples should teach current imports.
- Filter local plan-runner overrides per step signature so multi-step `Param[...]` examples can use
  one shared input mapping without passing unrelated parameters into each callable.
- Bound DataHub examples to local payload evidence. Portal emission remains package capability, not
  example-runner behavior.
- Normalize example ownership metadata: data-platform infrastructure examples use `data-platform`;
  quant-owned datasets and factor workflows use `quant-research`.

---

## Risks / Trade-offs

- Risk: examples docs duplicate support facts already present in specs and command output.
  Mitigation: keep docs as navigation and proof-command pointers, not a full support registry.
- Risk: removing the governance compile token weakens a guard. Mitigation: update the guard to check
  real projection-facing docs and helper surfaces.
- Risk: target-design names in examples could be read as current support. Mitigation: every affected
  entry point states provider and target boundaries explicitly.
- Risk: semantic renames break stale imports in tests or docs. Mitigation: focused example tests and
  residual scans check old `stageN`/`PoC` references are gone without adding wrappers.
- Risk: fixing runner override filtering changes behavior for callers that relied on stray override
  keys reaching every step. Mitigation: this only removes keys the step signature does not accept,
  matching the explicit dependency contract.

---

## Migration Plan

- Rewrite examples root, index, reference, and data-platform README surfaces.
- Tighten selected data-platform leaf README content.
- Clean public entrypoint docstrings, builder names, payload fields, and test stories that retain
  solution-layer, PoC, or stage-posture wording.
- Update pipeline DSL examples to current `Param[...]` and local plan-runner APIs.
- Add a focused plan-runner test for per-step override filtering.
- Update the orchestration projection guard to cover the corrected docs.
- Run Markdown formatting, focused tests, changed-scope hooks, and OpenSpec gates.
