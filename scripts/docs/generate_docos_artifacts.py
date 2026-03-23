"""Generate DocOS machine artifacts: catalog.json + agent_manifest.json.

Usage::

    python scripts/docs/generate_docos_artifacts.py [--root .]
"""

from __future__ import annotations

import logging
from pathlib import Path

import typer

from di_effect_tooling.docs.catalog import generate_catalog
from di_effect_tooling.docs.manifest import generate_agent_manifest

logger = logging.getLogger(__name__)
app = typer.Typer(add_completion=False)


@app.command()
def main(
    root: Path = typer.Option(Path("."), help="Repository root."),
) -> None:
    """Generate catalog.json and agent_manifest.json from DocOS control-plane files."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    catalog_path = generate_catalog(root)
    logger.info("catalog: %s", catalog_path)

    manifest_path = generate_agent_manifest(root)
    logger.info("manifest: %s", manifest_path)

    logger.info("DocOS artifact generation complete.")


if __name__ == "__main__":
    app()
