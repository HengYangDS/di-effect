# di-effect-cli

CLI helpers and adapters for the di-effect ecosystem.

Dependencies:
- `typer`: CLI app framework
- `click`: Typer runtime dependency (version pinned for legacy Python)

Optional extras:
- `rich`: rich console output
- `tqdm`: progress bars

Usage:
- `di-effect doctor graph --factory module:build_injector`
- `di-effect doctor graph --json`
- `di-effect doctor graph --graph-json var/artifacts/graph.json`
- `di-effect doctor graph --mermaid var/artifacts/graph.mmd`
- `di-effect doctor graph --graph-json var/artifacts/graph.json --strong-only`
- `di-effect doctor graph --edges-summary`
- `di-effect doctor plan`
- `di-effect doctor plan --json`
- `di-effect doctor plan --check`
- `di-effect doctor plan --filter incompatible`
- `di-effect doctor plan --prune`
- `di-effect doctor plan --prune-strict`
- `di-effect doctor plan --export var/artifacts/plan_cache.json`
- `di-effect doctor plan --import var/artifacts/plan_cache.json`
- `di-effect doctor config --script scripts/run/run_policy.py --key evidence_dir --json`
- `di-effect doctor config --template --script scripts/run/run_policy.py --config-section policy`
- `di-effect doctor config --export --script scripts/run/run_policy.py --export-output var/config/policy.resolved.toml`
- `di-effect init --script scripts/run/run_policy.py --config var/config/policy.toml --config-section policy`
- `di-effect init --dry-run --plugin-name myplugin`
- `di-effect init --force --plugin-name myplugin`

Plugin discovery:
- Entry point group: `di_effect_cli.plugins`
- Each entry point must expose a Typer app or a callable returning one.
- Entry point name becomes the subcommand (for example, `di-effect myplugin`).

Entry point example (pyproject.toml):
```toml
[project.entry-points."di_effect_cli.plugins"]
myplugin = "my_pkg.cli:app"
```

Inspect plugin status:
- `di-effect doctor plugins`
- `di-effect doctor plugins --json`
- `di-effect doctor plugins --check`
- `di-effect doctor plugins --verbose`
- `--verbose` includes manifest metadata when the plugin exposes `manifest()`.
- `--check` fails on manifest validation errors and includes structured details in JSON output.
- Manifest schema helper: `di_effect_core.hooks.plugins.Manifest` / `manifest_schema_json()`.
