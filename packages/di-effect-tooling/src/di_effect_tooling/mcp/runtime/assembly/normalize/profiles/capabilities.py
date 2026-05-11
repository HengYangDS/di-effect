"""MCP assembly capability normalization helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Tuple

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.mcp.runtime.assembly.constants import CAPABILITY_CARDINALITIES
from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_mapping
from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_non_empty_str

# ============================================================================
# Public API
# ============================================================================


def normalize_capabilities(value: object) -> Dict[str, Dict[str, object]]:
    """Normalize capability definitions."""
    payload = require_mapping(value, key='capabilities')
    capabilities: Dict[str, Dict[str, object]] = {}
    for capability_name, raw_capability in payload.items():
        capability = require_non_empty_str(capability_name, key='capabilities').lower()
        if capability in capabilities:
            raise ConfigError(
                'Duplicate capability definition', key='capabilities', capability=capability
            )
        capability_mapping = require_mapping(raw_capability, key='capabilities')
        for key in capability_mapping:
            if key not in ('cardinality', 'description'):
                raise ConfigError('Unknown capability key', key=key, capability=capability)
        cardinality = require_non_empty_str(
            capability_mapping['cardinality'], key='capabilities.cardinality'
        ).lower()
        if cardinality not in CAPABILITY_CARDINALITIES:
            raise ConfigError(
                'Invalid capability cardinality',
                key='capabilities.cardinality',
                capability=capability,
                allowed=', '.join(CAPABILITY_CARDINALITIES),
            )
        capabilities[capability] = {
            'cardinality': cardinality,
            'description': str(capability_mapping.get('description', '') or ''),
        }
    if not capabilities:
        raise ConfigError('At least one capability is required', key='capabilities')
    return capabilities


def validate_capability_order(
    capability_order: Tuple[str, ...], capabilities: Mapping[str, object]
) -> None:
    """Validate that capability_order matches the capability set exactly."""
    capability_names = set(capabilities.keys())
    order_names = set(capability_order)
    if capability_names != order_names:
        missing = sorted(capability_names.difference(order_names))
        extra = sorted(order_names.difference(capability_names))
        raise ConfigError(
            'capability_order must match capability keys exactly',
            key='capability_order',
            missing=','.join(missing),
            extra=','.join(extra),
        )
