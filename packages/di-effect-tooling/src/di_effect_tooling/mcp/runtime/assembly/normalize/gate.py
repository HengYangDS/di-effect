"""Gate normalization helpers for MCP assembly config.

Responsibility: Normalize base, provider, and profile gate requirements for assembly config.
Usage: Import from the assembly model when building canonical gate structures.
Boundary: Pure config normalization only; no filesystem loading.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.mcp.runtime.assembly.constants import ASSEMBLY_GATE_KEYS
from di_effect_tooling.mcp.runtime.assembly.constants import ASSEMBLY_GATE_STAGE_EDIT_KEYS
from di_effect_tooling.mcp.runtime.configuration.schema.normalization import normalize_name_list
from di_effect_tooling.mcp.runtime.configuration.schema.normalization import (
    normalize_optional_name_list,
)
from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_mapping
from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_mapping_key
from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_non_empty_str

# ============================================================================
# Public API
# ============================================================================


def normalize_gate(
    value: object,
    *,
    gate_stages: Tuple[str, ...],
    capabilities: Mapping[str, Dict[str, object]],
    providers: Mapping[str, Mapping[str, Dict[str, object]]],
    profiles: Mapping[str, Dict[str, object]],
) -> Tuple[
    Dict[str, Tuple[str, ...]],
    Dict[str, Dict[str, Dict[str, Tuple[str, ...]]]],
    Dict[str, Dict[str, Dict[str, Tuple[str, ...]]]],
]:
    """Normalize gate requirements and profile-stage edits."""
    payload = require_mapping(value, key='gate')
    for key in payload:
        if key not in ASSEMBLY_GATE_KEYS:
            raise ConfigError('Unknown gate key', key=key)

    gate_stage_required = _normalize_gate_stage_required(
        require_mapping_key(payload, 'base', context='MCP assembly config'),
        gate_stages=gate_stages,
    )
    gate_provider_stage_required = _normalize_gate_provider_required(
        payload.get('provider'),
        gate_stages=gate_stages,
        capabilities=capabilities,
        providers=providers,
    )
    gate_profile_stage_edits = _normalize_gate_profile_edits(
        payload.get('profile'),
        gate_stages=gate_stages,
        profiles=profiles,
    )
    return (
        gate_stage_required,
        gate_provider_stage_required,
        gate_profile_stage_edits,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_gate_stage_name(
    raw_stage: object,
    *,
    key: str,
    gate_stages: Tuple[str, ...],
    error_message: str,
    capability: Optional[str] = None,
    provider: Optional[str] = None,
    profile: Optional[str] = None,
) -> str:
    stage = require_non_empty_str(raw_stage, key=key).lower()
    if stage not in gate_stages:
        if capability is not None and provider is not None:
            raise ConfigError(
                error_message,
                key=key,
                capability=capability,
                provider=provider,
                stage=stage,
            )
        if profile is not None:
            raise ConfigError(
                error_message,
                key=key,
                profile=profile,
                stage=stage,
            )
        raise ConfigError(error_message, key=key, stage=stage)
    return stage


def _normalize_gate_stage_required(
    value: object,
    *,
    gate_stages: Tuple[str, ...],
) -> Dict[str, Tuple[str, ...]]:
    payload = require_mapping(value, key='gate.base')
    required: Dict[str, Tuple[str, ...]] = {}
    for stage_name, raw_required in payload.items():
        stage = _normalize_gate_stage_name(
            stage_name,
            key='gate.base',
            gate_stages=gate_stages,
            error_message='Unknown gate stage in gate.base',
        )
        required[stage] = normalize_name_list(raw_required, key='gate.base')
    missing_stages = sorted(set(gate_stages).difference(required.keys()))
    if missing_stages:
        raise ConfigError(
            'gate.base must define all gate stages',
            key='gate.base',
            missing=','.join(missing_stages),
        )
    return required


def _normalize_gate_provider_required(
    value: object,
    *,
    gate_stages: Tuple[str, ...],
    capabilities: Mapping[str, Dict[str, object]],
    providers: Mapping[str, Mapping[str, Dict[str, object]]],
) -> Dict[str, Dict[str, Dict[str, Tuple[str, ...]]]]:
    if value is None:
        return {}
    payload = require_mapping(value, key='gate.provider')
    normalized: Dict[str, Dict[str, Dict[str, Tuple[str, ...]]]] = {}
    for capability_name, raw_provider_group in payload.items():
        capability = require_non_empty_str(capability_name, key='gate.provider').lower()
        if capability not in capabilities:
            raise ConfigError(
                'gate.provider references unknown capability',
                key='gate.provider',
                capability=capability,
            )
        group_payload = require_mapping(raw_provider_group, key='gate.provider')
        normalized_group: Dict[str, Dict[str, Tuple[str, ...]]] = {}
        for provider_name, raw_stage_map in group_payload.items():
            provider = require_non_empty_str(provider_name, key='gate.provider').lower()
            if provider not in providers[capability]:
                raise ConfigError(
                    'gate.provider references unknown provider',
                    key='gate.provider',
                    capability=capability,
                    provider=provider,
                )
            stage_payload = require_mapping(raw_stage_map, key='gate.provider')
            stage_map: Dict[str, Tuple[str, ...]] = {}
            for stage_name, raw_required in stage_payload.items():
                stage = _normalize_gate_stage_name(
                    stage_name,
                    key='gate.provider',
                    gate_stages=gate_stages,
                    error_message='gate.provider references unknown stage',
                    capability=capability,
                    provider=provider,
                )
                stage_map[stage] = normalize_name_list(raw_required, key='gate.provider')
            normalized_group[provider] = stage_map
        normalized[capability] = normalized_group
    return normalized


def _normalize_gate_profile_edits(
    value: object,
    *,
    gate_stages: Tuple[str, ...],
    profiles: Mapping[str, Dict[str, object]],
) -> Dict[str, Dict[str, Dict[str, Tuple[str, ...]]]]:
    if value is None:
        return {}
    payload = require_mapping(value, key='gate.profile')
    normalized: Dict[str, Dict[str, Dict[str, Tuple[str, ...]]]] = {}
    for profile_name, raw_stage_group in payload.items():
        profile = require_non_empty_str(profile_name, key='gate.profile').lower()
        if profile not in profiles:
            raise ConfigError(
                'gate.profile references unknown profile',
                key='gate.profile',
                profile=profile,
            )
        stage_group = require_mapping(raw_stage_group, key='gate.profile')
        normalized_stages: Dict[str, Dict[str, Tuple[str, ...]]] = {}
        for stage_name, raw_stage_edit in stage_group.items():
            stage = _normalize_gate_stage_name(
                stage_name,
                key='gate.profile',
                gate_stages=gate_stages,
                error_message='gate.profile references unknown stage',
                profile=profile,
            )
            stage_edit = require_mapping(raw_stage_edit, key='gate.profile')
            for key in stage_edit:
                if key not in ASSEMBLY_GATE_STAGE_EDIT_KEYS:
                    raise ConfigError(
                        'Unknown gate.profile stage edit key',
                        key=key,
                        profile=profile,
                        stage=stage,
                    )
            add = normalize_optional_name_list(stage_edit.get('add'), key='gate.profile.add')
            remove = normalize_optional_name_list(
                stage_edit.get('remove'),
                key='gate.profile.remove',
            )
            overlap = sorted(set(add).intersection(remove))
            if overlap:
                raise ConfigError(
                    'gate.profile add/remove cannot overlap',
                    key='gate.profile',
                    profile=profile,
                    stage=stage,
                    overlap=','.join(overlap),
                )
            normalized_stages[stage] = {
                'add': tuple(server.lower() for server in add),
                'remove': tuple(server.lower() for server in remove),
            }
        normalized[profile] = normalized_stages
    return normalized
