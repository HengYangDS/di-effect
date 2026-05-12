# Tasks: Fix Hosted CI Bootstrap

---

## Status

- State: implemented
- Progress: 12/13 completed
- Last Updated: 2026-05-12

---

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Record design decisions for hosted CI bootstrap, local wrapper enforcement, and GitLab
      local changed-scope transport.

---

## Implementation

- [x] 1.1 Add hosted GitLab wrapper PATH bootstrap and explicit container Python binding.
- [x] 1.2 Add local wrapper guard against accidental system Python overrides.
- [x] 1.3 Preserve GitLab local host governance facts and pass fast-stage scope explicitly.
- [x] 1.4 Keep RepoOS ontology check mode from requiring ignored runtime JSON state.
- [x] 1.5 Add GitHub `act` command-plane, dependency, governance-facts, and git-baseline
      bootstrap.
- [x] 1.6 Frontload MCP service evidence for MCP-sensitive GitHub `act` fast scopes.
- [x] 1.7 Exclude local emulator runtime artifacts from governed changed scope.

---

## Validation

- [x] 2.1 Run targeted unit validation for CI emulation, pipeline planning, wrapper guard, and
      RepoOS ontology generation.
- [x] 2.2 Run final GitLab local fast validation after OpenSpec delta wiring.
- [ ] 2.3 Run final GitHub `act` fast validation after local emulator bootstrap hardening.
