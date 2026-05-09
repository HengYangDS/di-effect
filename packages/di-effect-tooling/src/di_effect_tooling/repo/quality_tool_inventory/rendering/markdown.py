"""Quality inventory Markdown renderer."""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple
from typing import Union
from typing import cast

from di_effect_core.normalize.numbers import normalize_int
from di_effect_tooling.repo.quality_tool_inventory.summary_metrics import (
    QUALITY_TOOL_INVENTORY_SUMMARY_METRICS,
)
from di_effect_tooling.repo.quality_tool_inventory.text import mapping_rows
from di_effect_tooling.repo.quality_tool_inventory.text import object_dict
from di_effect_tooling.repo.quality_tool_inventory.text import safe_string
from di_effect_tooling.repo.quality_tool_inventory.text import string_list
from di_effect_tooling.repo.quality_tool_inventory.text import table_cell
from di_effect_tooling.repo.quality_tool_inventory.text import yes_no
from di_effect_tooling.repo.tool_stack.runtime_surface import TOOL_STACK_LAUNCHER_KINDS

# ============================================================================
# Types and Constants
# ============================================================================

Selector = Union[str, Callable[[Dict[str, object]], object]]
MetricSpec = Tuple[str, str, str]
ColumnSpec = Tuple[str, str, Selector, str, bool, str]

# ============================================================================
# Public API
# ============================================================================


def render_quality_tool_inventory_markdown(payload: Dict[str, object]) -> str:
    """Render a quality-tool inventory payload into canonical Markdown."""
    lines: List[str] = []
    for field, pieces in _SECTIONS:
        if lines:
            lines.extend(['', '---', ''])
        lines.extend(_render_section(object_dict(payload.get(field)), pieces))
    return '\n'.join(line.rstrip() for line in lines).strip() + '\n'


# ============================================================================
# Private Helpers
# ============================================================================


def _select(mapping: Dict[str, object], selector: Optional[Selector]) -> object:
    selector_fn = cast(Callable[[Dict[str, object]], object], selector)
    return (
        mapping
        if selector is None
        else selector_fn(mapping)
        if callable(selector)
        else mapping.get(selector)
    )


def _format_value(value: object, *, kind: str, separator: str = ',') -> str:
    if kind == 'bool':
        return yes_no(value)
    if kind == 'int':
        return str(normalize_int(value))
    if kind == 'pct':
        return f'{value or 0.0}%'
    return separator.join(string_list(value)) if kind == 'join' else safe_string(value)


def _detail_token(value: object) -> str:
    return (
        yes_no(value)
        if isinstance(value, bool)
        else str(value)
        if isinstance(value, (int, float))
        else safe_string(value)
    )


def _detail_selector(*fields: Tuple[str, str, str]) -> Callable[[Dict[str, object]], str]:
    return lambda row: (
        '; '.join(
            f'{label}={token}'
            for label, field, joiner in fields
            for token in (
                _detail_token(
                    joiner.join(string_list(row.get(field))) if joiner else row.get(field)
                ),
            )
            if token
        )
        or 'none'
    )


def _titled_lines(title: str, body: List[str]) -> List[str]:
    return [*([title, ''] if title else []), *body]


def _render_metrics(
    title: str,
    summary: Dict[str, object],
    metrics: Tuple[MetricSpec, ...],
    *,
    table: bool,
) -> List[str]:
    values = [
        (label, _format_value(summary.get(field, 0), kind=metric_kind))
        for label, field, metric_kind in metrics
    ]
    return _titled_lines(
        title,
        [
            '| Metric | Value |',
            '| --- | ---: |',
            *[f'| {label} | {value} |' for label, value in values],
        ]
        if table
        else [f'- {label}: {value}' for label, value in values],
    )


def _table_lines(rows: List[Dict[str, object]], columns: Tuple[ColumnSpec, ...]) -> List[str]:
    return [
        '| ' + ' | '.join(header for header, *_ in columns) + ' |',
        '| ' + ' | '.join(align for _, align, *_ in columns) + ' |',
        *[
            '| '
            + ' | '.join(
                (f'`{text}`' if code else text)
                for _, _, selector, kind, code, separator in columns
                for text in (
                    table_cell(
                        _format_value(_select(row, selector), kind=kind, separator=separator)
                    ),
                )
            )
            + ' |'
            for row in rows
        ],
    ]


