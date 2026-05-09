"""Plan builders for MCP assembly profile materialization.

Responsibility: Resolve provider inheritance, component/export selection, and gate requirements.
Usage: Import from sibling assembly modules.
Boundary: Pure graph planning only; no filesystem or config loading.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Set
from typing import Tuple
from typing import cast

from di_effect_core.exceptions.configuration.config import ConfigError

# ============================================================================
# Public API
# ============================================================================


def resolve_profile_provider_selection(
    *,
    profiles: Mapping[str, Dict[str, object]],
    providers: Mapping[str, Mapping[str, Dict[str, object]]],
    capability_order: Tuple[str, ...],
) -> Dict[str, Dict[str, str]]:
    """Resolve concrete provider selection for every profile."""
    cache: Dict[str, Dict[str, str]] = {}
    visiting: Set[str] = set()

    def _resolve(profile_name: str) -> Dict[str, str]:
        """Handle the resolve helper logic."""
        if profile_name in cache:
            return dict(cache[profile_name])
        if profile_name in visiting:
            raise ConfigError(
                'Cycle detected in profile inheritance',
                key='profiles.extends',
                profile=profile_name,
            )
        visiting.add(profile_name)
        profile = profiles[profile_name]
        merged: Dict[str, str] = {}
        parent_name = profile.get('extends')
        if parent_name:
            parent = str(parent_name)
            if parent not in profiles:
                raise ConfigError(
                    'Profile extends unknown profile',
                    key='profiles.extends',
                    profile=profile_name,
                    extends=parent,
                )
            merged.update(_resolve(parent))
        profile_providers = cast(Mapping[str, str], profile['providers'])
        for capability_name, provider_name in profile_providers.items():
            if provider_name not in providers[capability_name]:
                raise ConfigError(
                    'Profile references unknown provider',
                    key='profiles.providers',
                    profile=profile_name,
                    capability=capability_name,
                    provider=provider_name,
                )
            merged[capability_name] = provider_name
        missing_capabilities = [
            capability_name for capability_name in capability_order if capability_name not in merged
        ]
        if missing_capabilities:
            raise ConfigError(
                'Profile does not select providers for all capabilities',
                key='profiles.providers',
                profile=profile_name,
                missing=','.join(missing_capabilities),
            )
        cache[profile_name] = dict(merged)
        visiting.remove(profile_name)
        return dict(merged)

    for profile_name in profiles:
        _resolve(profile_name)
    return cache


def build_profile_component_plan(  # noqa: C901
    *,
    profile_name: str,
    provider_selection: Mapping[str, str],
    capability_order: Tuple[str, ...],
    providers: Mapping[str, Mapping[str, Dict[str, object]]],
    components: Mapping[str, Dict[str, object]],
) -> Tuple[Tuple[str, ...], Tuple[str, ...], Tuple[Dict[str, object], ...], Tuple[str, ...]]:
    """Build ordered component/resource/export/env materialization for one profile."""
    candidate_components: List[str] = []
    ordered_required_env: List[str] = []
    seen_components: Set[str] = set()
    seen_env: Set[str] = set()
    export_candidates: Dict[str, List[Dict[str, object]]] = {}
    for capability_name in capability_order:
        provider_name = provider_selection[capability_name]
        provider = providers[capability_name][provider_name]
        provider_required_env = cast(Tuple[str, ...], provider['required_env'])
        _extend_unique_names(ordered_required_env, seen=seen_env, names=provider_required_env)
        provider_components = cast(Tuple[str, ...], provider['components'])
        for component_name in provider_components:
            if component_name in seen_components:
                continue
            seen_components.add(component_name)
            candidate_components.append(component_name)
            component = components[component_name]
            resource = cast(str, component['resource'])
            for export in cast(Tuple[Dict[str, object], ...], component['exports']):
                export_name = cast(str, export['export_name'])
                if export_name not in export_candidates:
                    export_candidates[export_name] = []
                export_candidates[export_name].append(
                    {
                        'id': cast(str, export['id']),
                        'component': component_name,
                        'resource': resource,
                        'source_server': cast(str, export['source_server']),
                        'export_name': export_name,
                        'replaces': cast(Tuple[str, ...], export['replaces']),
                    }
                )

    selected_export_ids: Dict[str, str] = {}
    for export_name, candidates in export_candidates.items():
        selected = _resolve_profile_export_candidate(
            profile_name=profile_name,
            export_name=export_name,
            candidates=candidates,
        )
        selected_export_ids[export_name] = cast(str, selected['id'])

    ordered_selected_exports: List[Dict[str, object]] = []
    seen_export_names: Set[str] = set()
    for component_name in candidate_components:
        component = components[component_name]
        resource = cast(str, component['resource'])
        for export in cast(Tuple[Dict[str, object], ...], component['exports']):
            export_name = cast(str, export['export_name'])
            if export_name in seen_export_names:
                continue
            if selected_export_ids.get(export_name) != cast(str, export['id']):
                continue
            ordered_selected_exports.append(
                {
                    'id': cast(str, export['id']),
                    'component': component_name,
                    'resource': resource,
                    'source_server': cast(str, export['source_server']),
                    'export_name': export_name,
                    'replaces': cast(Tuple[str, ...], export['replaces']),
                }
            )
            seen_export_names.add(export_name)

    ordered_components: List[str] = []
    ordered_resources: List[str] = []
    selected_components = {cast(str, export['component']) for export in ordered_selected_exports}
    for component_name in candidate_components:
        if component_name not in selected_components:
            continue
        ordered_components.append(component_name)
        component = components[component_name]
        ordered_resources.append(cast(str, component['resource']))
        component_required_env = cast(Tuple[str, ...], component['required_env'])
        _extend_unique_names(
            ordered_required_env,
            seen=seen_env,
            names=component_required_env,
        )
    return (
        tuple(ordered_components),
        tuple(ordered_resources),
        tuple(ordered_selected_exports),
        tuple(ordered_required_env),
    )


def build_profile_gate_required(
    *,
    profile_name: str,
    provider_selection: Mapping[str, str],
    capability_order: Tuple[str, ...],
    gate_stages: Tuple[str, ...],
    gate_stage_required: Mapping[str, Tuple[str, ...]],
    gate_provider_stage_required: Mapping[str, Mapping[str, Mapping[str, Tuple[str, ...]]]],
    gate_profile_stage_edits: Mapping[str, Mapping[str, Mapping[str, Tuple[str, ...]]]],
) -> Dict[str, Tuple[str, ...]]:
    """Resolve gate-required servers for one profile across all stages."""
    profile_stage_map: Dict[str, Tuple[str, ...]] = {}
    profile_stage_edits = gate_profile_stage_edits.get(profile_name, {})
    for stage_name in gate_stages:
        required: List[str] = list(gate_stage_required[stage_name])
        for capability_name in capability_order:
            provider_name = provider_selection[capability_name]
            provider_stage_map = gate_provider_stage_required.get(capability_name, {}).get(
                provider_name,
                {},
            )
            required.extend(list(provider_stage_map.get(stage_name, ())))
        required = dedupe(required)
        stage_edits = profile_stage_edits.get(stage_name, {})
        add_servers = list(stage_edits.get('add', ()))
        remove_servers = list(stage_edits.get('remove', ()))
        required = dedupe(required + add_servers)
        missing_remove = [server for server in remove_servers if server not in required]
        if missing_remove:
            raise ConfigError(
                'gate.profile remove target must exist before removal',
                key='gate.profile.remove',
                profile=profile_name,
                stage=stage_name,
                missing=','.join(sorted(set(missing_remove))),
            )
        required = [server for server in required if server not in set(remove_servers)]
        profile_stage_map[stage_name] = tuple(required)
    return profile_stage_map


def dedupe(names: Iterable[str]) -> List[str]:
    """Deduplicate non-empty names while preserving first-seen order."""
    deduped: List[str] = []
    seen: Set[str] = set()
    for raw_name in names:
        name = str(raw_name).strip().lower()
        if not name or name in seen:
            continue
        seen.add(name)
        deduped.append(name)
    return deduped


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_profile_export_candidate(
    *,
    profile_name: str,
    export_name: str,
    candidates: List[Dict[str, object]],
) -> Dict[str, object]:
    if len(candidates) == 1:
        return dict(candidates[0])
    candidates_by_id = {cast(str, candidate['id']): candidate for candidate in candidates}
    replaced_ids: Set[str] = set()
    for candidate in candidates:
        replaces = cast(Tuple[str, ...], candidate['replaces'])
        for replaced_id in replaces:
            if replaced_id in candidates_by_id:
                replaced_ids.add(replaced_id)
    winners = [
        dict(candidate)
        for candidate in candidates
        if cast(str, candidate['id']) not in replaced_ids
    ]
    if len(winners) == 1:
        return winners[0]
    candidate_ids = ','.join(sorted(candidates_by_id.keys()))
    if not winners:
        raise ConfigError(
            'Catalog export replacement cycle detected',
            key='components.exports.replaces',
            profile=profile_name,
            export_name=export_name,
            candidates=candidate_ids,
        )
    raise ConfigError(
        'Profile export conflict requires explicit catalog replacement',
        key='components.exports',
        profile=profile_name,
        export_name=export_name,
        candidates=candidate_ids,
    )


def _extend_unique_names(
    target: List[str],
    *,
    seen: Set[str],
    names: Iterable[str],
) -> None:
    for name in names:
        if name in seen:
            continue
        seen.add(name)
        target.append(name)
