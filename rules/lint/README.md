# Lint Policy Rules

This folder stores versioned lint policy artifacts (baselines and custom rules) that are not tool
configs.

---

## Layout

- `module_layout.schema.json`: Section ordering schema for module layout checks.
- `vale/styles/project/`: Vale style rules (Terms, Weasel).
- `vale/styles/project_strict/`: Determinism rules applied to rules/ and SSOT reference docs.

Configs live under `.config/lint/{python,markdown,prose}/` and `pyproject.toml`. The markdownlint
config path is stable: `.config/lint/markdown/.markdownlint-cli2.yaml`. Tracked `ty`, `vale`, and
`pydoclint` baselines have been retired; missing default baselines now mean zero debt.

---

## Runbook

- Live checks: RUN-90A and RUN-99.
