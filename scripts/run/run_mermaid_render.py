"""Run Mermaid render checks with optional overrides."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import build_module_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_DEFAULTS = SimpleNamespace(
    root='docs',
    jobs=None,
    cache=None,
)

# ============================================================================
# CLI
# ============================================================================

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Files or directories to scan (defaults to --root).',
)

app = typer.Typer(help='Run Mermaid render checks.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    root: str = typer.Option(
        _DEFAULTS.root,
        '--root',
        help='Root directory to scan for Markdown files.',
    ),
    jobs: Optional[int] = typer.Option(
        _DEFAULTS.jobs,
        '--jobs',
        '-j',
        help='Override Mermaid render parallelism.',
    ),
    cache: Optional[bool] = typer.Option(
        _DEFAULTS.cache,
        '--cache/--no-cache',
        help='Enable/disable Mermaid render cache.',
    ),
    mermaid_config: Optional[str] = typer.Option(
        None,
        '--mermaid-config',
        help='Mermaid CLI config file path override.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
    paths: List[Path] = PATHS_ARGUMENT,
) -> int:
    """Run the command."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        root=root,
        jobs=jobs,
        cache=cache,
        mermaid_config=mermaid_config,
        paths=paths,
    )
    return _run(args)


def _run(args: SimpleNamespace) -> int:
    """Execute Mermaid render checks."""
    command = build_module_command(
        'scripts.checks.check_mermaid_render',
        '--root',
        args.root,
    )
    if args.jobs is not None:
        command.extend(['--jobs', str(args.jobs)])
    if args.cache is not None:
        command.append('--cache' if args.cache else '--no-cache')
    if args.mermaid_config:
        command.extend(['--mermaid-config', args.mermaid_config])
    if args.paths:
        command.extend([str(path) for path in args.paths])

    return run_labeled_command('Running Mermaid render checks', command, cwd=SCRIPT_ROOT)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
