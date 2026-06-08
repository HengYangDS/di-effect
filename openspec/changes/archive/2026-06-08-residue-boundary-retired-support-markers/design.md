# Design: Residue Boundary Retired Support Marker Repair

---

## Context

The residue-boundary proof already rejects active Python runtime and pydantic support markers that
belong only in historical evidence. The broad policy pass found active instances in a framework
selection blueprint and in framework admission code.

## Goals / Non-Goals

**Goals:**

- Remove the active retired marker strings reported by residue-boundary proof.
- Preserve framework admission behavior that rejects older pydantic major-line inputs.
- Keep the fix within the existing proof-baseline residue-boundary capability.

**Non-Goals:**

- Do not add support for retired runtime or validation-framework lines.
- Do not introduce a compatibility alias or forwarding surface.
- Do not alter optional dependency group ownership.

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change`
  - `di-effect repo openspec official validate --changes`
  - `di-effect repo openspec official archive <slug> --yes --skip-specs`

- Repo-local extensions retained:

  - `di-effect repo check governance residue-boundary --full-scope`
  - `di-effect policy run --profile fast-cached`

- Rejected parallel workflow:

  - A local exception allowlist is rejected because the policy explicitly directs maintainers to
    remove active residue rather than preserving it as a waiver.

## Decisions

- Route to `proof-baseline`, because the existing residue-boundary proof owns the invariant being
  satisfied.
- Keep pydantic major-line rejection generic in code, so the production source does not retain the
  exact retired marker literals that the policy forbids.
- Use current epoch wording in docs instead of naming retired support lines as active guidance.

## Risks / Trade-offs

- Risk: Removing concrete retired marker literals from code could weaken validation. Mitigation:
  generic major-line parsing preserves rejection behavior for older pydantic inputs.
- Risk: Broad wording in docs could obscure the current active lane. Mitigation: the blueprint still
  names Python `>=3.12,<3.15` and Pydantic 2 as the active optional validation lane.

## Migration Plan

- Update active blueprint wording.
- Refactor framework admission constants and helper logic.
- Run focused residue-boundary and unit tests.
- Archive the OpenSpec evidence with `--skip-specs`.

## Open Questions

- None.
