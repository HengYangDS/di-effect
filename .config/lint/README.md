# Lint Configs

Centralized linting and formatting configs used by repo tooling and pre-commit hooks.

---

## Role

- **Role**: Source configuration (curated inputs).
- **Consumers**: pre-commit hooks, package-owned quality CLIs, and policy gates.

---

## Layout

Lint configs are organized by domain-specific subdirectories.

### Python ([`.config/lint/python/`](python/README.md))

- [`README.md`](python/README.md): Entry point for Python lint configs.
- [`bandit.toml`](python/bandit.toml): Bandit config (`di_effect_tooling.lint.cli.bandit`).
- [`import-linter.ini`](python/import-linter.ini): Import Linter config
  (`di_effect_tooling.lint.cli.import_linter`).
- [`docstr-coverage.yaml`](python/docstr-coverage.yaml): Docstring coverage config
  (`di_effect_tooling.python.cli.docstr_coverage`).
- [`docstr-coverage-strict.yaml`](python/docstr-coverage-strict.yaml): Strict docstring coverage
  (changed-only policy).

### Markdown ([`.config/lint/markdown/`](markdown/README.md))

- [`README.md`](markdown/README.md): Entry point for Markdown lint configs.
- [`.markdownlint-cli2.yaml`](markdown/.markdownlint-cli2.yaml): markdownlint config
  (`di-effect docs check quality markdown-lint`).
- [`mermaid.json`](markdown/mermaid.json): Mermaid CLI config
  (`di-effect docs check quality mermaid-render`).
- [`mdformat.toml`](markdown/mdformat.toml): mdformat config
  (`di_effect_tooling.docs.quality.markdown.formatting`), with explicit extensions/codeformatters to
  avoid environment drift.

### Prose ([`.config/lint/prose/`](prose/README.md))

- [`README.md`](prose/README.md): Entry point for prose lint configs.
- [`codespell.ini`](prose/codespell.ini): codespell config (pre-commit codespell hook).
- [`vale.ini`](prose/vale.ini): Vale config (styles in
  [`rules/lint/vale/styles/`](../../rules/lint/vale/styles/);
  [`project_strict`](../../rules/lint/vale/styles/project_strict/) applies to
  [`rules/`](../../rules/) and [`docs/guides/reference/`](../../docs/guides/reference/)).

### YAML ([`.config/lint/yaml/`](yaml/README.md))

- [`README.md`](yaml/README.md): Entry point for YAML lint configs.
- [`yamllint.yaml`](yaml/yamllint.yaml): yamllint rules (document-start disabled, 500-col warning,
  consistent seq indentation, relaxed truthy).
- [`spectral.yaml`](yaml/spectral.yaml): minimal Spectral ruleset to validate JSON/YAML files as
  draft-07 JSON Schema (used by the `spectral` pre-commit hook on
  [`resources/schema/`](../../resources/schema/) with pinned `@stoplight/spectral-cli` version).
- JSON schema validation also runs via `check-jsonschema` (pre-commit) against
  [`resources/schema/`](../../resources/schema/) `*.json` with the draft-07 metaschema.

### TOML ([`.config/lint/toml/`](toml/README.md))

- [`README.md`](toml/README.md): Entry point for TOML lint configs.
- [`taplo.toml`](toml/taplo.toml): taplo format/lint config (2-space indent, 100-col width, no key
  reorder). Readability-first profile keeps multi-element arrays multiline and normalizes inline
  table readability while preserving stable key order.
- [`format-style.toml`](toml/format-style.toml): Global formatting profile SSOT (shared
  Python/JSON/YAML/TOML/LF rules). Includes markdown/yaml readability keys that are validated
  against Ruff, mdformat, markdownlint, and yamllint configs by package-owned format-style checks.
  Contains a principle layer (`[principles]`) for cross-tool readability/maintainability goals.

### Secrets (`.gitleaksignore`)

- Secrets scanning uses gitleaks via pre-commit (default rules). False positives can be ignored by
  adding the finding fingerprint to [`.gitleaksignore`](../../.gitleaksignore) at repo root (one per
  line, `#` comments allowed). Prefer removing or rotating secrets instead of ignoring. CI gitleaks
  jobs upload `var/reports/gitleaks/` logs as artifacts for audit.

---

## Baselines and Styles

- Retired baselines mean zero grandfathered debt; lint policy rules live under
  [`rules/lint/`](../../rules/lint/README.md).
- Python style linting is Ruff-owned. Standalone flake8 config files and runners are retired; Ruff
  `flake8-*` names may appear only as Ruff rule-family selectors or Ruff-owned configuration tables.
- Vale styles live under [`rules/lint/vale/styles/`](../../rules/lint/vale/styles/).
- Docstring lint config lives in [`pyproject.toml`](../../pyproject.toml) under `tool.pydoclint`.
- Docstring style is Google, enforced by ruff + pydoclint.

---

## Notes

- Pre-commit config lives at repo root: [`.pre-commit-config.yaml`](../../.pre-commit-config.yaml).
- Markdown/prose guides: [`markdown/README.md`](markdown/README.md),
  [`prose/README.md`](prose/README.md).
- Docstrings guidance: [`python/README.md`](python/README.md).
- Mode-specific policy-gate scheduling and Python lint scopes are configured in
  [`.config/tooling/repo/lint_gates.toml`](../tooling/repo/lint_gates.toml) (`[policy_gates]`,
  `[python_quality]`).
- Quality-tooling inventory outputs and policy scheduling are configured in
  [`.config/tooling/repo/lint_gates.toml`](../tooling/repo/lint_gates.toml) (`[quality_inventory]`).
