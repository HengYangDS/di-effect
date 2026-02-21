"""Validate the policy registry TOML."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import package_src_paths
from scripts._shared._script_utils import repo_root
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Validate the policy registry TOML.', add_completion=False)

# Helpers


@app.command()
def run(
    ctx: typer.Context,
    path: Optional[str] = typer.Argument(None, help='Optional registry path.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(path=path)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args.path)


# ============================================================================
# Helpers
# ============================================================================


def _bootstrap_paths() -> None:
    """Bootstrap paths."""
    root = repo_root()
    sys.path.insert(0, str(root))
    for src_path in package_src_paths(root):
        sys.path.insert(0, str(src_path))


def _run(path: Optional[str]) -> int:
    """Run."""
    _bootstrap_paths()
    try:
        from di_effect_data.metadata_registry.loader import load_policy_registry
    except ImportError as exc:
        print(f'ERROR: unable to import policy registry loader: {exc}', file=sys.stderr)
        return 1

    try:
        registry = load_policy_registry(path)
    except (OSError, TypeError, ValueError) as exc:
        location = path or 'default registry'
        print(f'ERROR: failed to load {location}: {exc}', file=sys.stderr)
        return 1

    print(f'OK: policy registry version {registry.version}')
    print(f'Keys: {len(registry.keys)}')
    print(f'Profiles: {len(registry.profiles)}')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
