"""OpenSpec taxonomy parsing helpers.

Responsibility: Parse live capability boundary docs and sub-capability registries.
Usage: Import from repo-local OpenSpec validation or authoring helpers.
Boundary: Local file reads only when callers provide a repo root.
"""

# ============================================================================
# Imports
# ============================================================================

from dataclasses import dataclass
import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import read_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'BOUNDARY_REQUIRED_SECTIONS',
    'OPENSPEC_TAXONOMY_OVERVIEW_BEGIN',
    'OPENSPEC_TAXONOMY_OVERVIEW_END',
    'OPENSPEC_TAXONOMY_README_PATH',
    'CapabilityOverview',
    'extract_boundary_section_text',
    'extract_subcapability_aliases',
    'extract_generated_taxonomy_overview',
    'extract_subcapability_registry',
    'live_capability_dirs',
    'missing_boundary_sections',
    'read_live_capability_overview',
    'read_live_subcapability_aliases',
    'read_live_capability_taxonomy',
    'render_live_taxonomy_overview',
    'replace_generated_taxonomy_overview',
]

# ============================================================================
# Types and Constants
# ============================================================================


@dataclass(frozen=True)
class CapabilityOverview:
    """Derived overview row for one live capability."""

    capability: str
    primary_invariant: str
    routing_question: str
    subcapabilities: Tuple[str, ...]

BOUNDARY_REQUIRED_SECTIONS = (
    'Role',
    'Primary Invariant',
    'Routing Question',
    'Sub-capability Registry',
    'Excludes',
    'Promotion Guidance',
    'Merge Guidance',
)
_BOUNDARY_SECTION_RE = re.compile(r'(?m)^##\s+(?P<title>.+?)\s*$')
_BOUNDARY_SECTION_BLOCK_RE = re.compile(
    r'(?ms)^##\s+(?P<title>.+?)\s*$'
    r'(?P<body>.*?)(?=^##\s+|\Z)'
)
_SUBCAPABILITY_SECTION_RE = re.compile(
    r'(?ms)^##\s+Sub-capability Registry\s*$'
    r'(?P<body>.*?)(?=^##\s+|\Z)'
)
_SUBCAPABILITY_ROW_RE = re.compile(r'(?m)^\|\s*`?(?P<name>[a-z0-9][a-z0-9-]*)`?\s*\|')
OPENSPEC_TAXONOMY_README_PATH = Path('openspec/specs/README.md')
OPENSPEC_TAXONOMY_OVERVIEW_BEGIN = '<!-- BEGIN GENERATED: openspec-taxonomy-overview -->'
OPENSPEC_TAXONOMY_OVERVIEW_END = '<!-- END GENERATED: openspec-taxonomy-overview -->'
_OVERVIEW_BLOCK_RE = re.compile(
    r'(?s)'
    + re.escape(OPENSPEC_TAXONOMY_OVERVIEW_BEGIN)
    + r'\n?(?P<body>.*?)\n?'
    + re.escape(OPENSPEC_TAXONOMY_OVERVIEW_END)
)

# ============================================================================
# Public API
# ============================================================================


def missing_boundary_sections(text: str) -> List[str]:
    """Return missing required sections for one capability boundary doc.

    Args:
        text (str): Boundary doc markdown content.

    Returns:
        List[str]: Required section names that are not present.
    """
    headings = {match.group('title').strip() for match in _BOUNDARY_SECTION_RE.finditer(text)}
    return [section for section in BOUNDARY_REQUIRED_SECTIONS if section not in headings]


def extract_subcapability_registry(text: str) -> Tuple[str, ...]:
    """Return ordered unique sub-capability names from one boundary doc.

    Args:
        text (str): Boundary doc markdown content.

    Returns:
        Tuple[str, ...]: Ordered unique sub-capability names.
    """
    ordered: List[str] = []
    seen = set()
    for row in _subcapability_registry_rows(text):
        name = row[0]
        if name in seen:
            continue
        seen.add(name)
        ordered.append(name)
    return tuple(ordered)


