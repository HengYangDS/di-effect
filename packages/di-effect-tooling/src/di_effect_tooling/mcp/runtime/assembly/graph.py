"""Immutable MCP assembly graph.

Responsibility: Hold normalized MCP assembly state and answer profile/gate queries.
Usage: Import `McpAssembly` from `di_effect_tooling.mcp.runtime.assembly`.
Boundary: In-memory assembly graph only; loading lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.mcp.runtime.assembly.constants import ASSEMBLY_SCHEMA_VERSION
from di_effect_tooling.mcp.runtime.assembly.constants import ASSEMBLY_TOP_LEVEL_KEYS
from di_effect_tooling.mcp.runtime.assembly.constants import REQUIRED_ASSEMBLY_TOP_LEVEL_KEYS
from di_effect_tooling.mcp.runtime.assembly.normalize.gate import normalize_gate
from di_effect_tooling.mcp.runtime.assembly.normalize.profiles.capabilities import (
    normalize_capabilities,
)
from di_effect_tooling.mcp.runtime.assembly.normalize.profiles.capabilities import (
    validate_capability_order,
)
from di_effect_tooling.mcp.runtime.assembly.normalize.profiles.profile_sets import (
    normalize_contract_profiles,
)
from di_effect_tooling.mcp.runtime.assembly.normalize.profiles.profile_sets import (
    normalize_profiles,
)
from di_effect_tooling.mcp.runtime.assembly.normalize.profiles.providers import normalize_providers
from di_effect_tooling.mcp.runtime.assembly.plans import build_profile_component_plan
from di_effect_tooling.mcp.runtime.assembly.plans import build_profile_gate_required
from di_effect_tooling.mcp.runtime.assembly.plans import dedupe
from di_effect_tooling.mcp.runtime.assembly.plans import resolve_profile_provider_selection
from di_effect_tooling.mcp.runtime.configuration.component_catalog.schema.normalization import (
    normalize_catalog_components,
)
from di_effect_tooling.mcp.runtime.configuration.schema.normalization import normalize_aliases
from di_effect_tooling.mcp.runtime.configuration.schema.normalization import normalize_name_list
from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_mapping_key
from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_non_empty_str
from di_effect_tooling.mcp.runtime.configuration.schema.validation import normalize_schema_version
from di_effect_tooling.mcp.runtime.configuration.schema.validation import validate_aliases
from di_effect_tooling.mcp.runtime.configuration.schema.validation import validate_mapping_keys

# ============================================================================
# Public API
# ============================================================================


class McpAssembly:
    """Immutable MCP profile assembly graph loaded from TOML config."""

    __slots__ = (
        '_profile_components',
        '_profile_exports',
        '_profile_gate_required',
        '_profile_provider_selection',
        '_profile_required_env',
        '_profile_resources',
        '_reverse_aliases',
        'aliases',
        'capabilities',
        'capability_order',
        'components',
        'contract_profiles',
        'default_profile',
        'gate_profile_stage_edits',
        'gate_provider_stage_required',
        'gate_stage_required',
        'gate_stages',
        'profiles',
        'providers',
        'schema_version',
    )

    def __init__(  # noqa: PLR0913
        self,
        *,
        schema_version: int,
        default_profile: str,
        capability_order: Tuple[str, ...],
        gate_stages: Tuple[str, ...],
        aliases: Dict[str, str],
        capabilities: Dict[str, Dict[str, object]],
        components: Dict[str, Dict[str, object]],
        providers: Dict[str, Dict[str, Dict[str, object]]],
        profiles: Dict[str, Dict[str, object]],
        gate_stage_required: Dict[str, Tuple[str, ...]],
        gate_provider_stage_required: Dict[str, Dict[str, Dict[str, Tuple[str, ...]]]],
        gate_profile_stage_edits: Dict[str, Dict[str, Dict[str, Tuple[str, ...]]]],
        profile_provider_selection: Dict[str, Dict[str, str]],
        profile_components: Dict[str, Tuple[str, ...]],
        profile_resources: Dict[str, Tuple[str, ...]],
        profile_exports: Dict[str, Tuple[Dict[str, object], ...]],
        profile_required_env: Dict[str, Tuple[str, ...]],
        profile_gate_required: Dict[str, Dict[str, Tuple[str, ...]]],
        contract_profiles: Tuple[str, ...],
    ) -> None:
        """Initialize the assembly with normalized validated structures."""
        self.schema_version = schema_version
        self.default_profile = default_profile
        self.capability_order = capability_order
        self.gate_stages = gate_stages
        self.aliases = aliases
        self.capabilities = capabilities
        self.components = components
        self.providers = providers
        self.profiles = profiles
        self.gate_stage_required = gate_stage_required
        self.gate_provider_stage_required = gate_provider_stage_required
        self.gate_profile_stage_edits = gate_profile_stage_edits
        self._profile_provider_selection = profile_provider_selection
        self._profile_components = profile_components
        self._profile_resources = profile_resources
        self._profile_exports = profile_exports
        self._profile_required_env = profile_required_env
        self._profile_gate_required = profile_gate_required
        self.contract_profiles = contract_profiles

        reverse: Dict[str, List[str]] = {}
        for alias_name, canonical_name in aliases.items():
            reverse.setdefault(canonical_name, []).append(alias_name)
        self._reverse_aliases = {key: tuple(sorted(values)) for key, values in reverse.items()}

    @classmethod
    def from_mapping(cls, mapping: Mapping[str, object]) -> 'McpAssembly':
        """Build assembly from a strict mapping payload."""
        validate_mapping_keys(
            mapping,
            ASSEMBLY_TOP_LEVEL_KEYS,
            context='MCP assembly config',
            required_keys=REQUIRED_ASSEMBLY_TOP_LEVEL_KEYS,
        )
        schema_version = normalize_schema_version(
            require_mapping_key(mapping, 'schema_version', context='MCP assembly config'),
            supported=(ASSEMBLY_SCHEMA_VERSION,),
            context='MCP assembly',
            actual_field='received',
        )
        default_profile = require_non_empty_str(
            require_mapping_key(mapping, 'default_profile', context='MCP assembly config'),
            key='default_profile',
        )
        capability_order = normalize_name_list(
            require_mapping_key(mapping, 'capability_order', context='MCP assembly config'),
            key='capability_order',
        )
        gate_stages = normalize_name_list(
            require_mapping_key(mapping, 'gate_stages', context='MCP assembly config'),
            key='gate_stages',
        )
        aliases = normalize_aliases(
            require_mapping_key(mapping, 'aliases', context='MCP assembly config')
        )
        capabilities = normalize_capabilities(
            require_mapping_key(mapping, 'capabilities', context='MCP assembly config')
        )
        components = normalize_catalog_components(
            require_mapping_key(mapping, 'components', context='MCP assembly config')
        )
        providers = normalize_providers(
            require_mapping_key(mapping, 'providers', context='MCP assembly config'),
            capabilities=capabilities,
            components=components,
        )
        profiles = normalize_profiles(
            require_mapping_key(mapping, 'profiles', context='MCP assembly config'),
            capabilities=capabilities,
            providers=providers,
        )
        if default_profile not in profiles:
            raise ConfigError(
                'default_profile must reference a canonical profile key',
                key='default_profile',
            )
        validate_capability_order(capability_order, capabilities)
        validate_aliases(
            aliases,
            profiles,
            conflict_message='Alias name conflicts with canonical profile name',
            missing_message='Alias must point to canonical profile',
        )
        (
            gate_stage_required,
            gate_provider_stage_required,
            gate_profile_stage_edits,
        ) = normalize_gate(
            require_mapping_key(mapping, 'gate', context='MCP assembly config'),
            gate_stages=gate_stages,
            capabilities=capabilities,
            providers=providers,
            profiles=profiles,
        )
        profile_provider_selection = resolve_profile_provider_selection(
            profiles=profiles,
            providers=providers,
            capability_order=capability_order,
        )
        profile_components: Dict[str, Tuple[str, ...]] = {}
        profile_resources: Dict[str, Tuple[str, ...]] = {}
        profile_exports: Dict[str, Tuple[Dict[str, object], ...]] = {}
        profile_required_env: Dict[str, Tuple[str, ...]] = {}
        profile_gate_required: Dict[str, Dict[str, Tuple[str, ...]]] = {}
        for profile_name in profiles:
            provider_selection = profile_provider_selection[profile_name]
            components_for_profile, resources, exports, required_env = build_profile_component_plan(
                profile_name=profile_name,
                provider_selection=provider_selection,
                capability_order=capability_order,
                providers=providers,
                components=components,
            )
            profile_components[profile_name] = components_for_profile
            profile_resources[profile_name] = resources
            profile_exports[profile_name] = exports
            profile_required_env[profile_name] = required_env
            profile_gate_required[profile_name] = build_profile_gate_required(
                profile_name=profile_name,
                provider_selection=provider_selection,
                capability_order=capability_order,
                gate_stages=gate_stages,
                gate_stage_required=gate_stage_required,
                gate_provider_stage_required=gate_provider_stage_required,
                gate_profile_stage_edits=gate_profile_stage_edits,
            )

        contract_profiles = normalize_contract_profiles(
            mapping.get('contract_profiles'),
            profiles=profiles,
        )
        if not contract_profiles:
            contract_profiles = tuple(sorted(profiles.keys()))

        return cls(
            schema_version=schema_version,
            default_profile=default_profile,
            capability_order=capability_order,
            gate_stages=gate_stages,
            aliases=aliases,
            capabilities=capabilities,
            components=components,
            providers=providers,
            profiles=profiles,
            gate_stage_required=gate_stage_required,
            gate_provider_stage_required=gate_provider_stage_required,
            gate_profile_stage_edits=gate_profile_stage_edits,
            profile_provider_selection=profile_provider_selection,
            profile_components=profile_components,
            profile_resources=profile_resources,
            profile_exports=profile_exports,
            profile_required_env=profile_required_env,
            profile_gate_required=profile_gate_required,
            contract_profiles=contract_profiles,
        )

    def normalize_profile(self, profile: Optional[str]) -> str:
        """Normalize profile string with fallback to assembly default."""
        return (profile or self.default_profile).strip().lower()

    def canonical_profile(self, profile: Optional[str]) -> str:
        """Resolve profile aliases and validate existence."""
        normalized = self.normalize_profile(profile)
        canonical = self.aliases.get(normalized, normalized)
        if canonical not in self.profiles:
            allowed = ', '.join(self.available_profiles())
            raise ConfigError(
                'Unknown MCP profile',
                key='profile',
                profile=normalized,
                allowed=allowed,
            )
        return canonical

    def is_default_profile(self, profile: Optional[str]) -> bool:
        """Return whether profile resolves to the default canonical profile."""
        return self.canonical_profile(profile) == self.default_profile

    def available_profiles(self) -> Tuple[str, ...]:
        """Return profile names accepted by the CLI."""
        canonical = tuple(self.profiles.keys())
        aliases = tuple(sorted(self.aliases.keys()))
        return canonical + aliases

    def profile_provider_selection(self, profile: Optional[str]) -> Dict[str, str]:
        """Return resolved provider selection by capability for a profile."""
        canonical = self.canonical_profile(profile)
        return dict(self._profile_provider_selection[canonical])

    def profile_components(self, profile: Optional[str]) -> Tuple[str, ...]:
        """Return ordered component ids selected for a profile."""
        canonical = self.canonical_profile(profile)
        return self._profile_components[canonical]

    def profile_resources(self, profile: Optional[str]) -> Tuple[str, ...]:
        """Return ordered component resources for profile overlay assembly."""
        canonical = self.canonical_profile(profile)
        return self._profile_resources[canonical]

    def profile_exports(self, profile: Optional[str]) -> Tuple[Dict[str, object], ...]:
        """Return the resolved explicit export plan for a profile."""
        canonical = self.canonical_profile(profile)
        exports = self._profile_exports[canonical]
        return tuple(dict(item) for item in exports)

    def profile_required_env(self, profile: Optional[str]) -> Tuple[str, ...]:
        """Return required environment variable names for a profile."""
        canonical = self.canonical_profile(profile)
        return self._profile_required_env[canonical]

    def resolve_gate_required_servers(
        self,
        profile: Optional[str],
        stage: str,
        *,
        extra_required: Optional[Iterable[str]] = None,
    ) -> Tuple[str, ...]:
        """Resolve required server names for profile+stage."""
        canonical = self.canonical_profile(profile)
        stage_name = (stage or '').strip().lower()
        if stage_name not in self.gate_stages:
            allowed = ', '.join(self.gate_stages)
            raise ConfigError(
                'Unknown MCP gate stage',
                key='stage',
                stage=stage_name,
                allowed=allowed,
            )
        required = list(self._profile_gate_required[canonical][stage_name])
        if extra_required:
            required.extend([item for item in extra_required if item.strip()])
        return tuple(dedupe(required))

    def explain_profile(self, profile: Optional[str]) -> Dict[str, object]:
        """Build a structured explanation payload for one profile."""
        canonical = self.canonical_profile(profile)
        inheritance_chain = self._profile_inheritance_chain(canonical)
        providers = self.profile_provider_selection(canonical)
        component_names = self.profile_components(canonical)
        selected_exports = self.profile_exports(canonical)
        provider_trace = {
            capability_name: {
                'provider': provider_name,
                'selected_in_profile': self._provider_source_profile(
                    canonical,
                    capability_name,
                ),
            }
            for capability_name, provider_name in providers.items()
        }
        selected_exports_by_component: Dict[str, List[Dict[str, object]]] = {}
        for export in selected_exports:
            component = cast(str, export['component'])
            selected_exports_by_component.setdefault(component, []).append(
                {
                    'id': cast(str, export['id']),
                    'source_server': cast(str, export['source_server']),
                    'export_name': cast(str, export['export_name']),
                    'replaces': list(cast(Tuple[str, ...], export['replaces'])),
                }
            )
        components = []
        for component_name in component_names:
            component_entry = self.components[component_name]
            components.append(
                {
                    'name': component_name,
                    'resource': cast(str, component_entry['resource']),
                    'servers': list(cast(Tuple[str, ...], component_entry['servers'])),
                    'overrides': list(cast(Tuple[str, ...], component_entry['overrides'])),
                    'exports': [
                        {
                            'id': cast(str, export['id']),
                            'source_server': cast(str, export['source_server']),
                            'export_name': cast(str, export['export_name']),
                            'replaces': list(cast(Tuple[str, ...], export['replaces'])),
                        }
                        for export in cast(
                            Tuple[Dict[str, object], ...],
                            component_entry['exports'],
                        )
                    ],
                    'selected_exports': selected_exports_by_component.get(component_name, []),
                    'required_env': list(cast(Tuple[str, ...], component_entry['required_env'])),
                    'description': cast(str, component_entry['description']),
                }
            )
        gate_trace = {}
        profile_stage_edits = self.gate_profile_stage_edits.get(canonical, {})
        for stage_name in self.gate_stages:
            provider_stage_required = []
            for capability_name in self.capability_order:
                provider_name = providers[capability_name]
                required = list(
                    self.gate_provider_stage_required.get(capability_name, {})
                    .get(provider_name, {})
                    .get(stage_name, ())
                )
                provider_stage_required.append(
                    {
                        'capability': capability_name,
                        'provider': provider_name,
                        'required': required,
                    }
                )
            stage_edits = profile_stage_edits.get(stage_name, {})
            gate_trace[stage_name] = {
                'base_required': list(self.gate_stage_required[stage_name]),
                'provider_required': provider_stage_required,
                'profile_edits': {
                    'add': list(stage_edits.get('add', ())),
                    'remove': list(stage_edits.get('remove', ())),
                },
                'resolved_required': list(self._profile_gate_required[canonical][stage_name]),
            }
        gate_required = {
            stage_name: list(self._profile_gate_required[canonical][stage_name])
            for stage_name in self.gate_stages
        }
        return {
            'schema_version': self.schema_version,
            'input_profile': self.normalize_profile(profile),
            'canonical_profile': canonical,
            'aliases': list(self._reverse_aliases.get(canonical, ())),
            'default_profile': self.default_profile,
            'description': self.profiles[canonical]['description'],
            'inheritance_chain': inheritance_chain,
            'provider_selection': providers,
            'provider_selection_trace': provider_trace,
            'components': components,
            'resolved_exports': list(selected_exports),
            'required_env': list(self.profile_required_env(canonical)),
            'gate_required_by_stage': gate_required,
            'gate_trace_by_stage': gate_trace,
            'available_profiles': list(self.available_profiles()),
        }

    def _profile_inheritance_chain(self, profile: str) -> List[str]:
        """Return profile inheritance chain from root to concrete profile."""
        chain: List[str] = []
        current = profile
        while True:
            chain.append(current)
            parent = self.profiles[current].get('extends')
            if not parent:
                break
            current = str(parent)
        chain.reverse()
        return chain

    def _provider_source_profile(self, profile: str, capability: str) -> str:
        """Return profile name where a capability/provider was explicitly selected."""
        current = profile
        while True:
            providers_raw = self.profiles[current].get('providers', {})
            providers = providers_raw if isinstance(providers_raw, dict) else {}
            if capability in providers:
                return current
            parent = self.profiles[current].get('extends')
            if not parent:
                break
            current = str(parent)
        return profile
