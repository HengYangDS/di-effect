# Design: Stale Skill Activation Selector

---

## Context

Skill activation contracts are the repository's routing SSOT. The Node selector removal landed in
the runtime contract, but one `path_globs` entry still references `.node-version`.

---

## Goals / Non-Goals

**Goals:**

- Keep activation routing aligned with the tracked repository topology.
- Preserve the existing repository-infrastructure skill and all of its live coverage.

**Non-Goals:**

- Reintroduce a Node selector or alter Node 26 runtime semantics.
- Create a parallel skill ownership model.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - the standard change lifecycle and delta specification format.

- Repo-local extensions retained:

  - `.config/tooling/repo/skill_activation_contracts.toml` remains the activation-routing SSOT.

- Rejected parallel workflow:

  - an exception list for deleted paths would create a second routing authority and obscure stale
    contract residue.

---

## Decisions

- Delete only the obsolete glob from the existing primary skill row.
- Extend `agent-surface-contracts`, whose owner object is repository agent entrypoints and shared
  activation behavior; a selector correction does not require a new capability.

---

## Risks / Trade-offs

- A caller naming the deleted path will be unmatched. This is the correct fail-visible state because
  the path no longer represents a repository surface.

---

## Migration Plan

- Retain the already removed `.node-version` file state.
- Remove the stale glob, run activation checks, and archive the focused change with the parent
  closeout batch.

---

## Open Questions

- None.
