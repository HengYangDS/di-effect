"""Policy loader sequence binding helpers.

Responsibility: bind tuple and regex TOML fields into parser namespaces.
Usage: import from policy modules that project validated collection fields into module state.
Boundary: namespace binding only; no TOML loading or deep template validation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Tuple

from di_effect_tooling.repo.runtime.policy.require_scalar import require_pattern
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Public API
# ============================================================================


def bind_string_tuple_fields(
    namespace: Dict[str, object],
    table: Dict[str, object],
    *,
    section: str,
    bindings: Tuple[Tuple[str, str], ...],
    lower: bool = False,
    dedupe: bool = False,
) -> None:
    """Bind required string-tuple fields from one policy table."""
    for target_name, key in bindings:
        namespace[target_name] = require_string_tuple(
            table[key],
            field=f'{section}.{key}',
            lower=lower,
            dedupe=dedupe,
        )


def bind_pattern_fields(
    namespace: Dict[str, object],
    table: Dict[str, object],
    *,
    section: str,
    bindings: Tuple[Tuple[str, str, int], ...],
) -> None:
    """Bind required compiled regex pattern fields from one policy table."""
    for target_name, key, flags in bindings:
        namespace[target_name] = require_pattern(
            table[key],
            field=f'{section}.{key}',
            flags=flags,
        )


def bind_path_tuple_fields(
    namespace: Dict[str, object],
    table: Dict[str, object],
    *,
    section: str,
    bindings: Tuple[Tuple[str, str], ...],
    dedupe: bool = False,
) -> None:
    """Bind required normalized path-tuple fields from one policy table."""
    for target_name, key in bindings:
        namespace[target_name] = require_string_tuple(
            table[key],
            field=f'{section}.{key}',
            normalize_paths=True,
            dedupe=dedupe,
        )
