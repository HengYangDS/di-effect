# Design: Node 26 Runtime Contract

---

## Context

Runtime selection has two distinct responsibilities: Homebrew owns acquisition and global
latest-stable execution; the repository owns its minimum compatibility contract. A root
`.node-version` selector would introduce an unnecessary third chooser and activate a project-local
Mise runtime instead of the Homebrew Node 26 baseline.

---

## Goals / Non-Goals

**Goals:**

- State Node 26 through package metadata and explicit hosted-CI/bootstrap configuration.
- Keep GitLab source template as the owner of the generated `.gitlab-ci.yml` projection.
- Preserve the existing cache-first Node bootstrap and NodeSource fallback behavior.

**Non-Goals:**

- Do not make Mise a project or global runtime owner for this repository.
- Do not erase Node 24 until no external project selector still consumes it.
- Do not expand compatibility claims beyond Node 26 for this migration.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Official change creation, strict validation, and archive lifecycle.

- Repo-local extensions retained:

  - `runtime-readiness` owns repository runtime readiness; the generated GitLab projection remains
    derived from the tracked hosted template.

- Rejected parallel workflow:

- A separate Node-version registry or root selector would duplicate package and CI contracts and
  let shell selection drift again.

---

## Decisions

- `.node-version` is removed; the project accepts the Homebrew Node 26 execution baseline.
- LikeC4 root package and lock metadata require `>=26`, matching the explicit CI/bootstrap
  contract without constraining transitive dependency metadata.
- GitLab anchor names describe their role (`install_node`), not a release major; changing the
  template and regenerating `.gitlab-ci.yml` preserves source-before-projection.
- Node 26 validation uses the Homebrew execution owner and the installed LikeC4 state, producing
  Mermaid artifacts under `var/artifacts/likec4`; no global npm installation or tracked runtime
  state is created.

---

## Risks / Trade-offs

- Removing the selector stops Mise from participating in this repository. Homebrew Node 26 remains
  the verified execution owner; host-side retirement of the unused Mise Node 24 runtime is a
  separate zero-consumer migration.
- Node 26 could expose a LikeC4 runtime incompatibility. Actual Mermaid generation produces 29
  files, disproving that risk for the installed LikeC4 CLI and tracked models.

---

## Migration Plan

- Remove the selector; update metadata, source template, derived CI projection, documentation, and
  focused regression test atomically in the task worktree.
- Validate metadata agreement, CI projection parity, focused tests, and Node 26 LikeC4 generation.
- Integrate the task locally, then retire Mise Node 24 only after a host-level zero-consumer audit.

---

## Open Questions

- None for the canonical di-effect contract. Host retirement remains blocked on external selector
  convergence, not on this repository.
