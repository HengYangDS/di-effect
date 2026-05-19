"""Registry orphan-document governance helpers.

Responsibility: resolve registered document paths and detect orphan markdown files.
Usage: import from orphan checks and related tests.
Boundary: repository doc path inspection and report rendering only; no CLI emission.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.docs.docos.control_plane import iter_registry_documents
from di_effect_tooling.docs.docos.registry.documents import resolve_registry_docs_root

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_REGISTRY = 'docs/_meta/registry.toml'
DEFAULT_ZONES: tuple[str, ...] = ('docs',)
EXEMPT_PREFIXES: tuple[str, ...] = (
    'docs/_build/',
    'docs/_generated/',
    'docs/_static/',
    'docs/_templates/',
    'docs/api/',
    'docs/portal/',
)
EXEMPT_NAMES: tuple[str, ...] = (
    'index.rst',
    'conf.py',
)

# ============================================================================
# Public API
# ============================================================================


def load_registry_paths(registry_path: Path) -> set[str]:
    """Load registered document paths from the registry TOML."""
    if not registry_path.is_file():
        return set()
    data = load_toml_mapping(registry_path, encoding='utf-8')
    docs_root = resolve_registry_docs_root(registry_path)
    paths: set[str] = set()
    for entry in iter_registry_documents(data):
        path_text = entry.get('path', '')
        if path_text:
            paths.add((docs_root / str(path_text).replace('\\', '/')).as_posix())
    return paths


def find_orphans(
    zones: tuple[str, ...],
    registered: set[str],
    exempt_prefixes: tuple[str, ...] = EXEMPT_PREFIXES,
    exempt_names: tuple[str, ...] = EXEMPT_NAMES,
) -> list[str]:
    """Return markdown file paths that are not in ``registered``."""
    orphans: list[str] = []
    for zone in zones:
        zone_path = Path(zone)
        if not zone_path.is_dir():
            continue
        for markdown_path in sorted(zone_path.rglob('*.md')):
            rel_path = markdown_path.as_posix()
            if markdown_path.name in exempt_names:
                continue
            if any(rel_path.startswith(prefix) for prefix in exempt_prefixes):
                continue
            if rel_path not in registered:
                orphans.append(rel_path)
    return orphans


def render_orphan_report(
    *,
    zones: tuple[str, ...],
    registered: set[str],
    orphans: list[str],
) -> str:
    """Render one structured orphan-document failure report."""
    return render_report_payload(
        'Doc Orphan Check',
        orphan_report_sections(
            zones=zones,
            registered=registered,
            orphans=orphans,
        ),
    )


def orphan_report_sections(
    *,
    zones: tuple[str, ...],
    registered: set[str],
    orphans: list[str],
) -> list[dict]:
    """Return structured orphan-document failure-report sections."""
    bullets = list(orphans[:50])
    hidden = len(orphans) - len(bullets)
    if hidden > 0:
        bullets.append(f'... and {hidden} more')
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
