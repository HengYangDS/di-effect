# Design: Harden tools env SSOT and CLI sync

---

## Context

Tracked tool defaults, CLI surfaces, and generated CLI inventory content still drift in a few places. The repository already has SSOT-backed env resolution and generated-boundary conventions, but the remaining scripts and entrypoints do not all consume those capabilities consistently.

---

## Goals / Non-Goals

**Goals:**

- Route tracked tool defaults through canonical SSOT-backed env resolution.
- Extend policy checks so duplicated tracked env defaults are caught automatically.
- Keep CLI inventory sync constrained to the generated block while preserving authored runbook content.

**Non-Goals:**

- Rework the broader DocOS migration.
- Introduce tracked local secrets or machine-specific defaults.
- Rename existing public CLI commands.

---

## Decisions

- Use the existing env/default resolution helpers as the only tracked source for tool defaults instead of keeping parallel inline literals.
- Expand the config-layout policy surface to catch duplicated tracked env defaults across scripts and tool entrypoints.
- Treat CLI inventory output as a generated boundary and update only that block during sync.

---

## Risks / Trade-offs

- [Risk] Consolidating defaults can break callers that relied on inline literals. -> Mitigation: keep the resolved values backward-compatible and cover entrypoints with focused tests.
- [Risk] Generated-block sync can accidentally rewrite adjacent authored content. -> Mitigation: scope the sync logic to the explicit inventory markers only.

---

## Migration Plan

1. Replace duplicated tracked defaults with SSOT-backed env resolution in the affected scripts and tools.
1. Extend the policy checks and CLI surfaces to match the standard framework.
1. Regenerate the affected completions or inventory output and verify the fast policy lane.
