# Design: datafy-mapping-helper-usage-policy

---

## Context

The mapping-helper proof gate mixes two different responsibilities:

- AST traversal and violation detection logic
- repository rule inventory

The second category is the larger source of drift. Scan roots, repo-relative allowlists, helper
exception inventories, and operator guidance are governed facts. Keeping them inline forces the
checker module to act as both proof runtime and policy registry.

This change extracts only the governed inventory. The checker remains the stable proof lane and
keeps its Python AST logic.

---

## Goals / Non-Goals

**Goals:**

- Move mapping-helper rule inventory into one tracked policy file.
- Keep `check_mapping_helper_usage.py` as the stable proof entrypoint.
- Use an existing strict policy-loader pattern instead of inventing a new runtime.
- Reduce checker surface area without weakening diagnostics or hints.

**Non-Goals:**

- Building a generic policy engine for all checks.
- Rewriting mapping-helper enforcement into a new DSL.
- Changing unrelated governance-kernel or support-line code.

---

## Decisions

- `.config/tooling/repo/mapping_helper_usage.toml` is the only tracked authority for mapping-helper
  scan roots, allowlists, generic helper exceptions, TOML write markers, canonical writer helper
  inventory, text-handle open tuning, and operator hint text.
- `di_effect_tooling.repo.mapping_helper_usage_policy` will parse TOML strictly and expose typed,
  normalized constants and a cached policy object.
- Path:

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/text_boundary_usage.py
  ```

  will keep its current public constants and CLI entrypoint, but those constants become projections
  over the loaded policy instead of a local constant block.

- Config-layout governance will treat the new TOML file as a canonical tooling-repo policy surface.

---

## Risks / Trade-offs

- The policy file is still verbose because the current rule inventory is large. Mitigation: move
  data first, then converge policy shapes in a follow-up pass without entangling AST logic.
- Import-time policy loading means malformed overrides will fail fast. Mitigation: reuse the
  repository's strict policy-loader semantics and add focused tests.
- Keeping the checker's compatibility constants for now means some duplication remains between
  loader exports and script aliases. Mitigation: this is a deliberate transitional shape that
  minimizes proof-risk for the pilot slice.

---

## Migration Plan

- Author the tracked mapping-helper usage TOML with current inventory values.
- Add the typed loader module and targeted loader tests.
- Refactor `check_mapping_helper_usage.py` to import policy-backed constants.
- Register the new policy file in config-layout governance and update tests.
- Run focused proof validation for loader, checker, config-layout, and OpenSpec change integrity.
