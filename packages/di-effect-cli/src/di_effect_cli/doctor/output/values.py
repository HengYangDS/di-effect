"""Doctor config output contracts.

Responsibility: Define serializable config-value payloads for doctor commands.
Usage: Use when rendering resolved configuration values.
Boundary: Does not perform validation or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from attrs import frozen

from di_effect_cli.doctor.output.serializers import safe_json

# ============================================================================
# Public API
# ============================================================================


@frozen
class ConfigValue:
    """Serializable view of a resolved configuration value."""

    key: str
    value: object
    source: str

    def to_dict(self) -> dict:
        """Serialize the config value for output."""
        return {
            'value': safe_json(self.value),
            'source': self.source,
        }
