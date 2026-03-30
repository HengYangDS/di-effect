#!/usr/bin/env python
"""Check for orphan markdown files not registered in the DocOS registry.

Scans all ``.md`` files under specified documentation zones and verifies that
each file has a corresponding entry in the registry TOML. Files that exist on
disk but are absent from the registry are reported as orphans.

Exit codes:
    0 - no orphans found
    1 - at least one orphan detected
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_stdlib.config.loaders.files import load_toml_file
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.control_plane import iter_registry_documents

# ============================================================================
# Config
# ============================================================================

DEFAULT_REGISTRY = 'docs/_meta/registry.toml'
DEFAULT_ZONES: Tuple[str, ...] = ('docs',)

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

REGISTRY_OPTION = typer.Option(
    DEFAULT_REGISTRY,
    '--registry',
    help='Path to registry TOML.',
)

ZONES_OPTION = typer.Option(
    None,
    '--zones',
    help='Documentation zones to scan.',
)


@app.command()
def run(
    ctx: typer.Context,
    registry: str = REGISTRY_OPTION,
    zones: Optional[List[str]] = ZONES_OPTION,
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
# Helpers
# ============================================================================


def _load_registry_paths(registry_path: Path) -> Set[str]:
    """Load registered document paths from the registry TOML."""
    if not registry_path.is_file():
        return set()
    data = load_toml_file(str(registry_path))
    docs_root = _registry_docs_root(registry_path)
    paths: Set[str] = set()
    for entry in iter_registry_documents(data):
        path_text = entry.get('path', '')
        if path_text:
            paths.add((docs_root / str(path_text).replace('\\', '/')).as_posix())
    return paths


def _find_orphans(
    zones: Tuple[str, ...],
    registered: Set[str],
    exempt_prefixes: Tuple[str, ...] = EXEMPT_PREFIXES,
    exempt_names: Tuple[str, ...] = EXEMPT_NAMES,
) -> List[str]:
    """Return markdown file paths that are not in ``registered``."""
    orphans: List[str] = []
    for zone in zones:
        zone_path = Path(zone)
        if not zone_path.is_dir():
            continue
        for md in sorted(zone_path.rglob('*.md')):
            rel = md.as_posix()
            if md.name in exempt_names:
                continue
            if any(rel.startswith(prefix) for prefix in exempt_prefixes):
                continue
            if rel not in registered:
                orphans.append(rel)
    return orphans


def _run(args: SimpleNamespace) -> int:
    """Execute the orphan markdown check."""
    registry_path = Path(str(args.registry))
    if not registry_path.is_file():
        emit_check_skip('Doc orphan check', reason=f'registry not found at {registry_path}')
        return 0

    registered = _load_registry_paths(registry_path)
    zones = tuple(args.zones) if args.zones else DEFAULT_ZONES
    orphans = _find_orphans(zones, registered)

    if not orphans:
        emit_check_success(
            'Doc orphan check',
            detail='all markdown files are registered ({0} entries)'.format(len(registered)),
        )
        return 0

    report_sections = _orphan_report_sections(
        zones=zones,
        registered=registered,
        orphans=orphans,
    )
    emit_report(
        render_report_payload('Doc Orphan Check', report_sections),
        level='error',
        report_type='doc_orphan',
        report_title='Doc Orphan Check',
        report_sections=report_sections,
    )
    return 1


def _render_orphan_report(
    *,
    zones: Tuple[str, ...],
    registered: Set[str],
    orphans: List[str],
) -> str:
    """Render one structured orphan-document failure report."""
    return render_report_payload(
        'Doc Orphan Check',
        _orphan_report_sections(
            zones=zones,
            registered=registered,
            orphans=orphans,
        ),
    )


def _orphan_report_sections(
    *,
    zones: Tuple[str, ...],
    registered: Set[str],
    orphans: List[str],
) -> List[dict]:
    """Return structured orphan-document failure-report sections."""
    bullets = list(orphans[:50])
    hidden = len(orphans) - len(bullets)
    if hidden > 0:
        bullets.append('... and {0} more'.format(hidden))
    return [
        section_payload(
            'Summary',
            rows=[
                ('Status', 'failed'),
                ('Zones', len(zones)),
                ('Registry entries', len(registered)),
                ('Orphans', len(orphans)),
            ],
        ),
        section_payload('Orphans', bullets=bullets),
    ]


def _registry_docs_root(registry_path: Path) -> Path:
    """Return the documentation root for a registry payload path."""
    parent = registry_path.parent
    if parent.name == '_meta':
        return parent.parent
    return parent


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[List[str]] = None) -> int:
    """CLI entrypoint."""
    if argv is not None:
        import sys

        sys.argv = [sys.argv[0], *list(argv)]
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
