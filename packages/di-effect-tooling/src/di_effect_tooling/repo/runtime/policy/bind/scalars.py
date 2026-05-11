"""Policy loader scalar binding helpers.

Responsibility: bind required scalar or path TOML fields into parser namespaces.
Usage: import from policy modules that project validated TOML tables into module state.
Boundary: namespace binding only; no file loading or cross-table schema validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.runtime.policy.require_scalar import require_bool
from di_effect_tooling.repo.runtime.policy.require_scalar import require_float
from di_effect_tooling.repo.runtime.policy.require_scalar import require_int
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string

# ============================================================================
# Public API
# ============================================================================


def bind_string_fields(
    namespace: Dict[str, object],
    table: Dict[str, object],
    *,
    section: str,
    bindings: Tuple[Tuple[str, str], ...],
) -> None:
    """Bind required string fields from one policy table into one namespace."""
    for target_name, key in bindings:
        namespace[target_name] = require_string(table[key], field=f'{section}.{key}')


def bind_path_fields(
    namespace: Dict[str, object],
    table: Dict[str, object],
    *,
    section: str,
    bindings: Tuple[Tuple[str, str], ...],
) -> None:
    """Bind required normalized path-string fields from one policy table."""
    for target_name, key in bindings:
        namespace[target_name] = require_string(
            table[key],
            field=f'{section}.{key}',
            normalize_path=True,
        )


def bind_path_object_fields(
    namespace: Dict[str, object],
    table: Dict[str, object],
    *,
    section: str,
    bindings: Tuple[Tuple[str, str], ...],
) -> None:
    """Bind required normalized path fields as ``Path`` objects."""
    for target_name, key in bindings:
        namespace[target_name] = Path(
            require_string(
                table[key],
                field=f'{section}.{key}',
                normalize_path=True,
            )
        )


def bind_bool_fields(
    namespace: Dict[str, object],
    table: Dict[str, object],
    *,
    section: str,
    bindings: Tuple[Tuple[str, str], ...],
) -> None:
    """Bind required boolean fields from one policy table."""
    for target_name, key in bindings:
        namespace[target_name] = require_bool(table[key], field=f'{section}.{key}')


def bind_int_fields(
    namespace: Dict[str, object],
    table: Dict[str, object],
    *,
    section: str,
    bindings: Tuple[Tuple[str, str, Optional[int]], ...],
) -> None:
    """Bind required integer fields from one policy table."""
    for target_name, key, minimum in bindings:
        namespace[target_name] = require_int(
            table[key],
            field=f'{section}.{key}',
            minimum=minimum,
        )


def bind_float_fields(
    namespace: Dict[str, object],
    table: Dict[str, object],
    *,
    section: str,
    bindings: Tuple[Tuple[str, str, Optional[float], Optional[float]], ...],
) -> None:
    """Bind required float-like fields from one policy table."""
    for target_name, key, minimum, maximum in bindings:
        namespace[target_name] = require_float(
            table[key],
            field=f'{section}.{key}',
            minimum=minimum,
            maximum=maximum,
        )
