"""AI Assistant projection policy binding for the agent guide contract.

Responsibility: Bind `.aiassistant/rules` taxonomy rows into the runtime policy namespace.
Usage: Called by the main agent guide contract policy loader.
Boundary: Host wrapper projection taxonomy only; canonical rules remain in the guide contract.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.policy.checks.governance.agent_guide_roles import load_surface_role_rows
from di_effect_tooling.repo.runtime.policy.require_scalar import require_int
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Types and Constants
# ============================================================================

_RETIRED_PYTHON_VERSION = '.'.join(('3', '6'))
_DEFAULT_FORBIDDEN_MARKERS = (
    f'Preserve Python {_RETIRED_PYTHON_VERSION} compatibility',
    f'Python {_RETIRED_PYTHON_VERSION} compatibility where repo policy still requires it',
)

# ============================================================================
# Public API
# ============================================================================


def bind_aiassistant_rules_taxonomy(namespace: dict[str, object], raw: object) -> None:
    """Bind `.aiassistant/rules` taxonomy policy values into ``namespace``."""
    if raw is None:
        raw = {}
    table = _require_string_keyed_table(raw, 'aiassistant_rules_taxonomy')
    path_fields = (
        ('INDEX', 'index_paths', ('.aiassistant/rules/README.md',)),
        ('BASELINE', 'baseline_paths', ('.aiassistant/rules/repo-baseline.md',)),
        ('REVIEW', 'review_paths', ('.aiassistant/rules/self-review.md',)),
        (
            'SCOPED',
            'scoped_paths',
            (
                '.aiassistant/rules/python-implementation.md',
                '.aiassistant/rules/docs-governance.md',
                '.aiassistant/rules/openspec-workflow.md',
                '.aiassistant/rules/mcp-tooling.md',
            ),
        ),
    )
    for namespace_suffix, key, default in path_fields:
        namespace[f'AIASSISTANT_RULES_{namespace_suffix}_PATHS'] = require_string_tuple(
            _table_value(table, key, default=default),
            field=f'aiassistant_rules_taxonomy.{key}',
            normalize_paths=True,
            dedupe=True,
        )
    for namespace_suffix, key, default in (
        ('INDEX', 'max_index_lines', 90),
        ('BASELINE', 'max_baseline_lines', 90),
        ('REVIEW', 'max_review_lines', 90),
        ('SCOPED', 'max_scoped_lines', 70),
    ):
        namespace[f'AIASSISTANT_RULES_MAX_{namespace_suffix}_LINES'] = require_int(
            _table_value(table, key, default=default),
            field=f'aiassistant_rules_taxonomy.{key}',
            minimum=1,
        )
    for namespace_suffix, key, default in (
        ('REQUIRED', 'required_markers', ('thin adapter', 'AGENTS.md')),
        ('FORBIDDEN', 'forbidden_markers', _DEFAULT_FORBIDDEN_MARKERS),
    ):
        namespace[f'AIASSISTANT_RULES_{namespace_suffix}_MARKERS'] = require_string_tuple(
            _table_value(table, key, default=default),
            field=f'aiassistant_rules_taxonomy.{key}',
            dedupe=True,
        )
    namespace['AIASSISTANT_RULES_ROLE_ROWS'] = load_surface_role_rows(
        _table_value(table, 'roles', default=()),
        field='aiassistant_rules_taxonomy.roles',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _require_string_keyed_table(raw: object, field: str) -> dict[str, object]:
    if not isinstance(raw, dict):
        raise TypeError(f'Expected {field} table, got {type(raw).__name__}')
    table: dict[str, object] = {}
    for key, value in raw.items():
        if not isinstance(key, str):
            raise TypeError(f'Expected {field} string keys, got {type(key).__name__}')
        table[key] = value
    return table


def _table_value(table: dict[str, object], key: str, *, default: object = ()) -> object:
    if key in table:
        return table[key]
    return default
