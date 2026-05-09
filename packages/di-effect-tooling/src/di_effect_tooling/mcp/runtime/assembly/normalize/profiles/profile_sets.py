"""MCP assembly profile-set normalization helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Tuple

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.mcp.runtime.assembly.constants import ASSEMBLY_PROFILE_KEYS
from di_effect_tooling.mcp.runtime.configuration.schema.normalization import (
    normalize_optional_name_list,
)
from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_mapping
from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_non_empty_str

# ============================================================================
# Public API
# ============================================================================


def normalize_profiles(  # noqa: C901
    value: object,
    *,
    capabilities: Mapping[str, Dict[str, object]],
    providers: Mapping[str, Mapping[str, Dict[str, object]]],
) -> Dict[str, Dict[str, object]]:
    """Normalize profile inheritance and provider selection declarations."""
    payload = require_mapping(value, key='profiles')
    profiles: Dict[str, Dict[str, object]] = {}
    for profile_name, raw_profile in payload.items():
        profile = require_non_empty_str(profile_name, key='profiles').lower()
        if profile in profiles:
            raise ConfigError('Duplicate profile definition', key='profiles', profile=profile)
        profile_mapping = require_mapping(raw_profile, key='profiles')
        for key in profile_mapping:
            if key not in ASSEMBLY_PROFILE_KEYS:
                raise ConfigError('Unknown profile key', key=key, profile=profile)
        extends_raw = profile_mapping.get('extends')
        extends = None
        if extends_raw is not None:
            extends = require_non_empty_str(extends_raw, key='profiles.extends').lower()
        providers_mapping: Dict[str, str] = {}
        providers_mapping_raw = profile_mapping.get('providers')
        if providers_mapping_raw is not None:
            providers_payload = require_mapping(providers_mapping_raw, key='profiles.providers')
            for capability_name, provider_name in providers_payload.items():
                capability = require_non_empty_str(
                    capability_name, key='profiles.providers'
                ).lower()
                if capability not in capabilities:
                    raise ConfigError(
                        'Profile references unknown capability',
                        key='profiles.providers',
                        profile=profile,
                        capability=capability,
                    )
                provider = require_non_empty_str(provider_name, key='profiles.providers').lower()
                if provider not in providers[capability]:
                    raise ConfigError(
                        'Profile references unknown provider',
                        key='profiles.providers',
                        profile=profile,
                        capability=capability,
                        provider=provider,
                    )
                providers_mapping[capability] = provider
        profiles[profile] = {
            'extends': extends,
            'providers': providers_mapping,
            'description': str(profile_mapping.get('description', '') or ''),
        }
    if not profiles:
        raise ConfigError('At least one profile is required', key='profiles')
    return profiles


def normalize_contract_profiles(
    value: object, *, profiles: Mapping[str, Dict[str, object]]
) -> Tuple[str, ...]:
    """Normalize optional contract profile list."""
    if value is None:
        return ()
    profile_names = normalize_optional_name_list(value, key='contract_profiles')
    unknown = [name for name in profile_names if name not in profiles]
    if unknown:
        raise ConfigError(
            'contract_profiles references unknown profile',
            key='contract_profiles',
            unknown=','.join(sorted(set(unknown))),
        )
    return tuple(profile_names)