def _bullet_lines(value: object, *, code: bool) -> List[str]:
    return [('- `{0}`' if code else '- {0}').format(item) for item in string_list(value)]


def _count_rows(counts: Dict[str, object], keys: Tuple[str, ...]) -> List[Dict[str, object]]:
    return [{'value': key, 'count': counts.get(key, 0)} for key in keys]


def _tool_stack_profile_rows(tool_stacks: Dict[str, object]) -> List[Dict[str, object]]:
    return [
        {
            'stack_name': safe_string(stack.get('name')),
            'variant': safe_string(profile.get('variant')),
            'target': safe_string(profile.get('target')),
            'mode': 'passthrough' if bool(profile.get('passthrough_actions')) else 'declared',
            'actions': profile.get('actions'),
            'default_args': profile.get('default_args'),
            'example_actions': profile.get('example_actions'),
        }
        for stack in mapping_rows(tool_stacks.get('stacks'))
        for profile in mapping_rows(stack.get('launcher_profiles'))
    ]


def _justfile_command_rows(justfile: Dict[str, object]) -> List[Dict[str, object]]:
    return [
        {
            'name': name,
            'command': safe_string(command.get('command')),
            'tool': safe_string(command.get('tool')),
        }
        for recipe in mapping_rows(justfile.get('recipes'))
        for name in (safe_string(recipe.get('name')),)
        for commands in (mapping_rows(recipe.get('commands')),)
        for command in (commands or ({'command': '', 'tool': ''},))
    ]


def _render_table(
    title: str,
    rows: object,
    columns: Tuple[ColumnSpec, ...],
    *,
    skip_empty: bool,
) -> List[str]:
    rows = mapping_rows(rows)
    return [] if skip_empty and not rows else _titled_lines(title, _table_lines(rows, columns))


def _render_piece(payload: Dict[str, object], piece: Tuple[object, ...]) -> List[str]:
    kind, title = (safe_string(part) for part in piece[:2])
    selector, spec, option = (*piece, None, (), False)[2:5]
    value = _select(payload, selector)
    if kind == 'heading':
        return [title]
    if kind in {'metric-list', 'metric-table'}:
        return _render_metrics(title, object_dict(value), spec, table=kind == 'metric-table')
    if kind == 'table':
        return _render_table(title, value, spec, skip_empty=bool(option))
    if kind == 'count-table':
        return _render_table(
            title, _count_rows(object_dict(value), spec), _COUNT_COLUMNS, skip_empty=False
        )
    if kind == 'list':
        return _titled_lines(title, _bullet_lines(value, code=bool(spec)))
    if kind == 'group-lists':
        lines = [title, '']
        group_selector = cast(Tuple[Tuple[str, Selector], ...], selector)
        for index, (heading, item_selector) in enumerate(group_selector):
            if index:
                lines.append('')
            lines.append(heading)
            lines.extend(_bullet_lines(_select(payload, item_selector), code=bool(spec)))
        return lines
    raise ValueError(f'Unsupported markdown piece: {kind}')


def _render_section(
    payload: Dict[str, object], pieces: Tuple[Tuple[object, ...], ...]
) -> List[str]:
    lines: List[str] = []
    for piece in pieces:
        part = _render_piece(payload, piece)
        if not part:
            continue
        if lines:
            lines.append('')
        lines.extend(part)
    return lines


# ============================================================================
# Module State
# ============================================================================