def extract_subcapability_aliases(text: str) -> Dict[str, Tuple[str, ...]]:
    """Return historical alias metadata keyed by canonical sub-capability."""
    header, rows = _subcapability_registry_table(text)
    if not header or not rows:
        return {}
    try:
        alias_index = header.index('historical aliases')
    except ValueError:
        return {}
    aliases: Dict[str, Tuple[str, ...]] = {}
    for row in rows:
        if alias_index >= len(row):
            continue
        canonical = row[0]
        values = _alias_tokens(row[alias_index])
        if values:
            aliases[canonical] = values
    return aliases


def extract_boundary_section_text(text: str, section_name: str) -> str:
    """Return normalized body text for one boundary-doc section."""
    for match in _BOUNDARY_SECTION_BLOCK_RE.finditer(text):
        title = match.group('title').strip()
        if title != section_name:
            continue
        return _normalize_section_body(match.group('body'))
    return ''


def live_capability_dirs(root: Path) -> Tuple[Path, ...]:
    """Return live capability directories that publish a normative spec.

    Args:
        root (Path): Repository root.

    Returns:
        Tuple[Path, ...]: Live capability directories under ``openspec/specs``.
    """
    specs_root = root / 'openspec' / 'specs'
    if not specs_root.is_dir():
        return ()
    directories: List[Path] = []
    for child in sorted(specs_root.iterdir()):
        if not child.is_dir():
            continue
        if (child / 'spec.md').is_file():
            directories.append(child)
    return tuple(directories)


def read_live_capability_taxonomy(root: Path) -> Dict[str, Tuple[str, ...]]:
    """Read live capability to sub-capability registry mapping from boundary docs.

    Args:
        root (Path): Repository root.

    Returns:
        Dict[str, Tuple[str, ...]]: Mapping of capability name to registered
            sub-capabilities.
    """
    taxonomy: Dict[str, Tuple[str, ...]] = {}
    for capability_dir in live_capability_dirs(root):
        design_path = capability_dir / 'design.md'
        if not design_path.is_file():
            continue
        text = read_text(design_path, encoding='utf-8-sig', errors='replace')
        taxonomy[capability_dir.name] = extract_subcapability_registry(text)
    return taxonomy


def read_live_subcapability_aliases(root: Path) -> Dict[str, Dict[str, Tuple[str, ...]]]:
    """Read live historical alias metadata keyed by capability then canonical label."""
    aliases: Dict[str, Dict[str, Tuple[str, ...]]] = {}
    for capability_dir in live_capability_dirs(root):
        design_path = capability_dir / 'design.md'
        if not design_path.is_file():
            continue
        text = read_text(design_path, encoding='utf-8-sig', errors='replace')
        aliases[capability_dir.name] = extract_subcapability_aliases(text)
    return aliases


def read_live_capability_overview(root: Path) -> Tuple[CapabilityOverview, ...]:
    """Return derived live capability overview rows from boundary docs."""
    overviews: List[CapabilityOverview] = []
    for capability_dir in live_capability_dirs(root):
        capability = capability_dir.name
        design_path = capability_dir / 'design.md'
        rel = design_path.as_posix()
        if not design_path.is_file():
            raise FileNotFoundError(
                '{0}: missing required live capability boundary doc.'.format(rel)
            )
        text = read_text(design_path, encoding='utf-8-sig', errors='replace')
        missing = missing_boundary_sections(text)
        if missing:
            raise ValueError(
                '{0}: missing required boundary sections: {1}.'.format(
                    rel,
                    ', '.join(missing),
                )
            )
        primary_invariant = extract_boundary_section_text(text, 'Primary Invariant')
        routing_question = extract_boundary_section_text(text, 'Routing Question')
        subcapabilities = extract_subcapability_registry(text)
        if not primary_invariant:
            raise ValueError('{0}: Primary Invariant section must not be empty.'.format(rel))
        if not routing_question:
            raise ValueError('{0}: Routing Question section must not be empty.'.format(rel))
        if not subcapabilities:
            raise ValueError(
                '{0}: Sub-capability Registry must declare at least one sub-capability.'.format(
                    rel
                )
            )
        overviews.append(
            CapabilityOverview(
                capability=capability,
                primary_invariant=primary_invariant,
                routing_question=routing_question,
                subcapabilities=subcapabilities,
            )
        )
    return tuple(overviews)


