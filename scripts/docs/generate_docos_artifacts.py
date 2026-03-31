"""Generate DocOS machine artifacts for the repository.

Responsibility: Materialize catalog and agent manifest artifacts from DocOS sources.
Usage: Run via the CLI to rebuild generated DocOS machine-readable outputs.
Boundary: Reads repo files and writes generated artifacts; no network access.
"""

# ============================================================================
# Imports
# ============================================================================

import logging
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.catalog import generate_catalog
from di_effect_tooling.docs.catalog import render_catalog
from di_effect_tooling.docs.manifest import generate_agent_manifest
from di_effect_tooling.docs.manifest import render_agent_manifest

# ============================================================================
# CLI
# ============================================================================

logger = logging.getLogger(__name__)
app = typer.Typer(help='Generate DocOS machine artifacts.', add_completion=False)

ROOT_OPTION = typer.Option(
    Path('.'),
    '--root',
    help='Repository root.',
)
CHECK_OPTION = typer.Option(
    False,
    '--check',
    help='Check that DocOS artifacts are up to date.',
)

CATALOG_OUTPUT_PATH = Path('docs/_meta/catalog.json')
MANIFEST_OUTPUT_PATH = Path('docs/_meta/agent_manifest.json')


@app.command()
def generate(
    ctx: typer.Context,
    root: Path = ROOT_OPTION,
    check: bool = CHECK_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate catalog.json and agent_manifest.json from DocOS control-plane files."""
    args = SimpleNamespace(root=root, check=check)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )

    exit_code = _run(SimpleNamespace(root=Path(args.root), check=bool(args.check)))
    if exit_code != 0:
        raise typer.Exit(code=exit_code)
    return 0


def _run(args: SimpleNamespace) -> int:
    """Execute DocOS artifact generation or drift checking."""
    root_path = Path(args.root)
    if bool(args.check):
        catalog_path = _resolve_output_path(root_path, CATALOG_OUTPUT_PATH)
        manifest_path = _resolve_output_path(root_path, MANIFEST_OUTPUT_PATH)
        catalog_changed = _check_artifact(catalog_path, render_catalog(root_path))
        manifest_changed = _check_artifact(manifest_path, render_agent_manifest(root_path))
        if catalog_changed or manifest_changed:
            return 1
        logger.info('DocOS artifacts are up to date.')
        return 0

    catalog_path = generate_catalog(root_path)
    logger.info('catalog: %s', catalog_path)

    manifest_path = generate_agent_manifest(root_path)
    logger.info('manifest: %s', manifest_path)

    logger.info('DocOS artifact generation complete.')
    return 0


def _resolve_output_path(root: Path, output_path: Path) -> Path:
    """Resolve one output path relative to the repository root."""
    return output_path if output_path.is_absolute() else root / output_path


def _check_artifact(path: Path, expected: str) -> bool:
    """Return whether one generated artifact differs from expected content."""
    current = read_text(path, encoding='utf-8', errors='replace') if path.is_file() else ''
    if current == expected:
        return False
    emit_line('Out of date: {0}'.format(path))
    return True


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
