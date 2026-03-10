---
id: SPEC-0004-architecture-checks-python
status: accepted
owner: unassigned
date: 2026-03-08
summary: Add an import-boundary check aligned with core/compat separation.
links:
  decision: decisions/active/0004-architecture-checks-python.md
  change: changes/archive/2026-02/2026-02-23-architecture-checks.md
ssot_refs: []
---

# Python Architecture Checks

## Summary

- Add an import-boundary check aligned with core/compat separation.

---

## Context

- The repo enforces dependency policy via `check_tier_dependencies.py`, but does not verify actual
  import usage in source files.
- Architecture diagrams are standardised on Mermaid.
- We need lightweight, repo-local checks that work with the existing toolchain.

---

## Goals

- Add an import-boundary check aligned with core/compat separation.
- Add a code-structure diagram generator that outputs Mermaid.
- Export Grimp import graphs to Mermaid/GraphViz for dependency review.
- Add dependency/call graph exports for deeper analysis.
- Add security and dependency audit checks for dev workflows.
- Add docstring coverage checks to track documentation completeness.
- Keep tooling reproducible and gated by existing lint/diagram rules.

---

## Non-Goals

- Replacing SSOT/ADR workflows.
- Enforcing full package-tier policy via import analysis (future work).
- Introducing new diagram grammars outside Mermaid.

---

## Scope

- Import Linter contract(s) for core compatibility boundaries and extension isolation.
- Pyreverse Mermaid diagram generation for code structure.
- Grimp import graph analysis with JSON + Mermaid/GraphViz export.
- Pydeps module dependency graphs (Dot output).
- Pyan call graphs (Dot/SVG/HTML output).
- Bandit and pip-audit checks for security/dependency audits.
- Docstr-coverage docstring coverage checks.

---

## Interfaces

- Config: `.config/lint/python/import-linter.ini`.
- Config: `.config/lint/python/bandit.toml`.
- Config: `.config/lint/python/docstr-coverage.yaml`.
- Import Linter runner: `scripts/run/run_import_linter.py`.
- Pyreverse runner: `scripts/run/run_pyreverse.py`.
- Grimp runner: `scripts/run/run_grimp.py`.
- Bandit runner: `scripts/run/run_bandit.py`.
- pip-audit runner: `scripts/run/run_pip_audit.py`.
- Docstr-coverage runner: `scripts/run/run_docstr_coverage.py`.
- Pydeps runner: `scripts/run/run_pydeps.py`.
- Pyan runner: `scripts/run/run_pyan.py`.

---

## Data Contracts

Not applicable. Outputs are lint results, JSON reports, and diagram artifacts.

---

## Alternatives

- No alternative was promoted to an accepted design record.

---

## Constraints

- Tooling runs on Python >= 3.10 (dev-only requirement).
- Import Linter config must remain minimal and MECE.
- Mermaid output must respect SSOT diagram rules.
- DOT outputs are stored under `var/` and rendered externally when needed.

---

## Risks

- False positives if contracts are too strict.
- Diagram generation noise if applied too broadly.
- Docstring coverage thresholds may need tuning.

---

## Acceptance Criteria

- Validation steps in `Validation` pass and satisfy the defined goals.

---

## Validation

- Import Linter passes on baseline contracts.
- Mermaid lint/render checks pass on generated diagrams.
- Grimp export generates JSON and optional Mermaid/GraphViz output when needed.
- Bandit and pip-audit run with repo defaults.
- Docstr-coverage runs with repo defaults.
- Pydeps and Pyan emit DOT artifacts when needed.

---

## Rollout

- Land tooling and minimal contracts.
- Expand contracts only after reviewing violations and SSOT alignment.

---

## Open Questions

- None.

---

## SpecKit Checkpoints

- Intake: capture context, goals, non-goals, and constraints.
- Shape: define scope, interfaces, data contracts, and risks.
- Validate: document validation steps and rollout checks.
- Deliver: record changes and update decisions or ADRs as needed.