def render_live_taxonomy_overview(root: Path) -> str:
    """Render the README taxonomy overview table from live boundary docs."""
    lines = [
        '| Capability | Primary Invariant | Routing Question | Owned Sub-capabilities |',
        '| --- | --- | --- | --- |',
    ]
    for overview in read_live_capability_overview(root):
        lines.append(
            '| `{0}` | {1} | {2} | {3} |'.format(
                overview.capability,
                _escape_table_cell(overview.primary_invariant),
                _escape_table_cell(overview.routing_question),
                ', '.join('`{0}`'.format(name) for name in overview.subcapabilities),
            )
        )
    return '\n'.join(lines).rstrip() + '\n'


def extract_generated_taxonomy_overview(text: str) -> Optional[str]:
    """Return the generated taxonomy overview body between README markers."""
    match = _OVERVIEW_BLOCK_RE.search(text)
    if match is None:
        return None
    return match.group('body').strip('\n')


def replace_generated_taxonomy_overview(text: str, rendered_overview: str) -> str:
    """Replace the generated taxonomy overview block in README text."""
    if _OVERVIEW_BLOCK_RE.search(text) is None:
        raise ValueError(
            'Missing generated taxonomy overview markers in '
            '{0}.'.format(OPENSPEC_TAXONOMY_README_PATH.as_posix())
        )
    replacement = '{0}\n{1}\n{2}'.format(
        OPENSPEC_TAXONOMY_OVERVIEW_BEGIN,
        rendered_overview.strip('\n'),
        OPENSPEC_TAXONOMY_OVERVIEW_END,
    )
    return _OVERVIEW_BLOCK_RE.sub(replacement, text, count=1)


# ============================================================================
# Internal helpers
# ============================================================================


def _normalize_section_body(text: str) -> str:
    """Collapse section body whitespace for one-line overview rendering."""
    tokens = []
    for raw_line in str(text).splitlines():
        line = raw_line.strip()
        if not line or line == '---':
            continue
        tokens.append(line)
    return ' '.join(tokens)


def _escape_table_cell(text: str) -> str:
    """Escape markdown table cell content."""
    return str(text).replace('|', r'\|').replace('\n', ' ')


def _subcapability_registry_rows(text: str) -> Tuple[Tuple[str, ...], ...]:
    """Return canonical sub-capability rows from the registry table."""
    _header, rows = _subcapability_registry_table(text)
    return tuple(tuple(row) for row in rows)


def _subcapability_registry_table(text: str) -> Tuple[List[str], List[Tuple[str, ...]]]:
    """Parse the registry table into normalized header and row cells."""
    match = _SUBCAPABILITY_SECTION_RE.search(text)
    if match is None:
        return [], []
    header: List[str] = []
    rows: List[Tuple[str, ...]] = []
    for raw_line in match.group('body').splitlines():
        line = raw_line.strip()
        if not line.startswith('|') or line.count('|') < 2:
            continue
        cells = [_strip_registry_cell(cell) for cell in line.strip('|').split('|')]
        if not any(cells):
            continue
        if not header:
            header = [cell.lower() for cell in cells]
            continue
        if _is_registry_delimiter_row(cells):
            continue
        canonical = cells[0]
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', canonical):
            continue
        rows.append(tuple(cells))
    return header, rows


def _strip_registry_cell(text: str) -> str:
    """Normalize one registry table cell for parser use."""
    value = str(text or '').strip()
    if value.startswith('`') and value.endswith('`') and len(value) >= 2:
        value = value[1:-1].strip()
    return value


def _is_registry_delimiter_row(cells: List[str]) -> bool:
    """Return whether cells represent the markdown delimiter row."""
    if not cells:
        return False
    for cell in cells:
        compact = str(cell or '').replace(':', '').replace('-', '').strip()
        if compact:
            return False
    return True


def _alias_tokens(text: str) -> Tuple[str, ...]:
    """Return normalized alias labels from one alias cell."""
    value = str(text or '').strip()
    if not value or value.lower() in {'-', 'none', 'n/a'}:
        return ()
    ordered: List[str] = []
    seen = set()
    for token in [item.strip().strip('`') for item in value.split(',')]:
        if not token or not re.fullmatch(r'[a-z0-9][a-z0-9-]*', token):
            continue
        if token in seen:
            continue
        seen.add(token)
        ordered.append(token)
    return tuple(ordered)
