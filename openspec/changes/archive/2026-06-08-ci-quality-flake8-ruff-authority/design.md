# Design: ci-quality-flake8-ruff-authority-20260608

## Decision

Ruff remains the repository authority for Python style linting. Standalone flake8 is retired rather
than duplicated beside Ruff.

## Rationale

Ruff already covers the active style-lint role through the default lint lane, strict Ruff audit, and
advisory Ruff audit. The repository also uses Ruff compatibility namespaces such as
`tool.ruff.lint.flake8-quotes`; those names describe Ruff rule families, not an independent flake8
runtime.

Keeping flake8 out of the active CI surface avoids split configuration, duplicate diagnostics, and
different plugin-version behavior. If a future rule is only available through flake8, it should be
proposed as a new proof-baseline change with an explicit gap analysis rather than introduced through
an ungoverned config file.

## Enforcement

- `.config/tooling/repo/config_layout.toml` rejects common flake8 config filenames under
  `.config/lint/python`.
- Root layout remains closed, so `.flake8` and `setup.cfg` stay outside tracked root entrypoints.
- Unit tests assert both contracts.
- Documentation states the authority boundary so developers can distinguish Ruff flake8-family rules
  from standalone flake8.
