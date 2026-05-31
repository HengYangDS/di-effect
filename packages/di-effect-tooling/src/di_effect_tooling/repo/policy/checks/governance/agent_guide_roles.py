"""Shared surface-role row loading for agent guide policy tables.

Responsibility: Parse taxonomy role rows that render owned surface tables.
Usage: Imported by agent guide policy loaders that expose role taxonomy projections.
Boundary: Role row shape only; taxonomy-specific path membership stays with each loader.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string

# ============================================================================
# Public API
# ============================================================================


def load_surface_role_rows(raw: object, *, field: str) -> tuple[RuntimeNamespace, ...]:
    """Return normalized role rows for a taxonomy projection table."""
    if not isinstance(raw, list | tuple):
        raise TypeError(f'Expected {field} list, got {type(raw).__name__}')
    roles = []
    for index, item in enumerate(raw):
        row_field = f'{field}[{index}]'
        table = _require_string_keyed_table(item, row_field)
        roles.append(
            RuntimeNamespace(
                name=require_string(table['name'], field=f'{row_field}.name'),
                owns=require_string(table['owns'], field=f'{row_field}.owns'),
                surface_label=require_string(
                    table['surface_label'],
                    field=f'{row_field}.surface_label',
                ),
                surface_path=require_string(
                    table['surface_path'],
                    field=f'{row_field}.surface_path',
                    normalize_path=True,
                ),
                must_not_own=require_string(
                    table['must_not_own'],
                    field=f'{row_field}.must_not_own',
                ),
            )
        )
    return tuple(roles)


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
