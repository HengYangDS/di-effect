"""Check that every declared stable path exists on the file system.

Stable paths with ``freeze_level = "hard"`` must not be renamed or deleted.
Stable paths with ``freeze_level = "soft"`` or ``"name-only"`` must exist.

Usage::

    python -m scripts.checks.check_stable_path_integrity
    python -m scripts.checks.check_stable_path_integrity --stable-paths docs/_meta/stable_paths.toml
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_compat.toml import tomllib
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_STABLE_PATHS = Path('docs/_meta/stable_paths.toml')

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Check that every declared stable path exists on the file system.', add_completion=False
)

STABLE_PATHS_OPTION = typer.Option(
    _DEFAULT_STABLE_PATHS.as_posix(),
    '--stable-paths',
    help='Path to stable_paths.toml',
)


@app.command()
def run(
    ctx: typer.Context,
    stable_paths: str = STABLE_PATHS_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the stable path integrity check."""
    args = SimpleNamespace(stable_paths=stable_paths)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Public API
# ============================================================================


def _check_stable_path_integrity(
    root: Path = Path('.'),
    stable_paths_file: Path = _DEFAULT_STABLE_PATHS,
) -> List[str]:
    """Return list of violation messages (empty == pass)."""
    sp_file = root / stable_paths_file
    if not sp_file.is_file():
        return ['stable_paths file not found: {0}'.format(sp_file.as_posix())]

    data = tomllib.loads(sp_file.read_text('utf-8'))
    entries = data.get('stable_path', [])
    if not isinstance(entries, list):
        return ['stable_path key is not a list']

    violations: List[str] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        p = entry.get('path', '')
        freeze = entry.get('freeze_level', 'hard')
        full = root / p
        exists = full.is_file() or full.is_dir()
        if not exists:
            violations.append(f'{p}: missing (freeze_level={freeze})')

    return violations


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute the stable path integrity check."""
    violations = _check_stable_path_integrity(
        root=Path('.'),
        stable_paths_file=Path(args.stable_paths),
    )
    if violations:
        emit_check_failure_report(
            'Stable path integrity',
            rows=[('Stable paths file', Path(args.stable_paths).as_posix())],
            issues=violations,
            hint='restore missing stable paths or update the stable path registry only through approved governance',
        )
        return 1

    emit_check_success('Stable path integrity', detail='all declared stable paths exist')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
