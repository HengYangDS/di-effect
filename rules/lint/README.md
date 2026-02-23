# Lint Policy Rules

This folder stores versioned lint policy artifacts (baselines and custom rules) that are not tool
configs.

## Layout

- `baselines/pydoclint-baseline.json`: pydoclint baseline for docstring signature checks.
- `baselines/vale-baseline.json`: Vale baseline for prose lint.
- `module_layout.schema.json`: Section ordering schema for module layout checks.
- `vale/styles/project/`: Vale style rules (Terms, Weasel).

Configs live under `.config/lint/` and `pyproject.toml`.

---

## Runbook

- Refresh baselines: RUN-100, RUN-101.
