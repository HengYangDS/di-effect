# CLI Troubleshooting

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Developer Cheat Sheet](../02_DEVELOPER_CHEATSHEET.md)

- Config precedence: CLI options > env vars > config file > defaults.

- Non-interactive output: set `RICH_DISABLE=1` to force stdlib logging. See Environment Flags in
  [Runbook Registry](../05_RUNBOOK_REGISTRY.md).

- Reference: [CLI Config Precedence](../08_CLI_CONFIG_PRECEDENCE.md).

- Template:
  `di-effect doctor config --template --script scripts/run/run_policy.py --config-section policy`.

- Export:
  `di-effect doctor config --export --script scripts/run/run_policy.py --export-output var/config/policy.resolved.toml`.

- Plugin health: `di-effect doctor plugins --check` for a non-zero exit on failures.

- Plugin debug: `di-effect doctor plugins --verbose` or `--json` for structured output.

- Graph export: `di-effect doctor graph --strong-only` for strong edges only.

- Graph summary: `di-effect doctor graph --edges-summary` for strong/lazy counts.

- Plan cache: `di-effect doctor plan` (`--json`, `--check`, `--prune`, `--prune-strict`, `--filter`,
  `--export`, `--import`).

- Gate list: `python -m scripts.run.run_policy --list` for a dry-run view of policy gates (`--json`
  for machine-readable output).

- Bootstrap:

  ```bash
  di-effect init --script scripts/run/run_policy.py --config var/config/policy.toml --config-section policy
  ```

- Preview: add `--dry-run` to `di-effect init` before writing; add `--force` to overwrite.
