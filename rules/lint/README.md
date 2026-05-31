# Lint Policy Rules

This folder stores lint schemas and custom prose rules. It does not store accepted-debt baselines.

---

## Contract

| Field     | Resolution                                                                                                                               |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [Rules System](../README.md), [`module_layout.schema.json`](module_layout.schema.json), Vale rules, `.config/lint/`, and runbooks.       |
| Trigger   | A lint schema, custom prose rule, formatting rule, debt policy, or lint-governed source layout changes.                                  |
| Action    | Update the owning schema/style/config, keep debt explicit in machine policy when allowed, and remove diagnostics instead of hiding them. |
| Evidence  | Lint/schema checks, markdown/style gates, rule-surface gates, and the runbook command named by the changed lint surface.                 |
| Stop      | Recreated baseline files, prose-only waivers, tool-config drift, hidden exceptions, or lint changes without the owning check evidence.   |

---

## Layout

- [`module_layout.schema.json`](module_layout.schema.json): section ordering, thresholds, governed
  contexts, name-shape limits, and narrow import-time call allowances for module layout checks.
- Module-layout normalization owns section ordering, divider spacing, package-boundary text, and
  fixed-point drift only. Import grouping belongs to ruff/isort, and ordinary code-block whitespace
  belongs to the Python formatter plus `di-effect repo check layout python-blank-lines`.
- [`vale/styles/project/`](vale/styles/project/): Vale style rules for general prose.
- [`vale/styles/project_strict/`](vale/styles/project_strict/): deterministic wording rules for
  rules and SSOT reference docs.

Tool configs live under [`.config/lint/`](../../.config/lint/README.md) and
[`pyproject.toml`](../../pyproject.toml). The markdownlint config path is stable:
[`.config/lint/markdown/.markdownlint-cli2.yaml`][config-markdownlint].

---

## Debt Policy

- Tracked lint baselines are retired.
- Missing default baselines mean zero accepted debt.
- Do not recreate `rules/lint/baselines/` files to make a gate pass.
- Fix diagnostics, tighten the rule, or move a documented exception into the governed machine policy
  that owns it.

---

## Runbook

- Live checks: [RUN-90A](../../docs/guides/reference/runbook-registry.md#code-quality-local) and
  [RUN-99](../../docs/guides/reference/runbook-registry.md#code-quality-local).

[config-markdownlint]: ../../.config/lint/markdown/.markdownlint-cli2.yaml
