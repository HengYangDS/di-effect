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

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.catalog import generate_catalog
from di_effect_tooling.docs.manifest import generate_agent_manifest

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


@app.command()
def generate(
    ctx: typer.Context,
    root: Path = ROOT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> None:
    """Generate catalog.json and agent_manifest.json from DocOS control-plane files."""
    args = SimpleNamespace(root=root)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )

    root_path = Path(args.root)

    catalog_path = generate_catalog(root_path)
    logger.info('catalog: %s', catalog_path)

    manifest_path = generate_agent_manifest(root_path)
    logger.info('manifest: %s', manifest_path)

    logger.info('DocOS artifact generation complete.')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
