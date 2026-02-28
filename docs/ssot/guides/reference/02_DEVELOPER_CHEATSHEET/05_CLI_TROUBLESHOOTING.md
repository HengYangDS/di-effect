# CLI Troubleshooting

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**: [../02_DEVELOPER_CHEATSHEET.md](../02_DEVELOPER_CHEATSHEET.md)

- Config precedence: CLI options > env vars > config file > defaults.

- Non-interactive output: set `RICH_DISABLE=1` to force stdlib logging. See Environment Flags in
  [05_RUNBOOK_REGISTRY.md](05_RUNBOOK_REGISTRY.md).

- Reference: [08_CLI_CONFIG_PRECEDENCE.md](08_CLI_CONFIG_PRECEDENCE.md).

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

---
