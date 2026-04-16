"""OpenSpec taxonomy parsing and projection helpers.

Responsibility: Parse live capability specs and aggregate capability-local profiles.
Usage: Import from repo-local OpenSpec validation and authoring helpers.
Boundary: Local file reads only; no subprocess or network access.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.mdformat import format_markdown
from di_effect_tooling.docs.mdformat import resolve_mdformat_config_dir
from di_effect_tooling.repo.openspec_capability_profiles import CapabilityFamily
from di_effect_tooling.repo.openspec_capability_profiles import CapabilityProfile
from di_effect_tooling.repo.openspec_capability_profiles import live_capability_dirs
from di_effect_tooling.repo.openspec_capability_profiles import load_capability_family_catalog
from di_effect_tooling.repo.openspec_capability_profiles import load_openspec_capability_profiles
from di_effect_tooling.repo.openspec_capability_profiles import validate_capability_profiles
from di_effect_tooling.repo.openspec_dynamic_facets import load_dynamic_facet_catalog
from di_effect_tooling.repo.openspec_spec.validation import extract_purpose_section_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CapabilityOverview',
    'OPENSPEC_TAXONOMY_OVERVIEW_BEGIN',
    'OPENSPEC_TAXONOMY_OVERVIEW_END',
    'OPENSPEC_TAXONOMY_README_PATH',
    'extract_capability_purpose',
    'extract_generated_taxonomy_overview',
    'live_capability_dirs',
    'read_live_capability_catalog',
    'read_live_capability_overview',
    'read_live_capability_taxonomy',
    'render_live_taxonomy_overview',
    'replace_generated_taxonomy_overview',
]

# ============================================================================
# Types and Constants
# ============================================================================

OPENSPEC_TAXONOMY_README_PATH = Path('openspec/specs/README.md')
OPENSPEC_TAXONOMY_OVERVIEW_BEGIN = '<!-- BEGIN GENERATED: openspec-taxonomy-overview -->'
OPENSPEC_TAXONOMY_OVERVIEW_END = '<!-- END GENERATED: openspec-taxonomy-overview -->'
_OVERVIEW_BLOCK_RE = re.compile(
    r'(?s)'
    + re.escape(OPENSPEC_TAXONOMY_OVERVIEW_BEGIN)
    + r'\n?(?P<body>.*?)\n?'
    + re.escape(OPENSPEC_TAXONOMY_OVERVIEW_END)
)


@frozen
class CapabilityOverview:
    """Derived overview row for one live capability.

    Attributes:
        capability (str): Stored `capability` value.
        purpose (str): Stored `purpose` value.
        family (Optional[str]): Stored `family` value.
        family_description (Optional[str]): Stored `family_description` value.
        owner_object (Optional[str]): Stored `owner_object` value.
        primary_invariant (Optional[str]): Stored `primary_invariant` value.
        routing_question (Optional[str]): Stored `routing_question` value.
        decision_axes (Tuple[str, ...]): Stored `decision_axes` value.
        recommended_facets (Dict[str, Tuple[str, ...]]): Stored `recommended_facets` value.
        profile_path (Optional[str]): Stored `profile_path` value.
    """

    capability: str
    purpose: str
    family: Optional[str] = None
    family_description: Optional[str] = None
    owner_object: Optional[str] = None
    primary_invariant: Optional[str] = None
    routing_question: Optional[str] = None
    decision_axes: Tuple[str, ...] = ()
    recommended_facets: Dict[str, Tuple[str, ...]] = field(factory=dict)
    profile_path: Optional[str] = None


# ============================================================================
# Public API
# ============================================================================


def extract_capability_purpose(text: str) -> str:
    """Return normalized purpose text from one live capability spec.

    Args:
        text (str): Value for `text`.

    Returns:
        str: Computed result.
    """
    return extract_purpose_section_text(text)


def read_live_capability_catalog(root: Path) -> Dict[str, str]:
    """Read live capability to purpose mapping from current-truth specs.

    Args:
        root (Path): Value for `root`.

    Returns:
        Dict[str, str]: Computed result.

    Raises:
        ValueError: Raised when validation or execution fails.
    """
    catalog: Dict[str, str] = {}
    for capability_dir in live_capability_dirs(root):
        spec_path = capability_dir / 'spec.md'
        text = read_text(spec_path, encoding='utf-8')
        purpose = extract_capability_purpose(text)
        if not purpose:
            rel_path = spec_path.relative_to(root).as_posix()
            message = f'{rel_path}: missing required ## Purpose section text.'
            raise ValueError(message)
        catalog[capability_dir.name] = purpose
    return catalog


def read_live_capability_taxonomy(root: Path) -> Dict[str, str]:
    """Backward-compatible alias for the live capability catalog.

    Args:
        root (Path): Value for `root`.

    Returns:
        Dict[str, str]: Computed result.
    """
    return read_live_capability_catalog(root)


def read_live_capability_overview(
    root: Path,
    *,
    require_profile_alignment: bool = True,
) -> Tuple[CapabilityOverview, ...]:
    """Return derived live capability overview rows from specs and local profiles.

    Args:
        root (Path): Value for `root`.
        require_profile_alignment (bool): Value for `require_profile_alignment`.

    Returns:
        Tuple[CapabilityOverview, ...]: Computed result.

    Raises:
        ValueError: Raised when validation or execution fails.
    """
    catalog = read_live_capability_catalog(root)
    profiles = load_openspec_capability_profiles(root)
    family_catalog = load_capability_family_catalog(root)
    if require_profile_alignment:
        issues = validate_capability_profiles(
            profiles,
            family_catalog=family_catalog,
            live_capabilities=catalog,
            root=root,
        )
        if issues:
            message = '; '.join(sorted(issues))
            raise ValueError(message)
    rows: List[CapabilityOverview] = []
    for capability, purpose in catalog.items():
        profile = profiles.get(capability)
        family_name = _profile_text(profile, 'family')
        family = None if family_name is None else family_catalog.get(family_name)
        rows.append(
            _build_capability_overview(
                capability=capability,
                purpose=purpose,
                family=family,
                profile=profile,
            )
        )
    return tuple(rows)


def render_live_taxonomy_overview(
    root: Path,
    *,
    require_profile_alignment: bool = True,
) -> str:
    """Render the README taxonomy overview block from live capability specs.

    Args:
        root (Path): Value for `root`.
        require_profile_alignment (bool): Value for `require_profile_alignment`.

    Returns:
        str: Computed result.
    """
    rows = read_live_capability_overview(
        root,
        require_profile_alignment=require_profile_alignment,
    )
    facet_catalog = load_dynamic_facet_catalog()
    return _normalize_taxonomy_overview_markdown(
        root,
        _render_taxonomy_projection(
            rows,
            facet_catalog=facet_catalog,
        ),
    )


def extract_generated_taxonomy_overview(text: str) -> Optional[str]:
    """Return the generated taxonomy overview body between README markers.

    Args:
        text (str): Value for `text`.

    Returns:
        Optional[str]: Computed result.
    """
    match = _OVERVIEW_BLOCK_RE.search(text)
    if match is None:
        return None
    return match.group('body').strip('\n')


def replace_generated_taxonomy_overview(text: str, new_block: str) -> str:
    """Replace the README overview block between generated markers.

    Args:
        text (str): Value for `text`.
        new_block (str): Value for `new_block`.

    Returns:
        str: Computed result.

    Raises:
        ValueError: Raised when validation or execution fails.
    """
    if _OVERVIEW_BLOCK_RE.search(text) is None:
        message = (
            f'{OPENSPEC_TAXONOMY_README_PATH.as_posix()}: missing generated taxonomy '
            'overview markers.'
        )
        raise ValueError(message)
    body = '{0}\n\n{1}\n\n{2}'.format(
        OPENSPEC_TAXONOMY_OVERVIEW_BEGIN,
        str(new_block).strip('\n'),
        OPENSPEC_TAXONOMY_OVERVIEW_END,
    )
    return _OVERVIEW_BLOCK_RE.sub(body, text, count=1)


# ============================================================================
# Private Helpers
# ============================================================================


def _build_capability_overview(
    *,
    capability: str,
    purpose: str,
    family: Optional[CapabilityFamily],
    profile: Optional[CapabilityProfile],
) -> CapabilityOverview:
    """Build one capability overview row from live truth and profile metadata.

    Args:
        capability (str): Value for `capability`.
        purpose (str): Value for `purpose`.
        family (Optional[CapabilityFamily]): Value for `family`.
        profile (Optional[CapabilityProfile]): Value for `profile`.

    Returns:
        CapabilityOverview: Computed result.
    """
    if profile is None:
        return CapabilityOverview(
            capability=capability,
            purpose=purpose,
            recommended_facets={},
        )
    return CapabilityOverview(
        capability=capability,
        purpose=purpose,
        family=profile.family,
        family_description=None if family is None else family.description,
        owner_object=profile.owner_object,
        primary_invariant=profile.primary_invariant,
        routing_question=profile.routing_question,
        decision_axes=profile.decision_axes,
        recommended_facets=dict(profile.recommended_facets),
        profile_path=profile.profile_path,
    )


def _profile_text(entry: object, field: str) -> Optional[str]:
    """Read one normalized string field from a profile-like object.

    Args:
        entry (object): Value for `entry`.
        field (str): Value for `field`.

    Returns:
        Optional[str]: Computed result.
    """
    value = getattr(entry, field, None)
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _profile_tuple(entry: object, field: str) -> Tuple[str, ...]:
    """Read one tuple-of-strings field from a profile-like object.

    Args:
        entry (object): Value for `entry`.
        field (str): Value for `field`.

    Returns:
        Tuple[str, ...]: Computed result.
    """
    value = getattr(entry, field, ())
    if not isinstance(value, tuple):
        return ()
    return tuple(str(item).strip() for item in value if str(item).strip())


def _render_taxonomy_projection(
    rows: Tuple[CapabilityOverview, ...],
    *,
    facet_catalog: Mapping[str, object],
) -> str:
    """Render one multi-section taxonomy projection block.

    Args:
        rows (Tuple[CapabilityOverview, ...]): Value for `rows`.
        facet_catalog (Mapping[str, object]): Value for `facet_catalog`.

    Returns:
        str: Computed result.
    """
    lines = _family_lines(rows)
    lines.extend(['', '### Capability Catalog', ''])
    lines.extend(_catalog_lines(rows))
    lines.extend(['', '### Routing Questions', ''])
    lines.extend(_routing_question_lines(rows))
    lines.extend(['', '### Decision Axis Catalog', ''])
    lines.extend(_axis_catalog_lines(facet_catalog))
    lines.extend(['', '### Decision Axes', ''])
    lines.extend(_decision_axes_lines(rows))
    lines.extend(['', '### Recommended Facets', ''])
    lines.extend(_recommended_facet_lines(rows))
    return '\n'.join(lines).rstrip() + '\n'


def _normalize_taxonomy_overview_markdown(root: Path, content: str) -> str:
    """Return one mdformat-normalized taxonomy overview block.

    Args:
        root (Path): Value for `root`.
        content (str): Value for `content`.

    Returns:
        str: Computed result.

    Raises:
        ValueError: Raised when markdown normalization fails for reasons other than
            missing mdformat runtime support.
    """
    path = root / OPENSPEC_TAXONOMY_README_PATH
    try:
        normalized = format_markdown(
            path,
            content,
            config_dir=resolve_mdformat_config_dir(root),
        )
    except ModuleNotFoundError:
        normalized = _fallback_taxonomy_overview_markdown(content)
    except RuntimeError as exc:
        if _is_missing_mdformat_runtime_error(exc):
            normalized = _fallback_taxonomy_overview_markdown(content)
        else:
            message = 'Failed to normalize OpenSpec taxonomy overview markdown: {0}'.format(exc)
            raise ValueError(message) from exc
    return normalized.rstrip('\n') + '\n'


def _is_missing_mdformat_runtime_error(exc: RuntimeError) -> bool:
    """Return whether one runtime error reflects missing mdformat support."""
    return 'mdformat runtime is unavailable' in str(exc)


def _fallback_taxonomy_overview_markdown(content: str) -> str:
    """Return lightweight stable markdown for taxonomy overview tables."""
    lines = content.rstrip('\n').splitlines()
    normalized: List[str] = []
    index = 0
    while index < len(lines):
        if _is_table_block_start(lines, index):
            table_lines, index = _consume_table_block(lines, index)
            normalized.extend(_format_table_block(table_lines))
            continue
        normalized.append(lines[index])
        index += 1
    return '\n'.join(normalized)


def _is_table_block_start(lines: List[str], index: int) -> bool:
    """Return whether one line starts a pipe-table block."""
    if index + 1 >= len(lines):
        return False
    return _is_table_row(lines[index]) and _is_table_separator_row(lines[index + 1])


def _consume_table_block(lines: List[str], index: int) -> Tuple[List[str], int]:
    """Return one contiguous pipe-table block and the next scan index."""
    table_lines: List[str] = []
    while index < len(lines) and _is_table_row(lines[index]):
        table_lines.append(lines[index])
        index += 1
    return table_lines, index


def _is_table_row(line: str) -> bool:
    """Return whether one line uses pipe-table syntax."""
    stripped = line.strip()
    return stripped.startswith('|') and stripped.endswith('|')


def _is_table_separator_row(line: str) -> bool:
    """Return whether one table row is the separator marker row."""
    if not _is_table_row(line):
        return False
    cells = _split_table_row(line)
    if not cells:
        return False
    return all(re.match(r'^:?-{3,}:?$', cell) for cell in cells)


def _split_table_row(line: str) -> List[str]:
    """Split one pipe-table row into stripped cells."""
    stripped = line.strip().strip('|')
    return [cell.strip() for cell in stripped.split('|')]


def _format_table_block(lines: List[str]) -> List[str]:
    """Format one pipe-table block with stable column widths."""
    rows = [_split_table_row(line) for line in lines]
    column_count = max(len(row) for row in rows) if rows else 0
    padded_rows = [row + [''] * (column_count - len(row)) for row in rows]
    content_rows = [
        row for row in padded_rows if not all(re.match(r'^:?-{3,}:?$', cell) for cell in row)
    ]
    widths = [
        max([3] + [len(row[column]) for row in content_rows]) for column in range(column_count)
    ]
    formatted: List[str] = []
    for row_index, row in enumerate(padded_rows):
        if row_index == 1 and _is_table_separator_row(lines[row_index]):
            formatted.append(
                '| ' + ' | '.join('-' * widths[column] for column in range(column_count)) + ' |'
            )
            continue
        formatted.append(
            '| '
            + ' | '.join(row[column].ljust(widths[column]) for column in range(column_count))
            + ' |'
        )
    return formatted


def _family_lines(rows: Tuple[CapabilityOverview, ...]) -> List[str]:
    """Render one family catalog table.

    Args:
        rows (Tuple[CapabilityOverview, ...]): Value for `rows`.

    Returns:
        List[str]: Computed result.
    """
    grouped: Dict[str, List[str]] = {}
    descriptions: Dict[str, str] = {}
    for row in rows:
        family = row.family or 'n/a'
        grouped.setdefault(family, []).append(row.capability)
        if row.family_description:
            descriptions[family] = row.family_description
    lines = [
        '### Family Catalog',
        '',
        '| Family | Description | Capabilities |',
        '| --- | --- | --- |',
    ]
    for family in sorted(grouped):
        capabilities = ', '.join(f'`{capability}`' for capability in sorted(grouped[family]))
        lines.append(
            '| `{0}` | {1} | {2} |'.format(
                family,
                _escape_table_cell(_or_not_applicable(descriptions.get(family))),
                capabilities or 'n/a',
            )
        )
    return lines


def _catalog_lines(rows: Tuple[CapabilityOverview, ...]) -> List[str]:
    """Render the capability catalog table.

    Args:
        rows (Tuple[CapabilityOverview, ...]): Value for `rows`.

    Returns:
        List[str]: Computed result.
    """
    lines = [
        '| Capability | Family | Owner Object | Primary Invariant | Purpose |',
        '| --- | --- | --- | --- | --- |',
    ]
    for row in rows:
        lines.append(
            '| `{0}` | `{1}` | `{2}` | {3} | {4} |'.format(
                row.capability,
                _or_not_applicable(row.family),
                _or_not_applicable(row.owner_object),
                _escape_table_cell(_or_not_applicable(row.primary_invariant)),
                _escape_table_cell(row.purpose),
            )
        )
    return lines


def _routing_question_lines(rows: Tuple[CapabilityOverview, ...]) -> List[str]:
    """Render routing-question bullets.

    Args:
        rows (Tuple[CapabilityOverview, ...]): Value for `rows`.

    Returns:
        List[str]: Computed result.
    """
    lines: List[str] = []
    for row in rows:
        question = row.routing_question or 'No tracked routing question.'
        lines.append(f'- `{row.capability}`: {question}')
    return lines


def _axis_catalog_lines(facet_catalog: Mapping[str, object]) -> List[str]:
    """Render the dynamic facet axis catalog.

    Args:
        facet_catalog (Mapping[str, object]): Value for `facet_catalog`.

    Returns:
        List[str]: Computed result.
    """
    if not facet_catalog:
        return ['No dynamic facet axis catalog was loaded.']
    lines = [
        '| Axis | Description | Allowed Values |',
        '| --- | --- | --- |',
    ]
    for axis in sorted(facet_catalog):
        row = facet_catalog[axis]
        description = _escape_table_cell(_profile_text(row, 'description') or 'n/a')
        values = ', '.join(f'`{value}`' for value in _profile_tuple(row, 'values')) or 'none'
        lines.append(
            '| `{0}` | {1} | {2} |'.format(
                axis,
                description,
                values,
            )
        )
    return lines


def _decision_axes_lines(rows: Tuple[CapabilityOverview, ...]) -> List[str]:
    """Render decision-axis bullets.

    Args:
        rows (Tuple[CapabilityOverview, ...]): Value for `rows`.

    Returns:
        List[str]: Computed result.
    """
    lines: List[str] = []
    for row in rows:
        if not row.decision_axes:
            lines.append(f'- `{row.capability}`: none')
            continue
        rendered = ', '.join(f'`{axis}`' for axis in row.decision_axes)
        lines.append(f'- `{row.capability}`: {rendered}')
    return lines


def _recommended_facet_lines(rows: Tuple[CapabilityOverview, ...]) -> List[str]:
    """Render recommended facet bullets.

    Args:
        rows (Tuple[CapabilityOverview, ...]): Value for `rows`.

    Returns:
        List[str]: Computed result.
    """
    lines: List[str] = []
    for row in rows:
        if not row.recommended_facets:
            lines.append(f'- `{row.capability}`: none')
            continue
        rendered = []
        for axis in sorted(row.recommended_facets):
            values = ','.join(row.recommended_facets[axis])
            rendered.append(f'`{axis}={values}`')
        lines.append(f'- `{row.capability}`: ' + '; '.join(rendered))
    return lines


def _escape_table_cell(text: str) -> str:
    """Escape markdown table cell text.

    Args:
        text (str): Value for `text`.

    Returns:
        str: Computed result.
    """
    return str(text).replace('|', r'\|').strip()


def _or_not_applicable(value: Optional[str]) -> str:
    """Return text or a stable placeholder when blank.

    Args:
        value (Optional[str]): Value for `value`.

    Returns:
        str: Computed result.
    """
    text = str(value or '').strip()
    return text or 'n/a'
