"""Check that CLI completion scripts are up to date."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import repo_root
from scripts._shared._tooling import build_module_command
from scripts._shared._tooling import run_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check CLI completion scripts.', add_completion=False)

OUTPUT_DIR_OPT = typer.Option(
    'var/artifacts/completions',
    '--output-dir',
    help='Completion output directory.',
)

SHELLS_OPT = typer.Option(
    None,
    '--shell',
    help='Shells to generate (repeat or comma-separated).',
)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='CLI script files or directories to limit completion checks.',
)


@app.command()
def run(
    ctx: typer.Context,
    output_dir: str = OUTPUT_DIR_OPT,
    shells: Optional[List[str]] = SHELLS_OPT,
    paths: List[Path] = PATHS_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(output_dir=output_dir, shells=shells, paths=paths)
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
# Helpers
# ============================================================================


def _run(args) -> int:
    """Run."""
    root = repo_root()
    output_root = Path(args.output_dir)
    use_check = _has_outputs(output_root)
    command = build_module_command(
        'scripts.generate.generate_completions',
        '--output-dir',
        args.output_dir,
    )
    if use_check:
        command.append('--check')
    if args.shells:
        for shell in args.shells:
            command.extend(['--shell', shell])
    if args.paths:
        for path in args.paths:
            command.append(str(path))
    result = run_command(command, cwd=root)
    return result.returncode


def _has_outputs(path: Path) -> bool:
    """Return whether outputs."""
    if not path.exists():
        return False
    return bool(iter_paths_by_glob(path, ['*'], limit=1))


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
