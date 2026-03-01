# CLI Config

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [DI+Effect Framework - Quick Reference](../01_QUICK_REFERENCE.md)

- Precedence: CLI options > env vars > config file > defaults.

- Non-interactive output: set `RICH_DISABLE=1` to force stdlib logging. See Environment Flags in
  [Runbook Registry](../05_RUNBOOK_REGISTRY.md).

- Details: [CLI Config Precedence](../08_CLI_CONFIG_PRECEDENCE.md).

- Template:

  ```bash
  di-effect doctor config --template --script scripts/run/run_policy.py --config-section policy
  ```

- Scaffold:

  ```bash
  di-effect init --script scripts/run/run_policy.py --config var/config/policy.toml --config-section policy
  ```

- Export:

  ```bash
  di-effect doctor config --export --script scripts/run/run_policy.py --export-output var/config/policy.resolved.toml
  ```
