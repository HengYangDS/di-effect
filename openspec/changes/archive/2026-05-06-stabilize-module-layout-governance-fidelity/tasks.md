# Tasks: stabilize-module-layout-governance-fidelity

---

## Status

- State: archived
- Progress: 15/15 completed
- Last Updated: 2026-05-06

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the scope focuses on governance-tool fidelity rather than mass-fixing all live
  module debt.
- [x] 0.2 Route the change to `proof-baseline`.
- [x] 0.3 Record the cross-tool design decisions and rejected parallel workflow.

---

## Implementation

- [x] 1.1 Update module-layout schema aliases, context targeting, and bootstrap call exceptions.
- [x] 1.2 Make module-layout structure checks recognize sanctioned bootstrap preambles.
- [x] 1.3 Route `scaffold_section_headers` to module-layout normalization for governed Python files.
- [x] 1.4 Update SSOT guidance and focused regression tests for the new behavior.
- [x] 1.5 Introduce dedicated package-owned CLI context targeting without relaxing entrypoint-style
  CLI/Main rules.
- [x] 1.6 Normalize package-owned command facades so Typer bindings live in `CLI` and `__main__`
  guards live in `Entrypoint`.

---

## Validation

- [x] 2.1 Run focused pytest for module-layout rules, policy helpers, and scaffolding routing.
- [x] 2.2 Re-run the changed-only module-layout scan and confirm the bootstrap/alias noise drops.
- [x] 2.3 Run `openspec validate --changes` and `git diff --check`.
- [x] 2.4 Re-run the full module-layout scan and confirm package-owned CLI issues shift from library
  false positives into `package_cli` real debt.
- [x] 2.5 Re-run the full module-layout scan after package-cli normalization and confirm
  `package_cli` debt drops to zero in round4 evidence.

---

## Closeout

- [x] 3.1 Archive the active change after integration and full validation.
