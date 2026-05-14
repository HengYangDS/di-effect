# Design: Harden Decision Record Family Governance

---

## Context

ADR and DEC records share an operating model, but their implementation had three separate authority
points: metadata modules, generated artifact wiring, and quality/policy commands. The drift showed
up as asymmetric user-facing surfaces and weak protection against retired family-local report
directories.

---

## Goals / Non-Goals

**Goals:**

- Make ADR/DEC family shape a first-class contract.
- Keep public family types and constants in a semantic subpackage rather than private helper files.
- Expose generated artifact refresh through `di-effect docs decision refresh`.
- Gate ADR/DEC symmetry through docs quality and policy.

**Non-Goals:**

- Rewrite accepted decision content.
- Change OpenSpec lifecycle semantics.
- Add compatibility wrappers or alias shells for retired decision surfaces.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec/changes/<slug>/proposal.md`
  - `openspec/changes/<slug>/tasks.md`
  - `openspec/changes/<slug>/specs/document-lifecycle/spec.md`

- Repo-local extensions retained:

  - `di-effect docs check quality decision-family-symmetry`
  - `di-effect docs decision refresh`
  - `di-effect policy run --mode fast --working-tree-scope`

- Rejected parallel workflow:

  - Private `_families.py` or `_family_symmetry.py` modules as a way to avoid flat-surface checks;
    the family contract is a real mechanism and belongs in a semantic `record_family` subpackage.

---

## Decisions

- DECISION: Put family data types in `record_family/model.py`, concrete ADR/DEC family constants in
  `record_family/contract.py`, and the enforcement runtime in `record_family/symmetry.py`. This
  preserves public semantics while reducing the flat `decisions/` surface.
- DECISION: Keep generated artifact rendering in the existing `decision_automation/artifacts.py`
  runtime, but source family coverage from the shared family contract.
- DECISION: Add `di-effect docs decision refresh` as a thin command over the existing artifact
  synchronizer so decision authoring has a direct public entrypoint.

---

## Risks / Trade-offs

- RISK: More central family configuration can become too broad. MITIGATION: Keep only family shape
  and artifact placement in the contract; record parsing, content validation, and rendering remain
  in their existing runtimes.

---

## Migration Plan

- Add the `record_family` subpackage and redirect ADR/DEC metadata, code-link, artifact, and
  integrity runtimes to it.
- Add the symmetry quality command and policy step.
- Update docs and generated inventories.
- Validate with focused tests, docs gates, and fast policy.

---

## Open Questions

- None.
