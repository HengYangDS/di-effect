#!/usr/bin/env python
"""Check for orphan markdown files not registered in the DocOS registry.

Scans all ``.md`` files under specified documentation zones and verifies that
each file has a corresponding entry in the registry TOML.  Files that exist on
disk but are absent from the registry are reported as orphans.

Exit codes:
    0 – no orphans found
    1 – at least one orphan detected
"""
# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # pragma: no cover
    import tomli as tomllib  # type: ignore[no-redef]

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.control_plane import iter_registry_documents

# ============================================================================
# Config
# ============================================================================

DEFAULT_REGISTRY = 'docs/_meta/registry.toml'
DEFAULT_ZONES: Tuple[str, ...] = ('docs/ssot',)

# Paths that are always exempt (relative to repo root).
EXEMPT_PREFIXES: Tuple[str, ...] = (
    'docs/_build/',
    'docs/_generated/',
    'docs/_static/',
    'docs/_templates/',
    'docs/api/',
    'docs/portal/',
)

EXEMPT_NAMES: Tuple[str, ...] = (
    'index.rst',
    'conf.py',
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Check for orphan markdown files not registered in the DocOS registry.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    registry: str = typer.Option(DEFAULT_REGISTRY, '--registry', help='Path to registry TOML.'),
    zones: Optional[List[str]] = typer.Option(None, '--zones', help='Documentation zones to scan.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the orphan markdown check."""
    args = SimpleNamespace(registry=registry, zones=zones)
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
# Core logic
# ============================================================================


def load_registry_paths(registry_path: Path) -> Set[str]:
    """Load registered document paths from the registry TOML."""
    if not registry_path.is_file():
        return set()
    with open(registry_path, 'rb') as fh:
        data = tomllib.load(fh)
    docs_root = _registry_docs_root(registry_path)
    paths: Set[str] = set()
    for entry in iter_registry_documents(data):
        p = entry.get('path', '')
        if p:
            paths.add((docs_root / str(p).replace('\\', '/')).as_posix())
    return paths


def find_orphans(
    zones: Tuple[str, ...],
    registered: Set[str],
    exempt_prefixes: Tuple[str, ...] = EXEMPT_PREFIXES,
    exempt_names: Tuple[str, ...] = EXEMPT_NAMES,
) -> List[str]:
    """Return list of markdown file paths that are not in *registered*."""
    orphans: List[str] = []
    for zone in zones:
        zone_path = Path(zone)
        if not zone_path.is_dir():
            continue
        for md in sorted(zone_path.rglob('*.md')):
            rel = md.as_posix()
            if md.name in exempt_names:
                continue
            if any(rel.startswith(pfx) for pfx in exempt_prefixes):
                continue
            if rel not in registered:
                orphans.append(rel)
    return orphans


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute the orphan markdown check."""
    registry_path = Path(str(args.registry))
    if not registry_path.is_file():
        emit_line(f'WARNING: registry not found at {registry_path}, skipping check')
        return 0

    registered = load_registry_paths(registry_path)
    zones = tuple(args.zones) if args.zones else DEFAULT_ZONES
    orphans = find_orphans(zones, registered)

    if not orphans:
        emit_line(f'OK: all markdown files are registered ({len(registered)} entries)')
        return 0

    emit_line(f'FAIL: {len(orphans)} orphan file(s) not in registry:')
    for o in orphans[:50]:
        emit_line(f'  {o}')
    if len(orphans) > 50:
        emit_line(f'  ... and {len(orphans) - 50} more')
    return 1


def _registry_docs_root(registry_path: Path) -> Path:
    """Return the documentation root for a registry payload path."""
    parent = registry_path.parent
    if parent.name == '_meta':
        return parent.parent
    return parent


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entrypoint."""
    if argv is not None:
        import sys

        sys.argv = [sys.argv[0], *list(argv)]
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
