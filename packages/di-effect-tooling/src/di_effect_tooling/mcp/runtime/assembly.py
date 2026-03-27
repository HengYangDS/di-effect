"""MCP profile assembly config helpers.

Responsibility: Load and validate MCP profile assembly config with the tracked MCP component catalog.
Usage: Call ``load_mcp_assembly`` to resolve profile/component/gate assembly SSOT.
Boundary: Config parsing and validation only; no template rendering.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Set
from typing import Tuple
from typing import Union
from typing import cast

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.config.files import load_config_mapping
from di_effect_tooling.config.files import resolve_config_path
from di_effect_tooling.mcp.runtime.catalog import McpCatalog
from di_effect_tooling.mcp.runtime.catalog import load_catalog_mapping
from di_effect_tooling.mcp.runtime.catalog import normalize_catalog_components
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ASSEMBLY_SCHEMA_VERSION',
    'DEFAULT_ASSEMBLY_CONFIG_ENV',
    'DEFAULT_ASSEMBLY_CONFIG_REL',
    'McpAssembly',
    'load_assembly_mapping',
    'load_mcp_assembly',
    'resolve_assembly_config_path',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_ASSEMBLY_CONFIG_ENV = 'DI_EFFECT_MCP_ASSEMBLY_CONFIG'
DEFAULT_ASSEMBLY_CONFIG_REL = Path('.config') / 'tooling' / 'mcp' / 'assembly.toml'
ASSEMBLY_SCHEMA_VERSION = 1

_CARDINALITY_ONE = 'one'
_CARDINALITY_OPTIONAL = 'optional'
_CARDINALITIES = (_CARDINALITY_ONE, _CARDINALITY_OPTIONAL)
_TOP_LEVEL_KEYS = (
    'aliases',
    'capabilities',
    'capability_order',
    'components',
    'contract_profiles',
    'default_profile',
    'gate',
    'gate_stages',
    'profiles',
    'providers',
    'schema_version',
)
_PROVIDER_KEYS = (
    'components',
    'description',
    'required_env',
)
_PROFILE_KEYS = (
    'description',
    'extends',
    'providers',
)
_GATE_KEYS = (
    'base',
    'profile',
    'provider',
)
_GATE_STAGE_EDIT_KEYS = (
    'add',
    'remove',
)

# ============================================================================
# Public API
# ============================================================================


class McpAssembly(object):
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
        """Initialize the assembly with normalized validated structures.

        Args:
            schema_version (int): Input schema version.
            default_profile (str): Input default profile.
            capability_order (Tuple[str, ...]): Input capability order.
            gate_stages (Tuple[str, ...]): Input gate stages.
            aliases (Dict[str, str]): Input aliases.
            capabilities (Dict[str, Dict[str, object]]): Input capabilities.
            components (Dict[str, Dict[str, object]]): Input components.
            providers (Dict[str, Dict[str, Dict[str, object]]]): Input providers.
            profiles (Dict[str, Dict[str, object]]): Input profiles.
            gate_stage_required (Dict[str, Tuple[str, ...]]): Input gate stage required.
            gate_provider_stage_required (Dict[str, Dict[str, Dict[str, Tuple[str, ...]]]]): Input gate provider stage required.
            gate_profile_stage_edits (Dict[str, Dict[str, Dict[str, Tuple[str, ...]]]]): Input gate profile stage edits.
            profile_provider_selection (Dict[str, Dict[str, str]]): Input profile provider selection.
            profile_components (Dict[str, Tuple[str, ...]]): Input profile components.
            profile_resources (Dict[str, Tuple[str, ...]]): Input profile resources.
            profile_exports (Dict[str, Tuple[Dict[str, object], ...]]): Input profile exports.
            profile_required_env (Dict[str, Tuple[str, ...]]): Input profile required env.
            profile_gate_required (Dict[str, Dict[str, Tuple[str, ...]]]): Input profile gate required.
            contract_profiles (Tuple[str, ...]): Input contract profiles.
        """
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
            if canonical_name not in reverse:
                reverse[canonical_name] = []
            reverse[canonical_name].append(alias_name)
        self._reverse_aliases = {key: tuple(sorted(values)) for key, values in reverse.items()}

    @classmethod
    def from_mapping(cls, mapping: Mapping[str, object]) -> 'McpAssembly':
        """Build assembly from a strict mapping payload.

        Args:
            mapping (Mapping[str, object]): Input mapping.

        Returns:
            McpAssembly: Computed result.

        Raises:
            ConfigError: Raised when the operation fails.
        """
        _validate_top_level_keys(mapping)
        schema_version = _normalize_schema_version(_require_mapping_key(mapping, 'schema_version'))

        default_profile = _require_non_empty_str(
            _require_mapping_key(mapping, 'default_profile'),
            key='default_profile',
        )
        capability_order = _normalize_name_list(
            _require_mapping_key(mapping, 'capability_order'),
            key='capability_order',
        )
        gate_stages = _normalize_name_list(
            _require_mapping_key(mapping, 'gate_stages'),
            key='gate_stages',
        )
        aliases = _normalize_aliases(_require_mapping_key(mapping, 'aliases'))
        capabilities = _normalize_capabilities(_require_mapping_key(mapping, 'capabilities'))
        components = _normalize_components(_require_mapping_key(mapping, 'components'))
        providers = _normalize_providers(
            _require_mapping_key(mapping, 'providers'),
            capabilities=capabilities,
            components=components,
        )
        profiles = _normalize_profiles(
            _require_mapping_key(mapping, 'profiles'),
            capabilities=capabilities,
            providers=providers,
        )
        if default_profile not in profiles:
            raise ConfigError(
                'default_profile must reference a canonical profile key',
                key='default_profile',
            )
        _validate_capability_order(capability_order, capabilities)
        _validate_aliases(aliases, profiles)

        (
            gate_stage_required,
            gate_provider_stage_required,
            gate_profile_stage_edits,
        ) = _normalize_gate(
            _require_mapping_key(mapping, 'gate'),
            gate_stages=gate_stages,
            capabilities=capabilities,
            providers=providers,
            profiles=profiles,
        )

        profile_provider_selection = _resolve_profile_provider_selection(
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
            components_for_profile, resources, exports, required_env = (
                _build_profile_component_plan(
                    profile_name=profile_name,
                    provider_selection=provider_selection,
                    capability_order=capability_order,
                    providers=providers,
                    components=components,
                )
            )
            profile_components[profile_name] = components_for_profile
            profile_resources[profile_name] = resources
            profile_exports[profile_name] = exports
            profile_required_env[profile_name] = required_env
            profile_gate_required[profile_name] = _build_profile_gate_required(
                profile_name=profile_name,
                provider_selection=provider_selection,
                capability_order=capability_order,
                gate_stages=gate_stages,
                gate_stage_required=gate_stage_required,
                gate_provider_stage_required=gate_provider_stage_required,
                gate_profile_stage_edits=gate_profile_stage_edits,
            )

        contract_profiles = _normalize_contract_profiles(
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
        """Normalize profile string with fallback to assembly default.

        Args:
            profile (Optional[str]): Input profile.

        Returns:
            str: Computed result.
        """
        return (profile or self.default_profile).strip().lower()

    def canonical_profile(self, profile: Optional[str]) -> str:
        """Resolve profile aliases and validate existence.

        Args:
            profile (Optional[str]): Input profile.

        Returns:
            str: Computed result.

        Raises:
            ConfigError: Raised when the operation fails.
        """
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
        """Return whether profile resolves to the default canonical profile.

        Args:
            profile (Optional[str]): Input profile.

        Returns:
            bool: Computed result.
        """
        canonical = self.canonical_profile(profile)
        return canonical == self.default_profile

    def available_profiles(self) -> Tuple[str, ...]:
        """Return profile names accepted by the CLI (canonical + aliases).

        Returns:
            Tuple[str, ...]: Computed result.
        """
        canonical = tuple(self.profiles.keys())
        aliases = tuple(sorted(self.aliases.keys()))
        return canonical + aliases

    def profile_provider_selection(self, profile: Optional[str]) -> Dict[str, str]:
        """Return resolved provider selection by capability for a profile.

        Args:
            profile (Optional[str]): Input profile.

        Returns:
            Dict[str, str]: Computed result.
        """
        canonical = self.canonical_profile(profile)
        return dict(self._profile_provider_selection[canonical])

    def profile_components(self, profile: Optional[str]) -> Tuple[str, ...]:
        """Return ordered component ids selected for a profile.

        Args:
            profile (Optional[str]): Input profile.

        Returns:
            Tuple[str, ...]: Computed result.
        """
        canonical = self.canonical_profile(profile)
        return self._profile_components[canonical]

    def profile_resources(self, profile: Optional[str]) -> Tuple[str, ...]:
        """Return ordered component resources for profile overlay assembly.

        Args:
            profile (Optional[str]): Input profile.

        Returns:
            Tuple[str, ...]: Computed result.
        """
        canonical = self.canonical_profile(profile)
        return self._profile_resources[canonical]

    def profile_exports(self, profile: Optional[str]) -> Tuple[Dict[str, object], ...]:
        """Return the resolved explicit export plan for a profile.

        Args:
            profile (Optional[str]): Input profile.

        Returns:
            Tuple[Dict[str, object], ...]: Computed result.
        """
        canonical = self.canonical_profile(profile)
        exports = self._profile_exports[canonical]
        return tuple(dict(item) for item in exports)

    def profile_required_env(self, profile: Optional[str]) -> Tuple[str, ...]:
        """Return required environment variable names for a profile.

        Args:
            profile (Optional[str]): Input profile.

        Returns:
            Tuple[str, ...]: Computed result.
        """
        canonical = self.canonical_profile(profile)
        return self._profile_required_env[canonical]

    def resolve_gate_required_servers(
        self,
        profile: Optional[str],
        stage: str,
        *,
        extra_required: Optional[Iterable[str]] = None,
    ) -> Tuple[str, ...]:
        """Resolve required server names for profile+stage.

        Args:
            profile (Optional[str]): Profile name or alias.
            stage (str): Gate stage name.
            extra_required (Optional[Iterable[str]]): Extra server names.

        Returns:
            Tuple[str, ...]: Ordered deduped required server list.

        Raises:
            ConfigError: If profile or stage is unknown.
        """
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
        return tuple(_dedupe(required))

    def explain_profile(self, profile: Optional[str]) -> Dict[str, object]:
        """Build a structured explanation payload for one profile.

        Args:
            profile (Optional[str]): Input profile.

        Returns:
            Dict[str, object]: Computed result.
        """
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
            if component not in selected_exports_by_component:
                selected_exports_by_component[component] = []
            selected_exports_by_component[component].append(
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
        """Return profile inheritance chain from root to concrete profile.

        Args:
            profile (str): Input profile.

        Returns:
            List[str]: Computed result.
        """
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
        """Return profile name where a capability/provider was explicitly selected.

        Args:
            profile (str): Input profile.
            capability (str): Input capability.

        Returns:
            str: Computed result.
        """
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


def resolve_assembly_config_path(
    path: Optional[Union[str, Path]] = None,
    *,
    root: Optional[Path] = None,
    env_key: str = DEFAULT_ASSEMBLY_CONFIG_ENV,
    default_rel: Path = DEFAULT_ASSEMBLY_CONFIG_REL,
) -> Path:
    """Resolve MCP assembly config path.

    Args:
        path (Optional[Union[str, Path]]): Filesystem path.
        root (Optional[Path]): Input root.
        env_key (str): Input env key.
        default_rel (Path): Input default rel.

    Returns:
        Path: Computed result.

    Raises:
        ConfigError: Raised when the operation fails.
    """
    if path is not None:
        return resolve_config_path(path, base=root)
    env_raw = os.environ.get(env_key)
    if env_raw is not None:
        value = env_raw.strip()
        if not value:
            raise ConfigError('Empty MCP assembly config path override', key=env_key)
        return Path(value).expanduser().resolve()
    base = root or repo_root()
    candidate = (base / default_rel).resolve()
    if not candidate.exists():
        raise ConfigError(
            'Missing MCP assembly config',
            path=str(candidate),
        )
    return candidate


def load_assembly_mapping(
    path: Optional[Union[str, Path]] = None,
    *,
    root: Optional[Path] = None,
) -> Dict[str, object]:
    """Load MCP assembly mapping and inject tracked catalog components.

    Args:
        path (Optional[Union[str, Path]]): Filesystem path.
        root (Optional[Path]): Input root.

    Returns:
        Dict[str, object]: Computed result.

    Raises:
        ConfigError: Raised when the operation fails.
    """
    config_path = resolve_assembly_config_path(path, root=root)
    mapping = load_config_mapping(config_path, section=None, base=root)
    if 'components' in mapping:
        raise ConfigError(
            'MCP assembly config must not define inline components; use catalog.toml',
            key='components',
        )
    catalog_mapping = load_catalog_mapping(root=root)
    McpCatalog.from_mapping(catalog_mapping)
    merged = dict(mapping)
    merged['components'] = dict(cast(Mapping[str, object], catalog_mapping['components']))
    return merged


def load_mcp_assembly(
    path: Optional[Union[str, Path]] = None,
    *,
    root: Optional[Path] = None,
) -> McpAssembly:
    """Load and validate MCP assembly configuration.

    Args:
        path (Optional[Union[str, Path]]): Filesystem path.
        root (Optional[Path]): Input root.

    Returns:
        McpAssembly: Computed result.
    """
    mapping = load_assembly_mapping(path, root=root)
    return McpAssembly.from_mapping(mapping)


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_top_level_keys(mapping: Mapping[str, object]) -> None:
    for key in mapping:
        if key not in _TOP_LEVEL_KEYS:
            raise ConfigError('Unknown MCP assembly config key', key=key)
    required_keys = (
        'aliases',
        'capabilities',
        'capability_order',
        'components',
        'default_profile',
        'gate',
        'gate_stages',
        'profiles',
        'providers',
        'schema_version',
    )
    for key in required_keys:
        if key not in mapping:
            raise ConfigError('Missing MCP assembly config key', key=key)


def _require_mapping_key(mapping: Mapping[str, object], key: str) -> object:
    if key not in mapping:
        raise ConfigError('Missing MCP assembly config key', key=key)
    return mapping[key]


def _require_mapping(value: object, *, key: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise ConfigError('Expected mapping', key=key)
    return cast(Mapping[str, object], value)


def _require_non_empty_str(value: object, *, key: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError('Expected non-empty string', key=key)
    return value.strip()


def _normalize_schema_version(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError('schema_version must be an integer', key='schema_version')
    if value != ASSEMBLY_SCHEMA_VERSION:
        raise ConfigError(
            'Unsupported MCP assembly schema_version',
            key='schema_version',
            expected=str(ASSEMBLY_SCHEMA_VERSION),
            received=str(value),
        )
    return value


def _normalize_name_list(value: object, *, key: str) -> Tuple[str, ...]:
    if not isinstance(value, list):
        raise ConfigError('Expected list of strings', key=key)
    names: List[str] = []
    seen: Set[str] = set()
    for raw_name in value:
        name = _require_non_empty_str(raw_name, key=key).lower()
        if name in seen:
            raise ConfigError('Duplicate name in list', key=key, value=name)
        seen.add(name)
        names.append(name)
    if not names:
        raise ConfigError('List must not be empty', key=key)
    return tuple(names)


def _normalize_optional_name_list(value: object, *, key: str) -> Tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list):
        raise ConfigError('Expected list of strings', key=key)
    names: List[str] = []
    seen: Set[str] = set()
    for raw_name in value:
        name = _require_non_empty_str(raw_name, key=key)
        if name in seen:
            raise ConfigError('Duplicate name in list', key=key, value=name)
        seen.add(name)
        names.append(name)
    return tuple(names)


def _normalize_aliases(value: object) -> Dict[str, str]:
    payload = _require_mapping(value, key='aliases')
    aliases: Dict[str, str] = {}
    for alias_name, canonical_name in payload.items():
        alias = _require_non_empty_str(alias_name, key='aliases').lower()
        canonical = _require_non_empty_str(canonical_name, key='aliases').lower()
        if alias in aliases:
            raise ConfigError('Duplicate alias', key='aliases', alias=alias)
        aliases[alias] = canonical
    return aliases


def _normalize_capabilities(value: object) -> Dict[str, Dict[str, object]]:
    payload = _require_mapping(value, key='capabilities')
    capabilities: Dict[str, Dict[str, object]] = {}
    for capability_name, raw_capability in payload.items():
        capability = _require_non_empty_str(capability_name, key='capabilities').lower()
        if capability in capabilities:
            raise ConfigError(
                'Duplicate capability definition', key='capabilities', capability=capability
            )
        capability_mapping = _require_mapping(raw_capability, key='capabilities')
        for key in capability_mapping:
            if key not in ('cardinality', 'description'):
                raise ConfigError('Unknown capability key', key=key, capability=capability)
        cardinality = _require_non_empty_str(
            _require_mapping_key(capability_mapping, 'cardinality'),
            key='capabilities.cardinality',
        ).lower()
        if cardinality not in _CARDINALITIES:
            raise ConfigError(
                'Invalid capability cardinality',
                key='capabilities.cardinality',
                capability=capability,
                allowed=', '.join(_CARDINALITIES),
            )
        description = str(capability_mapping.get('description', '') or '')
        capabilities[capability] = {
            'cardinality': cardinality,
            'description': description,
        }
    if not capabilities:
        raise ConfigError('At least one capability is required', key='capabilities')
    return capabilities


def _validate_capability_order(
    capability_order: Tuple[str, ...],
    capabilities: Mapping[str, object],
) -> None:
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


def _normalize_components(value: object) -> Dict[str, Dict[str, object]]:
    return normalize_catalog_components(value)


def _normalize_providers(  # noqa: C901
    value: object,
    *,
    capabilities: Mapping[str, Dict[str, object]],
    components: Mapping[str, Dict[str, object]],
) -> Dict[str, Dict[str, Dict[str, object]]]:
    payload = _require_mapping(value, key='providers')
    providers: Dict[str, Dict[str, Dict[str, object]]] = {}
    for capability_name, raw_provider_group in payload.items():
        capability = _require_non_empty_str(capability_name, key='providers').lower()
        if capability not in capabilities:
            raise ConfigError(
                'Provider group references unknown capability',
                key='providers',
                capability=capability,
            )
        group_mapping = _require_mapping(raw_provider_group, key='providers')
        group: Dict[str, Dict[str, object]] = {}
        for provider_name, raw_provider in group_mapping.items():
            provider = _require_non_empty_str(provider_name, key='providers').lower()
            if provider in group:
                raise ConfigError(
                    'Duplicate provider in capability group',
                    key='providers',
                    capability=capability,
                    provider=provider,
                )
            provider_mapping = _require_mapping(raw_provider, key='providers')
            for key in provider_mapping:
                if key not in _PROVIDER_KEYS:
                    raise ConfigError(
                        'Unknown provider key',
                        key=key,
                        capability=capability,
                        provider=provider,
                    )
            component_names = _normalize_optional_name_list(
                provider_mapping.get('components'),
                key='providers.components',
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
            required_env = _normalize_optional_name_list(
                provider_mapping.get('required_env'),
                key='providers.required_env',
            )
            group[provider] = {
                'components': tuple(component_names),
                'required_env': required_env,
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


def _normalize_profiles(  # noqa: C901
    value: object,
    *,
    capabilities: Mapping[str, Dict[str, object]],
    providers: Mapping[str, Mapping[str, Dict[str, object]]],
) -> Dict[str, Dict[str, object]]:
    payload = _require_mapping(value, key='profiles')
    profiles: Dict[str, Dict[str, object]] = {}
    for profile_name, raw_profile in payload.items():
        profile = _require_non_empty_str(profile_name, key='profiles').lower()
        if profile in profiles:
            raise ConfigError('Duplicate profile definition', key='profiles', profile=profile)
        profile_mapping = _require_mapping(raw_profile, key='profiles')
        for key in profile_mapping:
            if key not in _PROFILE_KEYS:
                raise ConfigError('Unknown profile key', key=key, profile=profile)
        extends_raw = profile_mapping.get('extends')
        extends = None
        if extends_raw is not None:
            extends = _require_non_empty_str(extends_raw, key='profiles.extends').lower()
        providers_mapping_raw = profile_mapping.get('providers')
        providers_mapping = {}
        if providers_mapping_raw is not None:
            providers_payload = _require_mapping(providers_mapping_raw, key='profiles.providers')
            for capability_name, provider_name in providers_payload.items():
                capability = _require_non_empty_str(
                    capability_name,
                    key='profiles.providers',
                ).lower()
                if capability not in capabilities:
                    raise ConfigError(
                        'Profile references unknown capability',
                        key='profiles.providers',
                        profile=profile,
                        capability=capability,
                    )
                provider = _require_non_empty_str(
                    provider_name,
                    key='profiles.providers',
                ).lower()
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


def _normalize_gate(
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
    payload = _require_mapping(value, key='gate')
    for key in payload:
        if key not in _GATE_KEYS:
            raise ConfigError('Unknown gate key', key=key)

    base_raw = _require_mapping_key(payload, 'base')
    gate_stage_required = _normalize_gate_stage_required(base_raw, gate_stages=gate_stages)

    provider_raw = payload.get('provider')
    gate_provider_stage_required = _normalize_gate_provider_required(
        provider_raw,
        gate_stages=gate_stages,
        capabilities=capabilities,
        providers=providers,
    )

    profile_raw = payload.get('profile')
    gate_profile_stage_edits = _normalize_gate_profile_edits(
        profile_raw,
        gate_stages=gate_stages,
        profiles=profiles,
    )
    return (
        gate_stage_required,
        gate_provider_stage_required,
        gate_profile_stage_edits,
    )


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
    """Normalize and validate one gate stage token.

    Args:
        raw_stage (object): Raw stage value from config.
        key (str): Config key path for validation context.
        gate_stages (Tuple[str, ...]): Allowed gate stage names.
        error_message (str): Validation error message for unknown stages.
        capability (Optional[str]): Optional capability context for provider stage errors.
        provider (Optional[str]): Optional provider context for provider stage errors.
        profile (Optional[str]): Optional profile context for profile stage errors.

    Returns:
        str: Normalized lower-case stage name.

    Raises:
        ConfigError: If stage token is empty or not part of allowed stages.
    """
    stage = _require_non_empty_str(raw_stage, key=key).lower()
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
    payload = _require_mapping(value, key='gate.base')
    required: Dict[str, Tuple[str, ...]] = {}
    for stage_name, raw_required in payload.items():
        stage = _normalize_gate_stage_name(
            stage_name,
            key='gate.base',
            gate_stages=gate_stages,
            error_message='Unknown gate stage in gate.base',
        )
        required[stage] = _normalize_name_list(raw_required, key='gate.base')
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
    payload = _require_mapping(value, key='gate.provider')
    normalized: Dict[str, Dict[str, Dict[str, Tuple[str, ...]]]] = {}
    for capability_name, raw_provider_group in payload.items():
        capability = _require_non_empty_str(capability_name, key='gate.provider').lower()
        if capability not in capabilities:
            raise ConfigError(
                'gate.provider references unknown capability',
                key='gate.provider',
                capability=capability,
            )
        group_payload = _require_mapping(raw_provider_group, key='gate.provider')
        normalized_group: Dict[str, Dict[str, Tuple[str, ...]]] = {}
        for provider_name, raw_stage_map in group_payload.items():
            provider = _require_non_empty_str(provider_name, key='gate.provider').lower()
            if provider not in providers[capability]:
                raise ConfigError(
                    'gate.provider references unknown provider',
                    key='gate.provider',
                    capability=capability,
                    provider=provider,
                )
            stage_payload = _require_mapping(raw_stage_map, key='gate.provider')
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
                stage_map[stage] = _normalize_name_list(raw_required, key='gate.provider')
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
    payload = _require_mapping(value, key='gate.profile')
    normalized: Dict[str, Dict[str, Dict[str, Tuple[str, ...]]]] = {}
    for profile_name, raw_stage_group in payload.items():
        profile = _require_non_empty_str(profile_name, key='gate.profile').lower()
        if profile not in profiles:
            raise ConfigError(
                'gate.profile references unknown profile',
                key='gate.profile',
                profile=profile,
            )
        stage_group = _require_mapping(raw_stage_group, key='gate.profile')
        normalized_stages: Dict[str, Dict[str, Tuple[str, ...]]] = {}
        for stage_name, raw_stage_edit in stage_group.items():
            stage = _normalize_gate_stage_name(
                stage_name,
                key='gate.profile',
                gate_stages=gate_stages,
                error_message='gate.profile references unknown stage',
                profile=profile,
            )
            stage_edit = _require_mapping(raw_stage_edit, key='gate.profile')
            for key in stage_edit:
                if key not in _GATE_STAGE_EDIT_KEYS:
                    raise ConfigError(
                        'Unknown gate.profile stage edit key',
                        key=key,
                        profile=profile,
                        stage=stage,
                    )
            add = _normalize_optional_name_list(stage_edit.get('add'), key='gate.profile.add')
            remove = _normalize_optional_name_list(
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


def _validate_aliases(
    aliases: Mapping[str, str],
    profiles: Mapping[str, Dict[str, object]],
) -> None:
    for alias_name, canonical_name in aliases.items():
        if alias_name in profiles:
            raise ConfigError(
                'Alias name conflicts with canonical profile name',
                key='aliases',
                alias=alias_name,
            )
        if canonical_name not in profiles:
            raise ConfigError(
                'Alias must point to canonical profile',
                key='aliases',
                alias=alias_name,
                canonical=canonical_name,
            )


def _resolve_profile_provider_selection(
    *,
    profiles: Mapping[str, Dict[str, object]],
    providers: Mapping[str, Mapping[str, Dict[str, object]]],
    capability_order: Tuple[str, ...],
) -> Dict[str, Dict[str, str]]:
    cache: Dict[str, Dict[str, str]] = {}
    visiting: Set[str] = set()

    def _resolve(profile_name: str) -> Dict[str, str]:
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


def _build_profile_component_plan(  # noqa: C901
    *,
    profile_name: str,
    provider_selection: Mapping[str, str],
    capability_order: Tuple[str, ...],
    providers: Mapping[str, Mapping[str, Dict[str, object]]],
    components: Mapping[str, Dict[str, object]],
) -> Tuple[Tuple[str, ...], Tuple[str, ...], Tuple[Dict[str, object], ...], Tuple[str, ...]]:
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
    """Append names to target once while preserving first-seen order.

    Args:
        target (List[str]): Ordered destination list.
        seen (Set[str]): Set tracking already-added names.
        names (Iterable[str]): Candidate names to append.
    """
    for name in names:
        if name in seen:
            continue
        seen.add(name)
        target.append(name)


def _build_profile_gate_required(
    *,
    profile_name: str,
    provider_selection: Mapping[str, str],
    capability_order: Tuple[str, ...],
    gate_stages: Tuple[str, ...],
    gate_stage_required: Mapping[str, Tuple[str, ...]],
    gate_provider_stage_required: Mapping[str, Mapping[str, Mapping[str, Tuple[str, ...]]]],
    gate_profile_stage_edits: Mapping[str, Mapping[str, Mapping[str, Tuple[str, ...]]]],
) -> Dict[str, Tuple[str, ...]]:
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
        required = _dedupe(required)
        stage_edits = profile_stage_edits.get(stage_name, {})
        add_servers = list(stage_edits.get('add', ()))
        remove_servers = list(stage_edits.get('remove', ()))
        required = _dedupe(required + add_servers)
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


def _normalize_contract_profiles(
    value: object,
    *,
    profiles: Mapping[str, Dict[str, object]],
) -> Tuple[str, ...]:
    if value is None:
        return ()
    profile_names = _normalize_optional_name_list(value, key='contract_profiles')
    unknown = [name for name in profile_names if name not in profiles]
    if unknown:
        raise ConfigError(
            'contract_profiles references unknown profile',
            key='contract_profiles',
            unknown=','.join(sorted(set(unknown))),
        )
    return tuple(profile_names)


def _dedupe(names: Iterable[str]) -> List[str]:
    deduped: List[str] = []
    seen: Set[str] = set()
    for raw_name in names:
        name = str(raw_name).strip().lower()
        if not name or name in seen:
            continue
        seen.add(name)
        deduped.append(name)
    return deduped


def _find_component_by_resource(
    components: Mapping[str, Dict[str, object]],
    resource_name: str,
) -> str:
    for component_name, component in components.items():
        if component['resource'] == resource_name:
            return component_name
    raise ConfigError(
        'Unable to resolve component for resource',
        key='components.resource',
        resource=resource_name,
    )
