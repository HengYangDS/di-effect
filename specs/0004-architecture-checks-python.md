# Python Architecture Checks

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

---

## Interfaces

- Config: `.config/lint/import-linter/import-linter.ini`.
- Import Linter runner: `scripts/run/run_import_linter.py`.
- Pyreverse runner: `scripts/run/run_pyreverse.py`.
- Grimp runner: `scripts/run/run_grimp.py`.

---

## Data Contracts

Not applicable. Outputs are lint results and Mermaid diagrams.

---

## Constraints

- Tooling runs on Python >= 3.10 (dev-only requirement).
- Import Linter config must remain minimal and MECE.
- Mermaid output must respect SSOT diagram rules.

---

## Risks

- False positives if contracts are too strict.
- Diagram generation noise if applied too broadly.

---

## Validation

- Import Linter passes on baseline contracts.
- Mermaid lint/render checks pass on generated diagrams.
- Grimp export generates JSON and optional Mermaid/GraphViz output when needed.

---

## Rollout

- Land tooling and minimal contracts.
- Expand contracts only after reviewing violations and SSOT alignment.
