# Design: Close Transition Runtime Apply Loop

---

## Context

The current LTS branch has one transition profile and pack surface for governance and capability
rails. Before this change, controlled runs could build provider-neutral run and outcome records, but
`apply` had no current local runtime closure. The implementation must preserve
current-runtime-compatible syntax, existing package ownership, and explicit unsupported posture for
provider execution and mutation.

---

## Goals / Non-Goals

**Goals:**

- Close the current `apply` loop through explicit local proof commands and local JSON evidence.
- Project one compact transition workcell for agent and human consumption.
- Keep quant data-platform support on current data/orchestration proof surfaces.
- Keep sync-state coordination briefs bounded and action-oriented.

**Non-Goals:**

- Do not execute providers, persist providers, mutate files, roll back changes, block, or
  auto-apply.
- Do not introduce new terminal package names or Python-floor changes.
- Do not promote target data-platform backends to current LTS support.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change delta under `openspec/changes/close-transition-runtime-apply-loop/`.
  - Live capability owners `kernel`, `data-platform`, and `control-plane-coordination`.

- Repo-local extensions retained:

  - Repository transition pack CLI and local filesystem governance adapters.
  - Control-plane sync-state coordination brief projection.

- Rejected parallel workflow:

  - A separate governance-only runtime was rejected because governance and capability already share
    the transition profile, plan, run, evidence, and outcome contracts.

---

## Decisions

- Keep `apply` behind `--filesystem-runtime`: this preserves an explicit effect boundary and avoids
  accidental provider or mutation claims.
- Place workcell construction under `runtime.context.workcells`: the workcell is profile/run context
  projection, not a new top-level transition runtime sibling.
- Place local apply execution under `profile_flow.runtime.local_filesystem`: runtime closures are a
  cohesive subpackage rather than another flat profile-flow module.
- Reuse governance filesystem adapters for proof, evidence, Chronicle-ready event, and projection
  JSON so the local closure stays replayable and adapter-backed.
- Keep quant scenario proof commands on data and orchestration runtime-plan tests; downstream
  engines remain future adapters.

---

## Risks / Trade-offs

- Relative profile roots resolve from the profile location. This is consistent with external
  governance profiles, but operators who store generated profiles outside the target repo should
  pass an explicit `--root`.
- Local proof commands can fail. The runtime records a failed outcome and proof evidence ref rather
  than hiding the failure.
- Workcell projection duplicates selected run facts for compact consumption. The source of truth
  remains the typed plan, execution, run, outcome, and evidence records.

---

## Migration Plan

- Add local filesystem apply closure and wire it only from explicit `apply --filesystem-runtime`.
- Move compact workcell projection into the transition context package.
- Update quant profile template metadata and proof command defaults.
- Update coordination brief ranking and attention projection.
- Validate with focused tests, ruff, runtime-floor compatibility, MCP sync check, and a real local
  apply CLI run.

---

## Open Questions

- None for this current-LTS slice.