_COUNT_COLUMNS: Tuple[ColumnSpec, ...] = (
    ('Value', '---', 'value', 'text', True, ','),
    ('Count', '---:', 'count', 'int', False, ','),
)
_SUMMARY_METRICS: Tuple[MetricSpec, ...] = tuple(
    (label, target, kind)
    for label, target, _source, _path, kind in QUALITY_TOOL_INVENTORY_SUMMARY_METRICS
)
_PRINCIPLE_SUMMARY_METRICS: Tuple[MetricSpec, ...] = (
    ('Principles', 'principle_count', 'int'),
    ('Declared backends', 'declared_backend_count', 'int'),
    ('Active backends', 'active_backend_count', 'int'),
    ('Adapter-only backends', 'adapted_backend_count', 'int'),
    ('Excepted backends', 'excepted_backend_count', 'int'),
    ('Missing backends', 'missing_backend_count', 'int'),
    ('Coverage', 'backend_coverage_pct', 'pct'),
    ('Fully covered principles', 'fully_covered_principle_count', 'int'),
    ('Excepted principles', 'excepted_principle_count', 'int'),
    ('Partially covered principles', 'partially_covered_principle_count', 'int'),
    ('Uncovered principles', 'uncovered_principle_count', 'int'),
)
_POLICY_MODE_COLUMNS: Tuple[ColumnSpec, ...] = (
    ('Mode', '---', 'mode', 'text', False, ','),
    ('Listed Steps', '---:', 'step_count', 'int', False, ','),
    ('Will Run Steps', '---:', 'will_run_count', 'int', False, ','),
)
_POLICY_STEP_COLUMNS: Tuple[ColumnSpec, ...] = (
    ('Label', '---', 'label', 'text', False, ','),
    ('Tool', '---', 'tool', 'text', True, ','),
    ('Will Run Modes', '---', 'modes_will_run', 'join', True, ','),
    ('Requires', '---', 'requires', 'join', True, ','),
    ('Command', '---', 'command', 'join', True, ' '),
)
_EXTERNAL_QUALITY_COLUMNS: Tuple[ColumnSpec, ...] = (
    ('Tool', '---', 'name', 'text', True, ','),
    ('Category', '---', 'category', 'text', True, ','),
    ('Target', '---', 'target_kind', 'text', True, ','),
    ('Selector', '---', 'target_selector', 'text', True, ','),
    ('Targets', '---:', 'target_count', 'int', False, ','),
    ('Probe', '---', 'runtime_probe', 'bool', False, ','),
    ('Auto-fix', '---', 'auto_fix', 'bool', False, ','),
    (
        'Evidence',
        '---',
        _detail_selector(
            ('entrypoints', 'entrypoints', ','), ('sample-targets', 'sample_targets', ',')
        ),
        'text',
        True,
        ',',
    ),
)
_BACKEND_COLUMNS: Tuple[ColumnSpec, ...] = (
    ('Backend', '---', 'id', 'text', True, ','),
    ('State', '---', 'state', 'text', True, ','),
    ('Principles', '---', 'principle_ids', 'join', True, ','),
    ('Observed Tools', '---', 'observed_tool_tokens', 'join', True, ','),
    ('Repo Paths', '---', 'observed_repo_paths', 'join', True, ','),
    ('Exceptions', '---', 'exception_ids', 'join', True, ','),
)
_PRINCIPLE_COLUMNS: Tuple[ColumnSpec, ...] = (
    ('Principle', '---', 'id', 'text', True, ','),
    ('Status', '---', 'status', 'text', True, ','),
    ('Coverage', '---:', 'coverage_pct', 'pct', False, ','),
    ('Active', '---', 'active_backends', 'join', True, ','),
    ('Adapter-only', '---', 'adapted_backends', 'join', True, ','),
    ('Excepted', '---', 'excepted_backends', 'join', True, ','),
    ('Missing', '---', 'missing_backends', 'join', True, ','),
)
_TOOL_STACK_COLUMNS: Tuple[ColumnSpec, ...] = (
    ('Stack', '---', 'name', 'text', True, ','),
    ('Tier', '---', 'tier', 'text', True, ','),
    ('Proof Lane', '---', 'proof_lane', 'text', True, ','),
    ('Enabled', '---', 'default_enabled', 'bool', False, ','),
    (
        'Runtime Surface',
        '---',
        _detail_selector(('area', 'area', ''), ('launcher', 'launcher', '')),
        'text',
        True,
        ',',
    ),
    ('Variants', '---', 'variant_names', 'join', True, ','),
    (
        'Evidence',
        '---',
        _detail_selector(
            ('profiles', 'launcher_profile_count', ''),
            ('compose', 'compose', ','),
            ('readme', 'readme', ''),
        ),
        'text',
        True,
        ',',
    ),
)
_DELEGATED_PROFILE_COLUMNS: Tuple[ColumnSpec, ...] = (
    ('Stack', '---', 'stack_name', 'text', True, ','),
    ('Variant', '---', 'variant', 'text', True, ','),
    ('Target', '---', 'target', 'text', True, ','),
    ('Mode', '---', 'mode', 'text', True, ','),
    ('Actions', '---', 'actions', 'join', True, ','),
    ('Defaults', '---', 'default_args', 'join', True, ' '),
    (
        'Evidence',
        '---',
        _detail_selector(
            ('examples', 'example_actions', ','),
        ),
        'text',
        True,
        ',',
    ),
)
_PRE_COMMIT_COLUMNS: Tuple[ColumnSpec, ...] = (
    ('Repo', '---', 'repo', 'text', False, ','),
    ('Hook', '---', 'id', 'text', True, ','),
    ('Tool', '---', 'tool', 'text', True, ','),
    ('Stages', '---', 'stages', 'join', True, ','),
    ('Entry', '---', 'entry', 'text', True, ','),
)
_JUSTFILE_COLUMNS: Tuple[ColumnSpec, ...] = (
    ('Recipe', '---', 'name', 'text', True, ','),
    ('Command', '---', 'command', 'text', True, ','),
    ('Tool', '---', 'tool', 'text', True, ','),
)
_SECTIONS = (
    ('summary', (('metric-list', '# Quality Tooling Inventory', None, _SUMMARY_METRICS),)),
    (
        'policy',
        (
            ('table', '## Policy Mode Summary', 'mode_summaries', _POLICY_MODE_COLUMNS, False),
            ('table', '## Policy Steps', 'steps', _POLICY_STEP_COLUMNS, False),
        ),
    ),
    (
        'external_quality_tools',
        (('table', '## External Quality Tools', 'tools', _EXTERNAL_QUALITY_COLUMNS, False),),
    ),
    (
        'principle_tool_backends',
        (
            (
                'metric-table',
                '## Principle Backend Coverage',
                'summary',
                _PRINCIPLE_SUMMARY_METRICS,
            ),
            ('table', '### Backend Evidence', 'backends', _BACKEND_COLUMNS, False),
            ('table', '### Principle Coverage', 'principles', _PRINCIPLE_COLUMNS, False),
        ),
    ),
    (
        'tool_stacks',
        (
            ('heading', '## Tool Stack Posture'),
            ('count-table', 'Tier', 'tier_counts', ('primary', 'extended', 'exploratory')),
            ('count-table', 'Proof Lane', 'proof_lane_counts', ('default', 'scheduled', 'manual')),
            ('count-table', 'Launcher', 'launcher_counts', tuple(TOOL_STACK_LAUNCHER_KINDS)),
            ('table', '', 'stacks', _TOOL_STACK_COLUMNS, False),
            (
                'table',
                '### Command Launcher Profiles',
                _tool_stack_profile_rows,
                _DELEGATED_PROFILE_COLUMNS,
                True,
            ),
        ),
    ),
    ('pre_commit', (('table', '## Pre-commit Hooks', 'hooks', _PRE_COMMIT_COLUMNS, False),)),
    (
        'justfile',
        (('table', '## just Quality Recipes', _justfile_command_rows, _JUSTFILE_COLUMNS, False),),
    ),
    ('lint_configs', (('list', '## Lint Config Files', 'files', True),)),
    (
        'surface_coverage',
        (
            (
                'group-lists',
                '## Uncovered Surfaces',
                (
                    ('### Check surfaces', 'uncovered_check_surfaces'),
                    ('### Run surfaces', 'uncovered_run_surfaces'),
                ),
                True,
            ),
        ),
    ),
)
