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

- [`bandit.toml`](bandit.toml): Bandit config (`di_effect_tooling.lint.cli.bandit`).
- [`import-linter.ini`](import-linter.ini): Import Linter config
  (`di_effect_tooling.lint.cli.import_linter`).
- [`docstr-coverage.yaml`](docstr-coverage.yaml): Docstring coverage config
  (`di_effect_tooling.python.cli.docstr_coverage`).
- [`docstr-coverage-strict.yaml`](docstr-coverage-strict.yaml): Strict docstring coverage config for
  changed-only policy.
- Docstring lint config lives in [`pyproject.toml`](../../../pyproject.toml) under `tool.pydoclint`.
- No tracked `pydoclint` baseline remains in-repo.
- No standalone flake8 config or runner is active. Ruff owns Python style linting, including
  Ruff-provided flake8-family rule namespaces such as `tool.ruff.lint.flake8-quotes`.

---

## Docstring Toolchain

- Reformat: docformatter (`di_effect_tooling.python.cli.docformatter`), config in
  [`pyproject.toml`](../../../pyproject.toml) under `tool.docformatter`.
- Style lint: ruff pydocstyle/pydoclint (`di-effect repo check quality ruff check`), Google
  convention.
- Signature lint: pydoclint (`di_effect_tooling.python.cli.pydoclint`), Google style across the
  configured repository Python code surface without a tracked baseline.
- Coverage: docstr-coverage (`di_effect_tooling.python.cli.docstr_coverage`) for the configured
  public API coverage surface.

Strictness notes:

- Do not add `.flake8`, `flake8.ini`, `flake8.cfg`, `flake8.toml`, or setup.cfg-based flake8
  configuration. Add or tune Ruff selectors in [`pyproject.toml`](../../../pyproject.toml) or
  [`ruff-strict.toml`](ruff-strict.toml) instead.
- Google style is enforced for structured docstrings (ruff pydocstyle + pydoclint).
- Short single-sentence docstrings may stay concise; pydoclint validates argument/return/yield
  consistency once a docstring becomes structured.
- Docstring signature lint and docstring coverage intentionally have separate scopes:
  `docstring_target_dirs` covers repository Python code surfaces, while
  `docstring_coverage_target_dirs` measures public API documentation coverage.
- Docstring coverage remains policy-gated (target: 95%+).
- Changed-only policy uses strict docstring coverage for code changes (public-only).
- Private helper docstring rules are enforced via the module layout check for package command
  surfaces, tools, and examples.
- Policy-gate scheduling for `import-linter` / `bandit` / `pip-audit` is configured in
  [`.config/tooling/repo/lint_gates.toml`](../../tooling/repo/lint_gates.toml) (`[policy_gates]`),
  not hardcoded in CLI implementation modules.
- Python quality scopes used by policy (ruff/docstrings/Python 3.12 roots) are configured in
  [`.config/tooling/repo/lint_gates.toml`](../../tooling/repo/lint_gates.toml) (`[python_quality]`).
- Inspect the live pydoclint policy with `di-effect repo check quality pydoclint --explain-policy`;
  this is the canonical explanation for why concise docstrings may stay short while structured
  Google docstrings must match code.
- Quality-tooling inventory artifact paths and execution modes are configured in
  [`.config/tooling/repo/lint_gates.toml`](../../tooling/repo/lint_gates.toml)
  (`[quality_inventory]`).
- The generated quality-tooling inventory records Ruff rule posture: selected rule families,
  explicit rule extensions, strict-profile extensions, ignored selectors, per-file ignores, preview
  enablement, and formatter/quote coupling.

---

## Runbook

- Policy gate: [RUN-01](../../../docs/guides/reference/runbook-registry.md#policy--quality-gates).
