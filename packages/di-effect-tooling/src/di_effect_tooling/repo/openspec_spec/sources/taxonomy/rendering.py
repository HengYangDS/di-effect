"""OpenSpec taxonomy rendering owner.

Responsibility: render the taxonomy overview projection and edit the generated README block.
Usage: import from taxonomy control surfaces and owner-focused tests.
Boundary: taxonomy markdown rendering, README block editing, and README marker declarations only;
source reading stays in the sibling owner module.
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

from di_effect_tooling.docs.runtime.mdformat import format_markdown
from di_effect_tooling.docs.runtime.mdformat import resolve_mdformat_config_dir
from di_effect_tooling.repo.openspec_spec.sources.dynamic_facets.loading import (
    load_dynamic_facet_catalog,
)
from di_effect_tooling.repo.openspec_spec.sources.taxonomy.reading import CapabilityOverview
from di_effect_tooling.repo.openspec_spec.sources.taxonomy.reading import (
    read_live_capability_overview,
)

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

# ============================================================================
# Public API
# ============================================================================


def extract_generated_taxonomy_overview(text: str) -> Optional[str]:
    """Return the generated taxonomy overview body between README markers."""
    match = _OVERVIEW_BLOCK_RE.search(text)
    if match is None:
        return None
    return match.group('body').strip('\n')


def replace_generated_taxonomy_overview(text: str, new_block: str) -> str:
    """Replace the README overview block between generated markers."""
    if _OVERVIEW_BLOCK_RE.search(text) is None:
        message = (
            f'{OPENSPEC_TAXONOMY_README_PATH.as_posix()}: missing generated taxonomy '
            'overview markers.'
        )
        raise ValueError(message)
    body = '{}\n\n{}\n\n{}'.format(
        OPENSPEC_TAXONOMY_OVERVIEW_BEGIN,
        str(new_block).strip('\n'),
        OPENSPEC_TAXONOMY_OVERVIEW_END,
    )
    return _OVERVIEW_BLOCK_RE.sub(body, text, count=1)


def render_live_taxonomy_overview(
    root: Path,
    *,
    require_profile_alignment: bool = True,
) -> str:
    """Render the README taxonomy overview block from live capability specs."""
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


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_taxonomy_overview_markdown(root: Path, content: str) -> str:
    path = root / OPENSPEC_TAXONOMY_README_PATH
    try:
        normalized = format_markdown(
            path,
            content,
            config_dir=resolve_mdformat_config_dir(root),
        )
    except (ModuleNotFoundError, RuntimeError) as exc:
        message = f'Failed to normalize OpenSpec taxonomy overview markdown: {exc}'
        raise ValueError(message) from exc
    return normalized.rstrip('\n') + '\n'


def _render_taxonomy_projection(
    rows: Tuple[CapabilityOverview, ...],
    *,
    facet_catalog: Mapping[str, object],
) -> str:
    lines = _family_catalog_lines(rows)
    lines.extend(['', '### Coordinate Model', ''])
    lines.extend(_coordinate_model_lines())
    lines.extend(['', '### Capability Catalog', ''])
    lines.extend(_capability_catalog_lines(rows))
    lines.extend(['', '### Routing Questions', ''])
    lines.extend(_routing_question_lines(rows))
    lines.extend(['', '### Decision Axis Catalog', ''])
    lines.extend(_axis_catalog_lines(facet_catalog))
    lines.extend(['', '### Decision Axes', ''])
    lines.extend(_decision_axes_lines(rows))
    lines.extend(['', '### Recommended Facets', ''])
    lines.extend(_recommended_facet_lines(rows))
    return '\n'.join(lines).rstrip() + '\n'


def _coordinate_model_lines() -> List[str]:
    return [
        'Taxonomy coordinates classify derived routing and review context. They do not replace live',
        '`openspec/specs/<capability>/spec.md` ownership or sibling `capability.toml` metadata.',
        '',
        '| Axis | Meaning |',
        '| --- | --- |',
        '| `subject_kind` | Governed object class such as capability pack, governance gate, or design-prep residual. |',
        '| `rail` | Shared-kernel rail such as governance, capability, coordination, or proof. |',
        '| `lifecycle_stage` | Current transition posture such as authoring, validation, current-LTS landed, or deferred post-LTS. |',
        '| `evidence_state` | Proof, evidence, Chronicle, or deferred-ledger state used for safe continuation. |',
    ]


def _family_catalog_lines(rows: Tuple[CapabilityOverview, ...]) -> List[str]:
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
            '| `{}` | {} | {} |'.format(
                family,
                _escape_table_cell(_or_not_applicable(descriptions.get(family))),
                capabilities or 'n/a',
            )
        )
    return lines


def _capability_catalog_lines(rows: Tuple[CapabilityOverview, ...]) -> List[str]:
    lines = [
        '| Capability | Family | Owner Object | Primary Invariant | Purpose |',
        '| --- | --- | --- | --- | --- |',
    ]
    for row in rows:
        lines.append(
            f'| `{row.capability}` | `{_or_not_applicable(row.family)}` | `{_or_not_applicable(row.owner_object)}` | {_escape_table_cell(_or_not_applicable(row.primary_invariant))} | {_escape_table_cell(row.purpose)} |'
        )
    return lines


def _routing_question_lines(rows: Tuple[CapabilityOverview, ...]) -> List[str]:
    lines: List[str] = []
    for row in rows:
        question = row.routing_question or 'No tracked routing question.'
        lines.append(f'- `{row.capability}`: {question}')
    return lines


def _axis_catalog_lines(facet_catalog: Mapping[str, object]) -> List[str]:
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
        lines.append(f'| `{axis}` | {description} | {values} |')
    return lines


def _decision_axes_lines(rows: Tuple[CapabilityOverview, ...]) -> List[str]:
    lines: List[str] = []
    for row in rows:
        if not row.decision_axes:
            lines.append(f'- `{row.capability}`: none')
            continue
        rendered = ', '.join(f'`{axis}`' for axis in row.decision_axes)
        lines.append(f'- `{row.capability}`: {rendered}')
    return lines


def _recommended_facet_lines(rows: Tuple[CapabilityOverview, ...]) -> List[str]:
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


def _profile_text(entry: object, field: str) -> Optional[str]:
    value = getattr(entry, field, None)
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _profile_tuple(entry: object, field: str) -> Tuple[str, ...]:
    value = getattr(entry, field, ())
    if not isinstance(value, tuple):
        return ()
    return tuple(str(item).strip() for item in value if str(item).strip())


def _escape_table_cell(text: str) -> str:
    return str(text).replace('|', r'\|').strip()


def _or_not_applicable(value: Optional[str]) -> str:
    text = str(value or '').strip()
    return text or 'n/a'
