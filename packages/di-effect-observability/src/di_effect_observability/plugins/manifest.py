"""Plugin manifest definitions for observability extensions.

Responsibility: Define plugin manifest definitions for observability extensions.
Usage: Use to emit structured logs or metrics.
Boundary: No runtime behavior beyond definitions.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.events.constants import EVENT_SCHEMA_VERSION
from di_effect_core.normalize.sequence import normalize_str_sequence
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.normalize.strings import normalize_optional_str
from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class PluginManifest:
    """Manifest describing plugin capabilities and event coverage."""

    name: str
    plugin_type: str
    capabilities: tuple[str, ...] = field(factory=tuple)
    events: tuple[str, ...] = field(factory=tuple)
    schema_version: int = EVENT_SCHEMA_VERSION
    version: str | None = None

    def __attrs_post_init__(self) -> None:
        """Normalize fields after initialization."""
        object.__setattr__(self, 'name', normalize_non_empty_str(self.name, field='name'))
        object.__setattr__(
            self, 'plugin_type', normalize_non_empty_str(self.plugin_type, field='plugin_type')
        )
        object.__setattr__(
            self,
            'capabilities',
            normalize_str_sequence(self.capabilities or (), field='capabilities'),
        )
        object.__setattr__(
            self,
            'events',
            normalize_str_sequence(self.events or (), field='events'),
        )
        object.__setattr__(
            self,
            'version',
            normalize_optional_str(self.version, field='version'),
        )
        if not isinstance(self.schema_version, int) or self.schema_version < 1:
            raise ValueError('schema_version must be a positive integer')
