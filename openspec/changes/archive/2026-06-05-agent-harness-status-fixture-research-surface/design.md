# Design: agent-harness-status-fixture-research-surface

---

## Context

Agent harness status report fixtures write a minimal synthetic repository before projecting the
machine-readable harness map. Because map validation reads the declared research entrypoint, the
fixture must include the same path shape as a valid repository.

---

## Goals / Non-Goals

**Goals:**

- Keep the open-residue status report fixture valid under harness map validation.
- Keep invalid-map behavior covered by the existing invalid source map scenario.

**Non-Goals:**

- Change production status report behavior.
- Broaden `docs/studies` authority.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Change proposal, tasks, design, and delta spec lifecycle.

- Repo-local extensions retained:

  - Agent harness surface-map validation and status report fixture contracts.

- Rejected parallel workflow:

  - Adding a validator exception for tests would hide repository path drift instead of making the
    fixture match the map authority.

---

## Decisions

- Extend the fixture with `docs/studies/README.md` because the map validator already treats that
  path as map-declared authority input.

---

## Risks / Trade-offs

- A fixture-only change can mask a future production requirement if the map authority grows again;
  focused tests still exercise validation failure when required surfaces are missing.

---

## Migration Plan

- No migration is required.

---

## Open Questions

- None.
