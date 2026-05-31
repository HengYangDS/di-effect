"""Agent guide contract policy helpers.

Responsibility: Load tracked agent-entrypoint contracts from policy TOML.
Usage: Import constants in agent guidance checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from functools import lru_cache
from pathlib import Path
from typing import cast

from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_path_tuple_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import stabilize_current_module_spec
from di_effect_tooling.repo.runtime.policy.loading import toml_policy_values
from di_effect_tooling.repo.runtime.policy.require_scalar import require_int
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Types and Constants
# ============================================================================

_AGENT_GUIDE_CONTRACT_POLICY_ENV = 'DI_EFFECT_AGENT_GUIDE_CONTRACT_POLICY_PATH'
_AGENT_GUIDE_CONTRACT_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/agent_guide_contract.toml')
AGENT_GUIDE_CONTRACT_POLICY_PATH = _AGENT_GUIDE_CONTRACT_POLICY_DEFAULT_PATH.as_posix()

# ============================================================================
# Public API
# ============================================================================


@lru_cache(maxsize=1)
def load_agent_guide_contract_policy() -> RuntimeNamespace:
    """Return the cached agent guide contract policy projection."""
    stabilize_current_module_spec(globals())
    return RuntimeNamespace(
        **toml_policy_values(
            _apply_payload,
            _AGENT_GUIDE_CONTRACT_POLICY_ENV,
            _AGENT_GUIDE_CONTRACT_POLICY_DEFAULT_PATH,
        )
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _apply_payload(namespace: dict[str, object], payload: dict) -> None:
    module_globals = namespace
    root_agents = payload['root_agents']
    rules_root = payload['rules_root']
    agent_guide = payload['agent_guide']
    agent_protocol_surfaces = payload['agent_protocol_surfaces']
    agent_rules_taxonomy = payload.get('agent_rules_taxonomy', {})
    rule_contracts = payload.get('rule_contracts', {})
    guideline_taxonomy = payload.get('guideline_taxonomy', {})
    rule_surfaces = payload.get('rule_surfaces', [])

    bind_string_tuple_fields(
        module_globals,
        root_agents,
        section='root_agents',
        bindings=(
            ('ROOT_AGENTS_REQUIRED_SECTIONS', 'sections'),
            ('ROOT_AGENTS_OPERATING_RULE_MARKERS', 'operating_rule_markers'),
        ),
        dedupe=True,
    )
    bind_path_tuple_fields(
        module_globals,
        root_agents,
        section='root_agents',
        bindings=(('ROOT_AGENTS_CANONICAL_SURFACES', 'canonical_surfaces'),),
        dedupe=True,
    )
    bind_string_tuple_fields(
        module_globals,
        rules_root,
        section='rules_root',
        bindings=(
            ('RULES_ROOT_REQUIRED_SECTIONS', 'sections'),
            ('RULES_ROOT_TAO_ALIGNMENT_MARKERS', 'tao_alignment_markers'),
            ('RULES_ROOT_COVERAGE_TABLE_HEADERS', 'coverage_table_headers'),
            ('RULES_ROOT_COVERAGE_SURFACE_MARKERS', 'coverage_surface_markers'),
        ),
        dedupe=True,
    )
    authority_rows = _load_rules_root_authority_rows(
        _table_value(rules_root, 'authority_rows', default=()),
    )
    rule_kernel_rows = _load_rules_root_rule_kernel_rows(
        _table_value(rules_root, 'rule_kernel_rows', default=()),
    )
    coverage_axis_rows = _load_rules_root_coverage_axis_rows(
        _table_value(rules_root, 'coverage_axis_rows', default=()),
    )
    header_grammar_rows = _load_rules_root_header_grammar_rows(
        _table_value(rules_root, 'header_grammar_rows', default=()),
    )
    placement_rows = _load_rules_root_placement_rows(
        _table_value(rules_root, 'placement_rows', default=()),
    )
    entry_point_rows = _load_rules_root_entry_point_rows(
        _table_value(rules_root, 'entry_point_rows', default=()),
    )
    namespace['RULES_ROOT_AUTHORITY_ROWS'] = authority_rows
    namespace['RULES_ROOT_RULE_KERNEL_ROWS'] = rule_kernel_rows
    namespace['RULES_ROOT_COVERAGE_AXIS_ROWS'] = coverage_axis_rows
    namespace['RULES_ROOT_HEADER_GRAMMAR_ROWS'] = header_grammar_rows
    namespace['RULES_ROOT_PLACEMENT_ROWS'] = placement_rows
    namespace['RULES_ROOT_ENTRY_POINT_ROWS'] = entry_point_rows
    namespace['RULES_ROOT_AUTHORITY_ORDER'] = _derive_authority_order(authority_rows)
    namespace['RULES_ROOT_RULE_KERNEL_FIELDS'] = _derive_rule_kernel_fields(rule_kernel_rows)
    namespace['RULES_ROOT_COVERAGE_AXES'] = _derive_coverage_axes(coverage_axis_rows)
    namespace['RULES_ROOT_ENTRY_POINTS'] = _derive_entry_points(entry_point_rows)
    bind_string_tuple_fields(
        module_globals,
        agent_guide,
        section='agent_guide',
        bindings=(
            ('AGENT_GUIDE_REQUIRED_SECTIONS', 'sections'),
            ('AGENT_GUIDE_EXECUTION_MARKERS', 'execution_markers'),
            ('AGENT_GUIDE_REPORTING_MARKERS', 'reporting_markers'),
        ),
        dedupe=True,
    )
    namespace['AGENT_GUIDE_MAX_HEADING_LEVEL'] = require_int(
        _table_value(agent_guide, 'max_heading_level', default=6),
        field='agent_guide.max_heading_level',
        minimum=1,
    )
    agent_guide_authority_rows = _load_labeled_path_group_rows(
        _table_value(agent_guide, 'authority_rows', default=()),
        field='agent_guide.authority_rows',
    )
    agent_guide_required_reading_rows = _load_labeled_path_rows(
        _table_value(agent_guide, 'required_reading_rows', default=()),
        field='agent_guide.required_reading_rows',
    )
    namespace['AGENT_GUIDE_AUTHORITY_ROWS'] = agent_guide_authority_rows
    namespace['AGENT_GUIDE_REQUIRED_READING_ROWS'] = agent_guide_required_reading_rows
    namespace['AGENT_GUIDE_AUTHORITY_ORDER'] = _derive_authority_order(agent_guide_authority_rows)
    namespace['AGENT_GUIDE_REQUIRED_READING'] = tuple(
        row.path for row in agent_guide_required_reading_rows
    )
    bind_path_tuple_fields(
        module_globals,
        agent_protocol_surfaces,
        section='agent_protocol_surfaces',
        bindings=(
            ('AGENT_PROTOCOL_SURFACE_EXACT_PATHS', 'exact_paths'),
            ('AGENT_PROTOCOL_SURFACE_PREFIX_PATHS', 'prefix_paths'),
            ('AGENT_PROTOCOL_SURFACE_GLOB_PATHS', 'glob_paths'),
        ),
        dedupe=True,
    )
    _bind_agent_rules_taxonomy(module_globals, agent_rules_taxonomy)
    _bind_rule_contracts(module_globals, rule_contracts)
    _bind_guideline_taxonomy(module_globals, guideline_taxonomy)
    module_globals['RULE_SURFACE_CONTRACTS'] = _load_rule_surface_contracts(rule_surfaces)


def _bind_rule_contracts(namespace: dict[str, object], raw: object) -> None:
    if raw is None:
        raw = {}
    table = _require_string_keyed_table(raw, 'rule_contracts')
    namespace['RULE_CONTRACT_PATH_GLOBS'] = require_string_tuple(
        _table_value(table, 'path_globs'),
        field='rule_contracts.path_globs',
        dedupe=True,
    )
    namespace['RULE_CONTRACT_REFERENCE_PATH_GLOBS'] = require_string_tuple(
        _table_value(table, 'reference_path_globs'),
        field='rule_contracts.reference_path_globs',
        dedupe=True,
    )
    namespace['RULE_CONTRACT_MAX_HEADING_LEVEL'] = require_int(
        _table_value(table, 'max_heading_level', default=6),
        field='rule_contracts.max_heading_level',
        minimum=1,
    )
    namespace['RULE_CONTRACT_ALL_RULES_MAX_HEADING_LEVEL'] = require_int(
        _table_value(table, 'all_rules_max_heading_level', default=3),
        field='rule_contracts.all_rules_max_heading_level',
        minimum=1,
    )
    namespace['RULE_CONTRACT_FIELDS'] = require_string_tuple(
        _table_value(table, 'contract_fields'),
        field='rule_contracts.contract_fields',
        dedupe=True,
    )
    namespace['RULE_CONTRACT_REFERENCE_MARKERS'] = require_string_tuple(
        _table_value(table, 'reference_markers'),
        field='rule_contracts.reference_markers',
        dedupe=True,
    )
    namespace['RULE_CONTRACT_DISALLOWED_PATH_PREFIXES'] = require_string_tuple(
        _table_value(table, 'disallowed_path_prefixes'),
        field='rule_contracts.disallowed_path_prefixes',
        dedupe=True,
    )


def _bind_agent_rules_taxonomy(namespace: dict[str, object], raw: object) -> None:
    if raw is None:
        raw = {}
    table = _require_string_keyed_table(raw, 'agent_rules_taxonomy')
    namespace['AGENT_RULES_ENTRYPOINT_PATHS'] = require_string_tuple(
        _table_value(table, 'entrypoint_paths', default=('rules/agents/agents.md',)),
        field='agent_rules_taxonomy.entrypoint_paths',
        normalize_paths=True,
        dedupe=True,
    )
    namespace['AGENT_RULES_PROTOCOL_PATHS'] = require_string_tuple(
        _table_value(table, 'protocol_paths'),
        field='agent_rules_taxonomy.protocol_paths',
        normalize_paths=True,
        dedupe=True,
    )
    namespace['AGENT_RULES_DIRECTIVE_PATHS'] = require_string_tuple(
        _table_value(table, 'directive_paths'),
        field='agent_rules_taxonomy.directive_paths',
        normalize_paths=True,
        dedupe=True,
    )
    namespace['AGENT_RULES_MAX_ENTRYPOINT_LINES'] = require_int(
        _table_value(table, 'max_entrypoint_lines', default=240),
        field='agent_rules_taxonomy.max_entrypoint_lines',
        minimum=1,
    )
    namespace['AGENT_RULES_MAX_PROTOCOL_LINES'] = require_int(
        _table_value(table, 'max_protocol_lines', default=420),
        field='agent_rules_taxonomy.max_protocol_lines',
        minimum=1,
    )
    namespace['AGENT_RULES_MAX_DIRECTIVE_LINES'] = require_int(
        _table_value(table, 'max_directive_lines', default=180),
        field='agent_rules_taxonomy.max_directive_lines',
        minimum=1,
    )
    namespace['AGENT_RULES_ROLE_ROWS'] = _load_agent_rules_role_rows(
        _table_value(table, 'roles', default=()),
    )


def _bind_guideline_taxonomy(namespace: dict[str, object], raw: object) -> None:
    if raw is None:
        raw = {}
    table = _require_string_keyed_table(raw, 'guideline_taxonomy')
    namespace['GUIDELINE_ENTRYPOINT_PATH'] = require_string(
        _table_value(table, 'entrypoint_path', default='rules/guidelines.md'),
        field='guideline_taxonomy.entrypoint_path',
        normalize_path=True,
    )
    namespace['GUIDELINE_INDEX_PATHS'] = require_string_tuple(
        _table_value(
            table,
            'index_paths',
            default=(_table_value(table, 'index_path', default='rules/guidelines/README.md'),),
        ),
        field='guideline_taxonomy.index_paths',
        normalize_paths=True,
        dedupe=True,
    )
    namespace['GUIDELINE_DECISION_PATHS'] = require_string_tuple(
        _table_value(table, 'decision_paths'),
        field='guideline_taxonomy.decision_paths',
        normalize_paths=True,
        dedupe=True,
    )
    namespace['GUIDELINE_METADATA_PATHS'] = require_string_tuple(
        _table_value(table, 'metadata_paths'),
        field='guideline_taxonomy.metadata_paths',
        normalize_paths=True,
        dedupe=True,
    )
    namespace['GUIDELINE_REFERENCE_PATHS'] = require_string_tuple(
        _table_value(table, 'reference_paths'),
        field='guideline_taxonomy.reference_paths',
        normalize_paths=True,
        dedupe=True,
    )
    namespace['GUIDELINE_BUNDLE_SOURCE_PATHS'] = require_string_tuple(
        _table_value(table, 'bundle_order'),
        field='guideline_taxonomy.bundle_order',
        normalize_paths=True,
        dedupe=True,
    )
    namespace['GUIDELINE_MAX_INDEX_LINES'] = require_int(
        _table_value(table, 'max_index_lines', default=80),
        field='guideline_taxonomy.max_index_lines',
        minimum=1,
    )
    namespace['GUIDELINE_MAX_DECISION_LINES'] = require_int(
        _table_value(table, 'max_decision_lines', default=220),
        field='guideline_taxonomy.max_decision_lines',
        minimum=1,
    )
    namespace['GUIDELINE_MAX_METADATA_LINES'] = require_int(
        _table_value(table, 'max_metadata_lines', default=80),
        field='guideline_taxonomy.max_metadata_lines',
        minimum=1,
    )
    namespace['GUIDELINE_MAX_REFERENCE_LINES'] = require_int(
        _table_value(table, 'max_reference_lines', default=240),
        field='guideline_taxonomy.max_reference_lines',
        minimum=1,
    )
    namespace['GUIDELINE_ROUTE_STEPS'] = _load_guideline_route_steps(
        _table_value(table, 'route_steps', default=()),
    )
    namespace['GUIDELINE_ROLE_ROWS'] = _load_guideline_role_rows(
        _table_value(table, 'roles', default=()),
    )


def _derive_authority_order(rows: tuple[RuntimeNamespace, ...]) -> tuple[str, ...]:
    return tuple(path for row in rows for path in row.paths)


def _derive_rule_kernel_fields(rows: tuple[RuntimeNamespace, ...]) -> tuple[str, ...]:
    return tuple(row.field for row in rows)


def _derive_coverage_axes(rows: tuple[RuntimeNamespace, ...]) -> tuple[str, ...]:
    return tuple(row.axis for row in rows)


def _derive_entry_points(rows: tuple[RuntimeNamespace, ...]) -> tuple[str, ...]:
    return tuple(row.surface_path for row in rows)


def _load_guideline_route_steps(raw: object) -> tuple[RuntimeNamespace, ...]:
    if not isinstance(raw, list | tuple):
        raise TypeError(f'Expected guideline_taxonomy.route_steps list, got {type(raw).__name__}')
    steps = []
    for index, item in enumerate(raw):
        field = f'guideline_taxonomy.route_steps[{index}]'
        table = _require_string_keyed_table(item, field)
        paths = require_string_tuple(
            table['paths'],
            field=f'{field}.paths',
            normalize_paths=True,
            dedupe=True,
        )
        if not paths:
            raise ValueError(f'{field}.paths must contain at least one path')
        steps.append(
            RuntimeNamespace(
                step=require_string(table['step'], field=f'{field}.step'),
                paths=paths,
                use_when=require_string(table['use_when'], field=f'{field}.use_when'),
            )
        )
    return tuple(steps)


def _load_rules_root_authority_rows(raw: object) -> tuple[RuntimeNamespace, ...]:
    return _load_labeled_path_group_rows(raw, field='rules_root.authority_rows')


def _load_labeled_path_group_rows(raw: object, *, field: str) -> tuple[RuntimeNamespace, ...]:
    if not isinstance(raw, list | tuple):
        raise TypeError(f'Expected {field} list, got {type(raw).__name__}')
    rows = []
    for index, item in enumerate(raw):
        row_field = f'{field}[{index}]'
        table = _require_string_keyed_table(item, row_field)
        raw_paths = table.get('paths', [])
        paths = require_string_tuple(
            raw_paths,
            field=f'{row_field}.paths',
            normalize_paths=True,
            dedupe=True,
        )
        rows.append(
            RuntimeNamespace(
                label=require_string(table['label'], field=f'{row_field}.label'),
                paths=paths,
                path_labels=_matching_string_tuple(
                    table.get('path_labels', []),
                    field=f'{row_field}.path_labels',
                    expected_count=len(paths),
                ),
                detail=_optional_string(table.get('detail', ''), field=f'{row_field}.detail'),
            )
        )
    return tuple(rows)


def _load_labeled_path_rows(raw: object, *, field: str) -> tuple[RuntimeNamespace, ...]:
    if not isinstance(raw, list | tuple):
        raise TypeError(f'Expected {field} list, got {type(raw).__name__}')
    rows = []
    for index, item in enumerate(raw):
        row_field = f'{field}[{index}]'
        table = _require_string_keyed_table(item, row_field)
        rows.append(
            RuntimeNamespace(
                path=require_string(
                    table['path'],
                    field=f'{row_field}.path',
                    normalize_path=True,
                ),
                label=_optional_string(table.get('label', ''), field=f'{row_field}.label'),
                detail=_optional_string(table.get('detail', ''), field=f'{row_field}.detail'),
            )
        )
    return tuple(rows)


def _load_rules_root_rule_kernel_rows(raw: object) -> tuple[RuntimeNamespace, ...]:
    if not isinstance(raw, list | tuple):
        raise TypeError(f'Expected rules_root.rule_kernel_rows list, got {type(raw).__name__}')
    rows = []
    for index, item in enumerate(raw):
        field = f'rules_root.rule_kernel_rows[{index}]'
        table = _require_string_keyed_table(item, field)
        rows.append(
            RuntimeNamespace(
                field=require_string(table['field'], field=f'{field}.field'),
                requirement=require_string(table['requirement'], field=f'{field}.requirement'),
            )
        )
    return tuple(rows)


def _load_rules_root_coverage_axis_rows(raw: object) -> tuple[RuntimeNamespace, ...]:
    if not isinstance(raw, list | tuple):
        raise TypeError(f'Expected rules_root.coverage_axis_rows list, got {type(raw).__name__}')
    rows = []
    for index, item in enumerate(raw):
        field = f'rules_root.coverage_axis_rows[{index}]'
        table = _require_string_keyed_table(item, field)
        rows.append(
            RuntimeNamespace(
                axis=require_string(table['axis'], field=f'{field}.axis'),
                required_resolution=require_string(
                    table['required_resolution'],
                    field=f'{field}.required_resolution',
                ),
            )
        )
    return tuple(rows)


def _load_rules_root_header_grammar_rows(raw: object) -> tuple[RuntimeNamespace, ...]:
    if not isinstance(raw, list | tuple):
        raise TypeError(f'Expected rules_root.header_grammar_rows list, got {type(raw).__name__}')
    rows = []
    for index, item in enumerate(raw):
        field = f'rules_root.header_grammar_rows[{index}]'
        table = _require_string_keyed_table(item, field)
        rows.append(
            RuntimeNamespace(
                level=require_string(table['level'], field=f'{field}.level'),
                meaning=require_string(table['meaning'], field=f'{field}.meaning'),
                stop=require_string(table['stop'], field=f'{field}.stop'),
            )
        )
    return tuple(rows)


def _load_rules_root_placement_rows(raw: object) -> tuple[RuntimeNamespace, ...]:
    if not isinstance(raw, list | tuple):
        raise TypeError(f'Expected rules_root.placement_rows list, got {type(raw).__name__}')
    rows = []
    for index, item in enumerate(raw):
        field = f'rules_root.placement_rows[{index}]'
        table = _require_string_keyed_table(item, field)
        rows.append(
            RuntimeNamespace(
                surface_label=require_string(
                    table['surface_label'],
                    field=f'{field}.surface_label',
                ),
                surface_path=require_string(
                    table['surface_path'],
                    field=f'{field}.surface_path',
                    normalize_path=True,
                ),
                owns=require_string(table['owns'], field=f'{field}.owns'),
                must_not_own=require_string(
                    table['must_not_own'],
                    field=f'{field}.must_not_own',
                ),
            )
        )
    return tuple(rows)


def _load_rules_root_entry_point_rows(raw: object) -> tuple[RuntimeNamespace, ...]:
    if not isinstance(raw, list | tuple):
        raise TypeError(f'Expected rules_root.entry_point_rows list, got {type(raw).__name__}')
    rows = []
    for index, item in enumerate(raw):
        field = f'rules_root.entry_point_rows[{index}]'
        table = _require_string_keyed_table(item, field)
        rows.append(
            RuntimeNamespace(
                audience=require_string(table['audience'], field=f'{field}.audience'),
                surface_path=require_string(
                    table['surface_path'],
                    field=f'{field}.surface_path',
                    normalize_path=True,
                ),
            )
        )
    return tuple(rows)


def _load_guideline_role_rows(raw: object) -> tuple[RuntimeNamespace, ...]:
    if not isinstance(raw, list | tuple):
        raise TypeError(f'Expected guideline_taxonomy.roles list, got {type(raw).__name__}')
    roles = []
    for index, item in enumerate(raw):
        field = f'guideline_taxonomy.roles[{index}]'
        table = _require_string_keyed_table(item, field)
        roles.append(
            RuntimeNamespace(
                name=require_string(table['name'], field=f'{field}.name'),
                owns=require_string(table['owns'], field=f'{field}.owns'),
                surface_label=require_string(
                    table['surface_label'],
                    field=f'{field}.surface_label',
                ),
                surface_path=require_string(
                    table['surface_path'],
                    field=f'{field}.surface_path',
                    normalize_path=True,
                ),
                must_not_own=require_string(
                    table['must_not_own'],
                    field=f'{field}.must_not_own',
                ),
            )
        )
    return tuple(roles)


def _load_agent_rules_role_rows(raw: object) -> tuple[RuntimeNamespace, ...]:
    if not isinstance(raw, list | tuple):
        raise TypeError(f'Expected agent_rules_taxonomy.roles list, got {type(raw).__name__}')
    roles = []
    for index, item in enumerate(raw):
        field = f'agent_rules_taxonomy.roles[{index}]'
        table = _require_string_keyed_table(item, field)
        roles.append(
            RuntimeNamespace(
                name=require_string(table['name'], field=f'{field}.name'),
                owns=require_string(table['owns'], field=f'{field}.owns'),
                surface_label=require_string(
                    table['surface_label'],
                    field=f'{field}.surface_label',
                ),
                surface_path=require_string(
                    table['surface_path'],
                    field=f'{field}.surface_path',
                    normalize_path=True,
                ),
                must_not_own=require_string(
                    table['must_not_own'],
                    field=f'{field}.must_not_own',
                ),
            )
        )
    return tuple(roles)


def _load_rule_surface_contracts(raw: object) -> tuple[RuntimeNamespace, ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected rule_surfaces list, got {type(raw).__name__}')
    contracts = []
    for index, item in enumerate(raw):
        field = f'rule_surfaces[{index}]'
        table = _require_string_keyed_table(item, field)
        contracts.append(
            RuntimeNamespace(
                path=require_string(table['path'], field=f'{field}.path', normalize_path=True),
                sections=require_string_tuple(
                    table['sections'],
                    field=f'{field}.sections',
                    dedupe=True,
                ),
                max_heading_level=require_int(
                    table.get('max_heading_level', 6),
                    field=f'{field}.max_heading_level',
                    minimum=1,
                ),
                markers=require_string_tuple(
                    table.get('markers', []),
                    field=f'{field}.markers',
                    dedupe=True,
                ),
            )
        )
    return tuple(contracts)


def _require_string_keyed_table(raw: object, field: str) -> dict[str, object]:
    if not isinstance(raw, dict):
        raise TypeError(f'Expected {field} table, got {type(raw).__name__}')
    table: dict[str, object] = {}
    for key, value in cast(dict[object, object], raw).items():
        if not isinstance(key, str):
            raise TypeError(f'Expected {field} string keys, got {type(key).__name__}')
        table[key] = value
    return table


def _optional_string(raw: object, *, field: str) -> str:
    if raw is None:
        return ''
    if not isinstance(raw, str):
        raise TypeError(f'Expected {field} str, got {type(raw).__name__}')
    return raw.strip()


def _matching_string_tuple(
    raw: object,
    *,
    field: str,
    expected_count: int,
) -> tuple[str, ...]:
    values = require_string_tuple(raw, field=field, dedupe=False)
    if values and len(values) != expected_count:
        raise ValueError(f'{field} must match paths length')
    return values


def _table_value(table: dict[str, object], key: str, *, default: object = ()) -> object:
    if key in table:
        return table[key]
    return default
