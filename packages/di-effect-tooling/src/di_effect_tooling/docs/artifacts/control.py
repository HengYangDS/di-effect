"""DocOS artifact control CLI.

Responsibility: expose package-owned catalog and manifest generation as one CLI surface.
Usage: invoke from the stable script wrapper or focused package CLI tests.
Boundary: CLI option binding and artifact orchestration only; catalog and manifest rendering stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import logging
from collections.abc import Sequence
from pathlib import Path

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime.command import build_single_command_entrypoint
from di_effect_tooling.cli.runtime.command import run_local_prepared_command
from di_effect_tooling.cli.runtime.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime.contracts.surface import check_option
from di_effect_tooling.cli.runtime.entrypoint import typer
from di_effect_tooling.docs.artifacts.catalog import generate_catalog
from di_effect_tooling.docs.artifacts.catalog import render_catalog
from di_effect_tooling.docs.artifacts.fact_ledger import generate_fact_ledger
from di_effect_tooling.docs.artifacts.fact_ledger import render_fact_ledger
from di_effect_tooling.docs.artifacts.manifest import generate_agent_manifest
from di_effect_tooling.docs.artifacts.manifest import render_agent_manifest

# ============================================================================
# Types and Constants
# ============================================================================

logger = logging.getLogger(__name__)
CATALOG_OUTPUT_PATH = Path('docs/_meta/catalog.json')
MANIFEST_OUTPUT_PATH = Path('docs/_meta/agent_manifest.json')
FACT_LEDGER_OUTPUT_PATH = Path('docs/_meta/fact_ledger.json')

# ============================================================================
# CLI
# ============================================================================

ROOT_OPTION = typer.Option(
    Path(),
    '--root',
    help='Repository root.',
)
CHECK_OPTION = check_option(
    help_text='Check that DocOS artifacts are up to date.',
)

# ============================================================================
# Public API
# ============================================================================


def command(
    ctx: typer.Context,
    root: Path = ROOT_OPTION,
    check: bool = CHECK_OPTION,
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate catalog.json and agent_manifest.json from DocOS control-plane files."""
    exit_code = run_local_prepared_command(
        locals(),
        runner=run,
        script_path=_entrypoint_script_path(),
    )
    if exit_code != 0:
        raise typer.Exit(code=exit_code)
    return 0


def run(args: DynamicValue) -> int:
    """Execute DocOS artifact generation or drift checking."""
    root_path = Path(args.root)
    if bool(args.check):
        catalog_path = _resolve_output_path(root_path, CATALOG_OUTPUT_PATH)
        manifest_path = _resolve_output_path(root_path, MANIFEST_OUTPUT_PATH)
        fact_ledger_path = _resolve_output_path(root_path, FACT_LEDGER_OUTPUT_PATH)
        catalog_changed = _check_artifact(catalog_path, render_catalog(root_path))
        manifest_changed = _check_artifact(manifest_path, render_agent_manifest(root_path))
        fact_ledger_changed = _check_artifact(
            fact_ledger_path,
            render_fact_ledger(root_path),
        )
        if catalog_changed or manifest_changed or fact_ledger_changed:
            return 1
        logger.info('DocOS artifacts are up to date.')
        return 0

    catalog_path = generate_catalog(root_path)
    logger.info('catalog: %s', catalog_path)

    fact_ledger_path = generate_fact_ledger(root_path)
    logger.info('fact-ledger: %s', fact_ledger_path)

    manifest_path = generate_agent_manifest(root_path)
    logger.info('manifest: %s', manifest_path)

    logger.info('DocOS artifact generation complete.')
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_output_path(root: Path, output_path: Path) -> Path:
    return output_path if output_path.is_absolute() else root / output_path


def _check_artifact(path: Path, expected: str) -> bool:
    current = read_text(path, encoding='utf-8') if path.is_file() else ''
    if current == expected:
        return False
    emit_line(f'Out of date: {path}')
    return True


# ============================================================================
# Module State
# ============================================================================

app, _run_command, _entrypoint_script_path = build_single_command_entrypoint(
    app_help='Generate DocOS machine artifacts.',
    command=command,
    default_script_path=Path(__file__),
)

# ============================================================================
# Main
# ============================================================================


def main(
    argv: Sequence[str] | None = None,
    *,
    entrypoint_path: Path | None = None,
) -> int:
    """CLI entrypoint."""
    return _run_command(argv=argv, entrypoint_path=entrypoint_path)
