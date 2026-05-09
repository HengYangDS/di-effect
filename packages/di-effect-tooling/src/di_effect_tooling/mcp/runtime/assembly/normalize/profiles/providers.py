"""MCP assembly provider normalization helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.mcp.runtime.assembly.constants import ASSEMBLY_PROVIDER_KEYS
from di_effect_tooling.mcp.runtime.configuration.schema.normalization import (
    normalize_optional_name_list,
)
from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_mapping
from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_non_empty_str

# ============================================================================
# Public API
# ============================================================================


def normalize_providers(  # noqa: C901
    value: object,
    *,
    capabilities: Mapping[str, Dict[str, object]],
    components: Mapping[str, Dict[str, object]],
) -> Dict[str, Dict[str, Dict[str, object]]]:
    """Normalize provider groups by capability."""
    payload = require_mapping(value, key='providers')
    providers: Dict[str, Dict[str, Dict[str, object]]] = {}
    for capability_name, raw_provider_group in payload.items():
        capability = require_non_empty_str(capability_name, key='providers').lower()
        if capability not in capabilities:
            raise ConfigError(
                'Provider group references unknown capability',
                key='providers',
                capability=capability,
            )
        group_mapping = require_mapping(raw_provider_group, key='providers')
        group: Dict[str, Dict[str, object]] = {}
        for provider_name, raw_provider in group_mapping.items():
            provider = require_non_empty_str(provider_name, key='providers').lower()
            if provider in group:
                raise ConfigError(
                    'Duplicate provider in capability group',
                    key='providers',
                    capability=capability,
                    provider=provider,
                )
            provider_mapping = require_mapping(raw_provider, key='providers')
            for key in provider_mapping:
                if key not in ASSEMBLY_PROVIDER_KEYS:
                    raise ConfigError(
                        'Unknown provider key', key=key, capability=capability, provider=provider
                    )
            component_names = normalize_optional_name_list(
                provider_mapping.get('components'), key='providers.components'
            )
            for component_name in component_names:
                if component_name not in components:
                    raise ConfigError(
                        'Provider references unknown component',
                        key='providers.components',
                        capability=capability,
                        provider=provider,
                        component=component_name,
                    )
            group[provider] = {
                'components': tuple(component_names),
                'required_env': normalize_optional_name_list(
                    provider_mapping.get('required_env'), key='providers.required_env'
                ),
                'description': str(provider_mapping.get('description', '') or ''),
            }
        if not group:
            raise ConfigError(
                'Capability provider group must not be empty',
                key='providers',
                capability=capability,
            )
        providers[capability] = group
    missing_capability_groups = sorted(set(capabilities.keys()).difference(providers.keys()))
    if missing_capability_groups:
        raise ConfigError(
            'Missing provider groups for capabilities',
            key='providers',
            missing=','.join(missing_capability_groups),
        )
    return providers
