# Design: advance-dual-rail-terminal-roadmap

---

## Context

Current `dev` already landed the shared transition runtime substrate:

- `TransitionProfile` and `TransitionPackManifest` define the human runtime context boundary.
- Governance, pipeline, compiled orchestration, and projection packs are listed by
  `repo transition packs`.
- External governance profiles can run through `repo governance external-run`.
- `repo transition run --effect-level apply --filesystem-runtime` can execute local proof commands
  and write local evidence, Chronicle-ready JSON, and projection JSON.
- `transition_workcell` is already present inside run payloads.

The remaining issue is surface shape. Agents and humans still have to read a large JSON run payload
to find the handoff packet, cannot ask a command why mutation is blocked, and cannot generate an
external governance profile from a canonical template.

`extraction corpus` contributes target-design guidance only: Python 3.12+, quant platform planes,
and future workspace topology remain Gate B/P312 material. Under current current runtime line, this
change keeps the existing package owners and implements only additive Gate A surfaces.

---

## Goals / Non-Goals

**Goals:**

- Make the smallest useful transition context first-class through a `workcell` command.
- Make mutation readiness explicit and fail-closed.
- Make provider boundaries explicit as a membrane contract instead of implicit prose.
- Let a user start external governance from a generated profile template.
- Add quant capability presets that map to existing examples and packs without claiming target
  engine execution.
- Keep payloads compact enough for agent handoff and chat continuation.

**Non-Goals:**

- Do not enable mutation, rollback, provider execution, provider persistence, block mode, or auto
  mode.
- Do not move to the P312 target topology.
- Do not merge dirty `extraction corpus` extraction corpus material.
- Do not introduce alias modules or executable forwarding shells.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec/changes/<slug>/proposal.md`
  - `openspec/changes/<slug>/design.md`
  - `openspec/changes/<slug>/tasks.md`
  - `openspec/changes/<slug>/specs/*/spec.md`

- Repo-local extensions retained:

  - capability routing metadata with `subject=` and `reuse=`;
  - change-completeness validation;
  - runtime floor portability and module-layout validation.

- Rejected parallel workflow:

  - A new governance-only command dialect is rejected. Governance and capability stay profiles over
    `repo transition` plus the existing `repo governance` external-project surface.

---

## Decisions

- Workcell-first output is a projection over existing transition plan/run/outcome records. It
  removes repeated agent context reconstruction without becoming a second truth store.
- Mutation preflight is always fail-closed in this epoch. It reports blockers and required future
  gates; it never grants mutation readiness.
- Provider membrane is modeled as a contract row with execution, persistence, mutation, rollback,
  proof, evidence, Chronicle, and projection support flags. Current packs keep provider execution
  and persistence disabled.
- External governance templates use the existing external profile JSON shape. The command emits JSON
  or summary only; it does not write files by default.
- Quant profile expansion stays scenario/preset-level. The current branch supports profile-driven
  planning and local proof/evidence closure, not SeaTunnel, DolphinDB, Temporal, OpenMetadata, or
  P312 target execution.

---

## Risks / Trade-offs

- More CLI commands can increase surface area. Mitigation: commands reuse existing modules and
  concrete runtime functions, with no forwarding shells.
- Workcell projection could drift from run payload semantics. Mitigation: it is built from the same
  `run_transition_profile_path` payload and tested through CLI output.
- Mutation preflight could be misunderstood as enablement. Mitigation: schema/status names and
  blockers explicitly say `blocked` and `unsupported`.

---

## Migration Plan

- Add provider membrane contract and project it into pack/plan/run/workcell payloads.
- Add workcell and mutation-preflight CLI surfaces under `repo transition`.
- Add external governance template CLI under `repo governance`.
- Expand scenario presets and tests.
- Validate targeted tests, ruff, runtime-floor, module layout, OpenSpec, and archive the change.

---

## Open Questions

- MCP projection for workcells remains follow-up after the MCP owner surface is selected.
- P312 activation remains gated by the accepted Gate B/P312 plan and is not changed here.
