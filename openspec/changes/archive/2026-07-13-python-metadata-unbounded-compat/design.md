# Design: Remove Python Package Metadata Upper Bounds

---

## Context

project.requires-python is packaging support metadata, while tool.di_effect.python.max is the
repository verification-matrix maximum proven on 2026-07-13. The existing \<3.15 metadata cap conflates the two and
leaves the Python epoch read model treating a missing cap as a defect.

---

## Goals / Non-Goals

**Goals:**

- Make every project declaration state >=3.12 with no upper bound.
- Make the epoch report pass only when root and package declarations have no upper bound.
- Preserve the 3.12/3.13/3.14 matrix executed on 2026-07-13 as separately explicit and tested
  verification evidence.
- Generate the requirements projection only through di-effect repo requirements dev.

**Non-Goals:**

- Do not broaden the 2026-07-13 verified-matrix claim beyond 3.14.
- Do not remove dependency-local markers without resolver evidence.
- Do not alter hosted workflows or contact GitLab.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - The official proposal, delta-spec, validation, and archive lifecycle.

- Repo-local extensions retained:

  - runtime-readiness as the single live capability owner.
  - The Python epoch read model and repository requirements generator as local proof surfaces.

- Rejected parallel workflow:

  - A separate package-metadata capability would duplicate runtime support authority; metadata and
    matrix interpretation are one stable runtime-readiness invariant.

---

## Decisions

- requires-python carries only the durable lower bound >=3.12; no root/package declaration may
  include < or \<=.
- tool.di_effect.python.max = "3.14" remains unchanged and denotes the highest matrix member
  proven on 2026-07-13, not a packaging cap.
- Python epoch readiness reports named blockers for root/package metadata upper bounds, rather than
  whether a cap happens to include 3.14.
- Root dev requirement group markers cannot carry the obsolete repository-wide \<3.15 ceiling; a
  dependency-specific restriction remains only when its generated projection and resolver evidence
  require it.

---

## Risks / Trade-offs

- A future Python release is metadata-admitted before matrix proof exists. Reporting and CI continue
  to claim only the explicitly tested 3.12-3.14 set.
- Requirements regeneration can change projections. The canonical generator plus --check is the
  rollback-safe source of truth.

---

## Migration Plan

- Add failing readiness and requirements tests for unbounded support metadata.
- Change the owners, regenerate requirements, and rerun focused tests.
- Run the Python 3.12/3.13/3.14 matrix and validate/archive the change.
- Revert owner changes and regenerate requirements if verification fails.

---

## Open Questions

- None.
