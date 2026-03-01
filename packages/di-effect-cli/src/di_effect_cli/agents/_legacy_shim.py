"""ACP-2 legacy shim helper.

Responsibility: Provide a shared export helper for ACP-2 legacy shim modules.
Usage: Call export_legacy_shim(globals(), source_module, public_names).
Boundary: Only assigns imported symbols, __all__, and _LEGACY_SHIM.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
from typing import Iterable
from typing import Mapping
from typing import MutableMapping
from typing import Sequence

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'export_legacy_constants',
    'export_legacy_shim',
]

# ============================================================================
# Public API
# ============================================================================


def export_legacy_shim(
    namespace: MutableMapping[str, object],
    source_module: str,
    public_names: Sequence[str],
) -> None:
    """Export symbols from the legacy source module into a shim namespace."""
    module = importlib.import_module(source_module)
    for name in public_names:
        namespace[name] = getattr(module, name)
    namespace['_LEGACY_SHIM'] = True
    namespace['__all__'] = list(public_names)


def export_legacy_constants(
    namespace: MutableMapping[str, object],
    source_module: str,
    public_names: Iterable[str],
) -> Mapping[str, object]:
    """Export constants from a source module and return the assigned mapping."""
    module = importlib.import_module(source_module)
    assigned = {}
    for name in public_names:
        value = getattr(module, name)
        namespace[name] = value
        assigned[name] = value
    namespace['__all__'] = list(public_names)
    namespace['_LEGACY_SHIM'] = True
    return assigned
