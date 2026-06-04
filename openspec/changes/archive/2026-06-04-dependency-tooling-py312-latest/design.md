# Design: Dependency And Tooling Py312 Latest

---

## Context

Dependency truth is spread across package metadata, generated package requirements, optional group
requirements, dev locks, pre-commit hook revisions, Dockerfiles, compose files, CI templates, and
MCP catalog projections. The repo already has generation and validation commands for most of these
surfaces, so the safest design is to update the existing SSOTs and regenerate their projections.

---

## Goals / Non-Goals

**Goals:**

- Keep Python 3.12+ supported dependency declarations on current stable versions where the resolver
  allows it.
- Keep external tooling pins aligned across pre-commit, CI, Dockerfiles, compose stacks, npm-backed
  tools, and MCP catalog projections.
- Preserve documented compatibility exceptions with resolver or manifest evidence.

**Non-Goals:**

- Change provider topology or replace local runtime stacks.
- Publish task or integration branches.
- Relax the repo policy that generated files must match their SSOT.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change artifacts under `openspec/changes/<slug>/`.
  - Existing live capability specs for `runtime-readiness` and `mcp-configuration-governance`.

- Repo-local extensions retained:

  - `di-effect repo requirements ...` generation checks.
  - `di-effect workspace mcp sync-pkgdata` and `di-effect workspace mcp sync-examples`.
  - Repo-local pre-commit and governance gates.

- Rejected parallel workflow:

  - A separate dependency upgrade ledger was not added because package metadata, requirements
    generation, MCP catalog, and OpenSpec delta artifacts already cover the needed evidence.

---

## Decisions

- Update existing SSOTs first, then regenerate projections, so generated files do not become
  independent authority surfaces.
- Keep exact pins for repo tooling where repeatability matters, but move those pins to the latest
  stable versions verified by upstream metadata.
- Retain compatibility exceptions only when the resolver or image registry proves latest stable is
  not usable as of 2026-06-05.

---

## Risks / Trade-offs

- Broad version movement can expose upstream behavior changes: mitigate with targeted unit tests,
  generated-file checks, compose config validation, registry metadata checks, and fast pre-commit.
- Docker image availability can differ by mirror: mitigate by checking manifests for upgraded image
  tags and leaving DataHub runtime tags pinned where required setup images are missing.

---

## Migration Plan

- Update Python, pre-commit, Docker, compose, npm, and MCP version declarations.
- Regenerate requirements, locks, package requirements, MCP pkgdata, MCP examples, and npm
  lockfiles.
- Run targeted tests, generated-file checks, compose config checks, old-version scans, and fast
  pre-commit validation.

---

## Open Questions

- None.
