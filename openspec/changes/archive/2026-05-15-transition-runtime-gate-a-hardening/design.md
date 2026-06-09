# Design: transition-runtime-gate-a-hardening

---

## Context

The completed transition changes are now archived into live specs:

- `2026-05-15-fix-coordination-carriers-and-preflight`
- `2026-05-15-land-dual-rail-governance-capability-runtime`
- `2026-05-15-transition-kernel-terminal-design`

Current code evidence shows a real observe/advise runtime:

- transition runtime contracts under
  `packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/`
- external profile contracts under
  `packages/di-effect-contracts/src/di_effect_contracts/repo/governance/external/`
- governance runtime and optional adapters under
  `packages/di-effect-governance/src/di_effect_governance/kernel/`
- command-plane binding through `di-effect repo governance external-run`

Current documentation evidence keeps the boundary narrow:

- `system/tao.md` defines the shared Tao, Subject, Transition, Chronicle chain.
- Path:

  ```text
  docs/adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md
  ```

  keeps one subject-transition kernel and local-first worktree coordination.

- `docs/adr/accepted/adr-032-python-portability-boundary.md` keeps the current runtime-floor compatibility
  boundary.
- `task/target-design-extraction corpus` remains a archived extraction evidence. Its
  `docs/guides/data-platform/reality-baseline-and-gap-register.md` separates current reality,
  selected target rulings, and proof gaps. Its
  `docs/guides/data-platform/quant-platform-target-architecture.md` is explicitly `target-design`,
  `E2->E3`, and gated by `gate-b-p312-activation`.

---

## Goals / Non-Goals

**Goals:**

- Make Gate A output stable enough for users, agents, tests, and future MCP projection.
- Keep JSON default output backward-compatible and add compact summary output for humans.
- Make filesystem evidence files self-describing through schema versions.
- Add one tracked external profile fixture for a quant-like subject.
- Preserve extraction corpus truth-class and epoch-gate discipline without absorbing target-only material.

**Non-Goals:**

- Do not implement mutation, block, auto, rollback, or provider persistence.
- Do not promote P312-only target architecture to current LTS support.
- Do not introduce new command-plane groups or parallel lifecycle semantics.
- Do not merge `extraction corpus` wholesale.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official archive <slug> --yes`
  - `di-effect repo openspec official new change transition-runtime-gate-a-hardening`
  - `di-effect repo openspec official validate --changes`

- Repo-local extensions retained:

  - `di-effect repo openspec archive-layout --check` for canonical archive shape.
  - `di-effect repo openspec check change-completeness` for direct capability routing and task
    status discipline.
  - Repo-local `di-effect repo governance external-run` as the current command-plane entrypoint.

- Rejected parallel workflow:

  - A second external-runtime config DSL is rejected. The current profile JSON already maps to
    `ExternalGovernanceProfile` and `TransitionProfile`; Gate A should harden that boundary instead
    of creating a new one.

---

## Decisions

- Add a `transition-runtime.gate-a.v1` payload schema version to the external runtime CLI output.
  This gives humans, agents, and future MCP consumers one stable projection without changing the
  underlying runtime contracts.
- Preserve existing top-level JSON fields and add nested `runtime`, `adapter_refs`, and `evidence`
  sections. This keeps current callers working while making capability flags explicit.
- Add `--output summary` rather than changing the default output. JSON stays machine-first; summary
  is a low-cognitive-load human view.
- Add schema versions to filesystem adapter payloads at the file boundary. The core contracts stay
  provider-neutral; filesystem JSON becomes self-describing evidence.
- Add the external runtime profile fixture under `examples/data_platform/governance/` because the
  fixture demonstrates data-platform governance over a quant-like subject, not a new package API.
- Treat `extraction corpus` as extraction input only:

  | Material                                            | Decision   | Reason                                       |
  | --------------------------------------------------- | ---------- | -------------------------------------------- |
  | truth class and current-vs-target separation        | absorb now | needed to avoid false support claims         |
  | epoch and activation-gate labels                    | absorb now | keeps current runtime line separate from P312           |
  | gap-register discipline                             | absorb now | turns target design into proof obligations   |
  | quant platform target architecture                  | defer      | marked target-design and Gate B/P312         |
  | SeaTunnel, OpenMetadata, Pants, Dagger target roles | defer      | not current implementation facts             |
  | wholesale dirty worktree content                    | reject     | would import unreviewed current/target drift |

---

## Risks / Trade-offs

- Additive JSON fields can invite callers to depend on Gate A projection too early. Mitigation:
  schema version and explicit unsupported-mode flags make the boundary visible.
- Summary output can omit deep details. Mitigation: it reports evidence ref count and first evidence
  ref, while JSON remains the complete default projection.
- Example fixture writes local evidence when run. Mitigation: generated `var/` stays runtime output,
  not tracked owner truth.

---

## Migration Plan

- Archive completed active changes and validate archive layout.
- Add the Gate A payload helper and wire CLI output through it.
- Add filesystem payload schema versions.
- Add the external profile fixture and tests that copy it into a temp directory before execution.
- Validate targeted tests, Ruff, OpenSpec completeness, OpenSpec official validation, runtime-floor
  portability, governed Python, module layout, and diff hygiene.

---

## Open Questions

- Which owner surface should expose the future MCP projection: governance runtime, command-plane
  registry, or a dedicated MCP bridge package?
