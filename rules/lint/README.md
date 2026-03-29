# Lint Policy Rules

This folder stores versioned lint policy artifacts (baselines and custom rules) that are not tool
configs.

---

## Layout

- [`module_layout.schema.json`](module_layout.schema.json): Section ordering schema for module
  layout checks.

- [`vale/styles/project/`](vale/styles/project/): Vale style rules (Terms, Weasel).
- [`vale/styles/project_strict/`](vale/styles/project_strict/): Determinism rules applied to
  rules/ and SSOT reference docs.

Configs live under [`.config/lint/`](../../.config/lint/README.md) and
[`pyproject.toml`](../../pyproject.toml). The markdownlint config path is stable:
[`.config/lint/markdown/.markdownlint-cli2.yaml`](../../.config/lint/markdown/.markdownlint-cli2.yaml).
Tracked `ty`, `vale`, and `pydoclint` baselines have been retired; missing default baselines now
mean zero debt.

---

## Runbook

- Live checks:
  [RUN-90A](../../docs/guides/reference/runbook-registry.md#code-quality-local) and
  [RUN-99](../../docs/guides/reference/runbook-registry.md#code-quality-local).
