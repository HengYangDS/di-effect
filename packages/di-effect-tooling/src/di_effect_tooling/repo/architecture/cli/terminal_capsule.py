"""Terminal architecture agent-capsule CLI.

Responsibility: write or check the bounded terminal architecture capsule artifact.
Usage: invoke via ``di-effect repo architecture terminal-capsule``.
Boundary: CLI and artifact writing only; capsule semantics stay in architecture runtime.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime.command import run_local_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.contracts.options import false_option
from di_effect_tooling.cli.runtime.contracts.surface import check_option
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.cli.runtime.entrypoint import typer_app_main
from di_effect_tooling.repo.architecture.runtime.terminal.agent_capsule import (
    build_terminal_agent_capsule,
)
from di_effect_tooling.repo.architecture.runtime.terminal.agent_capsule import (
    validate_terminal_agent_capsule,
)
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_OUTPUT = Path('var/reports/architecture/terminal-agent-capsule.json')
_ERROR_EXIT_CODE = 2

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Write the bounded terminal architecture agent capsule.', add_completion=False
)

_OUTPUT_OPTION = typer.Option(
    DEFAULT_OUTPUT,
    '--output',
    help='Capsule JSON output path.',
)

_CHECK_OPTION = check_option(help_text='Validate the capsule without writing it.')

_PRINT_JSON_OPTION = false_option(
    '--print-json',
    help='Print the capsule JSON payload to stdout.',
)


@app.command('run')
def run_command(
    ctx: typer.Context,
    *,
    output: Path = _OUTPUT_OPTION,
    check: bool = _CHECK_OPTION,
    print_json: bool = _PRINT_JSON_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Write the bounded terminal architecture agent capsule."""
    return run_local_prepared_command(locals(), runner=run)


# ============================================================================
# Public API
# ============================================================================


def run(args: RuntimeNamespace) -> int:
    """Run the terminal capsule command."""
    root = repo_root()
    payload = build_terminal_agent_capsule()
    issues = validate_terminal_agent_capsule(payload)
    if issues:
        for issue in issues:
            emit_line(f'ERROR: {issue}')
        return _ERROR_EXIT_CODE
    if bool(args.check):
        emit_line('Terminal architecture agent capsule passed.')
        return 0
    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = root / output_path
    write_json_document(
        output_path,
        payload,
        indent=2,
        sort_keys=True,
        ensure_ascii=True,
        default=str,
        ensure_parent=True,
    )
    if bool(args.print_json):
        typer.echo(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True, default=str))
    else:
        emit_line(f'Wrote terminal architecture agent capsule: {output_path}')
    return 0


def main(argv: list[str] | None = None) -> int:
    """Run the CLI app."""
    return typer_app_main(app, argv=argv)
