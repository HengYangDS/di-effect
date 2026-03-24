# Lint Policy Rules

This folder stores versioned lint policy artifacts (baselines and custom rules) that are not tool
configs.

---

## Layout

- `baselines/ty-baseline.json`: ty static type-check baseline for fail-on-new governance.
- `baselines/pydoclint-baseline.json`: pydoclint baseline for docstring signature checks.
- `baselines/vale-baseline.json`: Vale baseline for prose lint.
- `module_layout.schema.json`: Section ordering schema for module layout checks.
- `vale/styles/project/`: Vale style rules (Terms, Weasel).
- `vale/styles/project_strict/`: Determinism rules applied to rules/ and SSOT reference docs.

Configs live under `.config/lint/{python,markdown,prose}/` and `pyproject.toml`. The markdownlint
config path is stable: `.config/lint/markdown/.markdownlint-cli2.yaml`.

---

## Runbook

- Refresh baselines: RUN-100, RUN-101.
