# Design: Data-Platform Support Topology

---

## Context

Data-platform examples already separate public entrypoints from private `_...` support packages in
most leaves. `feature_store/` was the main exception, with support packages named as if they were
public semantic leaves.

---

## Goals / Non-Goals

**Goals:**

- Keep feature-store support code private by physical name.
- Preserve the public feature-store entrypoint and payload contract.
- Add a topology test so new non-private support directories are intentional.

**Non-Goals:**

- Rework feature-store behavior or output payloads.
- Reclassify external runtime profile fixtures.
- Rename public data-platform leaves.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official archive`
  - `di-effect repo openspec official validate --all`

- Repo-local extensions retained:

  - examples integration tests for topology proof
  - `EXAMPLE_CATALOG` for public entrypoint ownership

- Rejected parallel workflow:

  - A second data-platform manifest is rejected; support topology can be proved from tracked paths
    and the existing public examples catalog.

---

## Decisions

- Rename only support packages that are not public entrypoint groups. `ingestion/connectors` and
  `ingestion/storage` remain public grouping directories because cataloged entrypoints live there.
- Keep `governance/external_runtime_profile` as a fixture root because it is documented by the
  data-platform spec as an external observe/advise profile fixture.

---

## Risks / Trade-offs

- Risk: internal imports can miss one renamed support package.
  Mitigation: run data-platform examples and focused tests after the move.

---

## Migration Plan

- Move support directories with `git mv`.
- Rewrite imports from `feature_store.model|runtime|workflow` to underscore package names.
- Add topology proof.

---

## Open Questions

- None.
