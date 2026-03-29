# Python Lint

Configs for Python-focused linting and architecture checks.

---

## Role

- **Role**: Source configuration (curated inputs).
- **Consumers**: pre-commit + policy gates
  ([RUN-01](../../../docs/guides/reference/runbook-registry.md#policy--quality-gates))

  - direct runbook commands.

---

## Files

- [`bandit.toml`](bandit.toml): Bandit config (`scripts.run.run_bandit`).
- [`import-linter.ini`](import-linter.ini): Import Linter config (`scripts.run.run_import_linter`).
- [`docstr-coverage.yaml`](docstr-coverage.yaml): Docstring coverage config (`scripts.run.run_docstr_coverage`).
- [`docstr-coverage-strict.yaml`](docstr-coverage-strict.yaml): Strict docstring coverage config
  for changed-only policy.

- Docstring lint config lives in [`pyproject.toml`](../../../pyproject.toml) under
  `tool.pydoclint`.

- No tracked `pydoclint` baseline remains in-repo.

---

## Docstring Toolchain

- Reformat: docformatter (`scripts.run.run_docformatter`), config in
  [`pyproject.toml`](../../../pyproject.toml) under `tool.docformatter`.

- Style lint: ruff pydocstyle/pydoclint (`python -m ruff check`), Google convention.
- Signature lint: pydoclint (`scripts.run.run_pydoclint`), Google style without a tracked baseline.
- Coverage: docstr-coverage (`scripts.run.run_docstr_coverage`).

Strictness notes:

- Google style is enforced end-to-end (ruff pydocstyle + pydoclint).
- Pydoclint validates argument/return/yield consistency and style match.
- Docstring coverage remains policy-gated (target: 95%+).
- Changed-only policy uses strict docstring coverage for code changes (public-only).
- Private helper docstring rules are enforced via the module layout check for scripts/tools/examples.
- Policy-gate scheduling for `import-linter` / `bandit` / `pip-audit` is configured in
  [`.config/tooling/repo/lint_gates.toml`](../../tooling/repo/lint_gates.toml)
  (`[policy_gates]`), not hardcoded in scripts.

- Python quality scopes used by policy (ruff/docstrings/py36 roots) are configured in
  [`.config/tooling/repo/lint_gates.toml`](../../tooling/repo/lint_gates.toml)
  (`[python_quality]`).

- Quality-tooling inventory artifact paths and execution modes are configured in
  [`.config/tooling/repo/lint_gates.toml`](../../tooling/repo/lint_gates.toml)
  (`[quality_inventory]`).

---

## Runbook

- Policy gate: [RUN-01](../../../docs/guides/reference/runbook-registry.md#policy--quality-gates).
