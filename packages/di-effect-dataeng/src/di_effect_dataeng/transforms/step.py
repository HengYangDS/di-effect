"""Transform step definition.

Responsibility: Define a single named transform step.
Usage: Construct steps with a callable and metadata.
Boundary: No orchestration or reporting.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Mapping

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'TransformStep',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class TransformStep:
    """Single transformation step."""

    name: str
    transform: Callable[[Any], Any]
    metadata: Mapping[str, Any] = field(factory=dict)

    def __attrs_post_init__(self) -> None:
        """Validate and normalize step metadata."""
        name = normalize_non_empty_str(self.name, field='name')
        object.__setattr__(self, 'name', name)
        if not isinstance(self.metadata, Mapping):
            raise TypeError('metadata must be a mapping')
        object.__setattr__(self, 'metadata', dict(self.metadata))

    def apply(self, data: Any) -> Any:
        """Apply the transform to input data."""
        return self.transform(data)
