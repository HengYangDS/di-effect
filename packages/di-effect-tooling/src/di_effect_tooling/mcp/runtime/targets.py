"""MCP target-rule config helpers.

Responsibility: Load and apply tracked target-specific MCP payload rules.
Usage: Call ``load_mcp_target_rules`` or ``apply_mcp_target_payload`` in install/sync flows.
Boundary: Config parsing and in-memory payload mutation only.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from copy import deepcopy
from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import Union
from typing import cast

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.config.files import load_config_mapping
from di_effect_tooling.config.files import resolve_config_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_TARGETS_CONFIG_ENV',
    'DEFAULT_TARGETS_CONFIG_REL',
    'LOCAL_CLIENT_TARGET',
    'McpTargetRules',
    'apply_mcp_target_payload',
    'load_mcp_target_rules',
    'resolve_targets_config_path',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_TARGETS_CONFIG_ENV = 'DI_EFFECT_MCP_TARGETS_CONFIG'
DEFAULT_TARGETS_CONFIG_REL = Path('.config') / 'tooling' / 'mcp' / 'targets.toml'
TARGETS_SCHEMA_VERSION = 1
LOCAL_CLIENT_TARGET = 'local-client'

_TOP_LEVEL_KEYS = (
    'aliases',
    'default_target',
    'schema_version',
    'targets',
)
_TARGET_KEYS = (
    'description',
    'remove_servers',
    'replace_servers',
)
_REPLACE_KEYS = (
    'fallback_args',
    'fallback_command',
    'if_args_contain',
    'name',
    'remove_keys',
    'replace_with_server',
    'set_meta',
)

# ============================================================================
# Public API
# ============================================================================


class McpTargetRules(object):
    """Immutable MCP target rules loaded from tracked config."""

    __slots__ = (
        'aliases',
        'default_target',
        'schema_version',
        'targets',
    )

    def __init__(
        self,
        *,
        schema_version: int,
        default_target: str,
        aliases: Dict[str, str],
        targets: Dict[str, Dict[str, object]],
    ) -> None:
        """Initialize target-rule config.

        Args:
            schema_version (int): Input schema version.
            default_target (str): Input default target.
            aliases (Dict[str, str]): Input aliases.
            targets (Dict[str, Dict[str, object]]): Input targets.
        """
        self.schema_version = schema_version
        self.default_target = default_target
        self.aliases = aliases
        self.targets = targets

    @classmethod
    def from_mapping(cls, mapping: Mapping[str, object]) -> 'McpTargetRules':
        """Build target rules from a strict mapping payload.

        Args:
            mapping (Mapping[str, object]): Input mapping.

        Returns:
            McpTargetRules: Computed result.

        Raises:
            ConfigError: Raised when the operation fails.
        """
        _validate_top_level_keys(mapping)
        schema_version = _normalize_schema_version(_require_mapping_key(mapping, 'schema_version'))
        default_target = _require_non_empty_str(
            _require_mapping_key(mapping, 'default_target'),
            key='default_target',
        ).lower()
        aliases = _normalize_aliases(_require_mapping_key(mapping, 'aliases'))
        targets = _normalize_targets(_require_mapping_key(mapping, 'targets'))
        if default_target not in targets:
            raise ConfigError(
                'default_target must reference a canonical target key',
                key='default_target',
            )
        _validate_aliases(aliases, targets)
        return cls(
            schema_version=schema_version,
            default_target=default_target,
            aliases=aliases,
            targets=targets,
        )

    def has_target(self, target: Optional[str]) -> bool:
        """Return whether a target or alias exists in tracked rules.

        Args:
            target (Optional[str]): Input target.

        Returns:
            bool: Computed result.
        """
        if target is None:
            return False
        normalized = str(target).strip().lower()
        if not normalized:
            return False
        canonical = self.aliases.get(normalized, normalized)
        return canonical in self.targets

    def canonical_target(self, target: Optional[str]) -> str:
        """Resolve a target alias or fallback to the tracked default target.

        Args:
            target (Optional[str]): Input target.

        Returns:
            str: Computed result.

        Raises:
            ConfigError: Raised when the operation fails.
        """
        normalized = (target or self.default_target).strip().lower()
        if not normalized:
            normalized = self.default_target
        canonical = self.aliases.get(normalized, normalized)
        if canonical not in self.targets:
            allowed = ', '.join(self.available_targets())
            raise ConfigError(
                'Unknown MCP target',
                key='target',
                target=normalized,
                allowed=allowed,
            )
        return canonical

    def available_targets(self) -> Tuple[str, ...]:
        """Return canonical targets plus accepted aliases.

        Returns:
            Tuple[str, ...]: Computed result.
        """
        canonical = tuple(sorted(self.targets.keys()))
        aliases = tuple(sorted(self.aliases.keys()))
        return canonical + aliases

    def apply(
        self,
        payload: Optional[Dict[str, object]],
        *,
        target: Optional[str] = None,
    ) -> Optional[Dict[str, object]]:
        """Apply one canonical target rule-set to an MCP payload.

        Args:
            payload (Optional[Dict[str, object]]): Input payload.
            target (Optional[str]): Input target.

        Returns:
            Optional[Dict[str, object]]: Computed result.
        """
        if payload is None:
            return None
        canonical_target = self.canonical_target(target)
        rules = self.targets[canonical_target]
        adapted = deepcopy(payload)
        servers = adapted.get('mcpServers')
        if not isinstance(servers, dict):
            return adapted
        server_map = cast(Dict[str, object], servers)
        replace_rules = cast(Tuple[Dict[str, object], ...], rules['replace_servers'])
        for rule in replace_rules:
            server_name = cast(str, rule['name'])
            if not _replacement_matches(server_map.get(server_name), rule):
                continue
            server_map[server_name] = _build_replacement_payload(server_map, rule)
        remove_servers = cast(Tuple[str, ...], rules['remove_servers'])
        for server_name in remove_servers:
            server_map.pop(server_name, None)
        if canonical_target == LOCAL_CLIENT_TARGET:
            _remove_server_keys(server_map, keys=('_meta',))
        return adapted


def resolve_targets_config_path(
    path: Optional[Union[str, Path]] = None,
    *,
    root: Optional[Path] = None,
    env_key: str = DEFAULT_TARGETS_CONFIG_ENV,
    default_rel: Path = DEFAULT_TARGETS_CONFIG_REL,
) -> Path:
    """Resolve the MCP target-rule config path.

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
        env_value = env_raw.strip()
        if not env_value:
            raise ConfigError('Empty MCP targets config path override', key=env_key)
        return Path(env_value).expanduser().resolve()
    base = root or repo_root()
    candidate = (base / default_rel).resolve()
    if not candidate.exists():
        raise ConfigError('Missing MCP targets config', path=str(candidate))
    return candidate


def load_mcp_target_rules(
    path: Optional[Union[str, Path]] = None,
    *,
    root: Optional[Path] = None,
) -> McpTargetRules:
    """Load and validate tracked MCP target rules.

    Args:
        path (Optional[Union[str, Path]]): Filesystem path.
        root (Optional[Path]): Input root.

    Returns:
        McpTargetRules: Computed result.
    """
    config_path = resolve_targets_config_path(path, root=root)
    mapping = load_config_mapping(config_path, section=None, base=root)
    return McpTargetRules.from_mapping(mapping)


def apply_mcp_target_payload(
    payload: Optional[Dict[str, object]],
    *,
    target: Optional[str] = None,
    rules: Optional[McpTargetRules] = None,
    root: Optional[Path] = None,
) -> Optional[Dict[str, object]]:
    """Return a payload adapted for one tracked MCP target.

    Args:
        payload (Optional[Dict[str, object]]): Input payload.
        target (Optional[str]): Input target.
        rules (Optional[McpTargetRules]): Input rules.
        root (Optional[Path]): Input root.

    Returns:
        Optional[Dict[str, object]]: Computed result.
    """
    model = rules or load_mcp_target_rules(root=root)
    return model.apply(payload, target=target)


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_top_level_keys(mapping: Mapping[str, object]) -> None:
    for key in mapping:
        if key not in _TOP_LEVEL_KEYS:
            raise ConfigError('Unknown MCP targets config key', key=key)
    for key in _TOP_LEVEL_KEYS:
        if key not in mapping:
            raise ConfigError('Missing MCP targets config key', key=key)


def _normalize_schema_version(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError('MCP targets schema_version must be an integer', key='schema_version')
    if value != TARGETS_SCHEMA_VERSION:
        raise ConfigError(
            'Unsupported MCP targets schema_version',
            key='schema_version',
            expected=str(TARGETS_SCHEMA_VERSION),
            actual=str(value),
        )
    return value


def _normalize_aliases(value: object) -> Dict[str, str]:
    payload = _require_mapping(value, key='aliases')
    aliases: Dict[str, str] = {}
    for alias_name, target_name in payload.items():
        alias = _require_non_empty_str(alias_name, key='aliases').lower()
        canonical = _require_non_empty_str(target_name, key='aliases').lower()
        aliases[alias] = canonical
    return aliases


def _normalize_targets(value: object) -> Dict[str, Dict[str, object]]:
    payload = _require_mapping(value, key='targets')
    targets: Dict[str, Dict[str, object]] = {}
    for raw_name, raw_target in payload.items():
        target_name = _require_non_empty_str(raw_name, key='targets').lower()
        target_mapping = _require_mapping(raw_target, key='targets')
        for key in target_mapping:
            if key not in _TARGET_KEYS:
                raise ConfigError(
                    'Unknown MCP target key',
                    key=key,
                    target=target_name,
                )
        targets[target_name] = {
            'description': str(target_mapping.get('description', '') or ''),
            'remove_servers': _normalize_optional_name_list(
                target_mapping.get('remove_servers'),
                key='targets.remove_servers',
            ),
            'replace_servers': _normalize_replace_rules(
                target_mapping.get('replace_servers'),
                target=target_name,
            ),
        }
    if not targets:
        raise ConfigError('At least one MCP target is required', key='targets')
    return targets


def _normalize_replace_rules(
    value: object,
    *,
    target: str,
) -> Tuple[Dict[str, object], ...]:
    if value is None:
        return ()
    if not isinstance(value, list):
        raise ConfigError(
            'targets.replace_servers must be a list',
            key='targets.replace_servers',
            target=target,
        )
    rules: List[Dict[str, object]] = []
    for raw_rule in value:
        rule = _require_mapping(raw_rule, key='targets.replace_servers')
        for key in rule:
            if key not in _REPLACE_KEYS:
                raise ConfigError(
                    'Unknown MCP target replace rule key',
                    key=key,
                    target=target,
                )
        name = _require_non_empty_str(_require_mapping_key(rule, 'name'), key='name').lower()
        replace_with_server = _normalize_optional_str(rule.get('replace_with_server'))
        if replace_with_server is not None:
            replace_with_server = replace_with_server.lower()
        fallback_command = _normalize_optional_str(rule.get('fallback_command'))
        fallback_args = _normalize_optional_str_tuple(
            rule.get('fallback_args'),
            key='fallback_args',
        )
        if replace_with_server is None and fallback_command is None:
            raise ConfigError(
                'Target replacement must define replace_with_server or fallback_command',
                key='targets.replace_servers',
                target=target,
                name=name,
            )
        set_meta = _normalize_meta_mapping(rule.get('set_meta'), target=target, name=name)
        rules.append(
            {
                'target': target,
                'name': name,
                'if_args_contain': _normalize_optional_str_tuple(
                    rule.get('if_args_contain'),
                    key='if_args_contain',
                ),
                'replace_with_server': replace_with_server,
                'fallback_command': fallback_command,
                'fallback_args': fallback_args,
                'remove_keys': _normalize_optional_str_tuple(
                    rule.get('remove_keys'),
                    key='remove_keys',
                ),
                'set_meta': set_meta,
            }
        )
    return tuple(rules)


def _normalize_meta_mapping(
    value: object,
    *,
    target: str,
    name: str,
) -> Dict[str, str]:
    if value is None:
        return {}
    payload = _require_mapping(value, key='set_meta')
    meta: Dict[str, str] = {}
    for raw_key, raw_value in payload.items():
        key = _require_non_empty_str(raw_key, key='set_meta')
        meta[key] = _require_non_empty_str(raw_value, key='set_meta')
    if not meta:
        raise ConfigError(
            'Target replacement set_meta must not be empty',
            key='targets.replace_servers',
            target=target,
            name=name,
        )
    return meta


def _validate_aliases(
    aliases: Mapping[str, str],
    targets: Mapping[str, Dict[str, object]],
) -> None:
    for alias_name, canonical_name in aliases.items():
        if alias_name in targets:
            raise ConfigError(
                'Alias name conflicts with canonical target name',
                key='aliases',
                alias=alias_name,
            )
        if canonical_name not in targets:
            raise ConfigError(
                'Alias must point to canonical target',
                key='aliases',
                alias=alias_name,
                canonical=canonical_name,
            )


def _replacement_matches(server: object, rule: Mapping[str, object]) -> bool:
    if not isinstance(server, dict):
        return False
    server_payload = cast(Mapping[str, object], server)
    match_tokens = cast(Tuple[str, ...], rule['if_args_contain'])
    if not match_tokens:
        return True
    args = server_payload.get('args')
    if not isinstance(args, list):
        return False
    for token in match_tokens:
        if any(isinstance(item, str) and token in item for item in args):
            return True
    return False


def _build_replacement_payload(
    servers: Mapping[str, object],
    rule: Mapping[str, object],
) -> Dict[str, object]:
    source_server_name = cast(Optional[str], rule['replace_with_server'])
    replacement: Dict[str, object]
    if source_server_name is not None:
        source_server = servers.get(source_server_name)
        if isinstance(source_server, dict):
            replacement = cast(Dict[str, object], deepcopy(source_server))
        else:
            replacement = _build_fallback_payload(rule)
    else:
        replacement = _build_fallback_payload(rule)
    for key in cast(Tuple[str, ...], rule['remove_keys']):
        replacement.pop(key, None)
    set_meta = cast(Dict[str, str], rule['set_meta'])
    if set_meta:
        meta = replacement.get('_meta')
        meta_payload = cast(Dict[str, object], dict(meta) if isinstance(meta, dict) else {})
        meta_payload.update(set_meta)
        replacement['_meta'] = meta_payload
    return replacement


def _build_fallback_payload(rule: Mapping[str, object]) -> Dict[str, object]:
    command = cast(Optional[str], rule['fallback_command'])
    if command is None:
        raise ConfigError(
            'Target replacement could not resolve fallback payload',
            key='targets.replace_servers',
            target=cast(str, rule['target']),
            name=cast(str, rule['name']),
        )
    payload: Dict[str, object] = {'command': command}
    fallback_args = cast(Tuple[str, ...], rule['fallback_args'])
    if fallback_args:
        payload['args'] = list(fallback_args)
    return payload


def _remove_server_keys(
    servers: Mapping[str, object],
    *,
    keys: Tuple[str, ...],
) -> None:
    """Drop unsupported keys from concrete MCP server payloads in place.

    Args:
        servers (Mapping[str, object]): Concrete MCP server payloads keyed by exported
            server name.
        keys (Tuple[str, ...]): Unsupported keys to remove from each concrete server
            payload.
    """
    for raw_server in servers.values():
        if not isinstance(raw_server, dict):
            continue
        server = cast(Dict[str, object], raw_server)
        for key in keys:
            server.pop(key, None)


def _require_mapping_key(mapping: Mapping[str, object], key: str) -> object:
    if key not in mapping:
        raise ConfigError('Missing MCP targets config key', key=key)
    return mapping[key]


def _require_mapping(value: object, *, key: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise ConfigError('Expected mapping', key=key)
    return cast(Mapping[str, object], value)


def _require_non_empty_str(value: object, *, key: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError('Expected non-empty string', key=key)
    return value.strip()


def _normalize_optional_name_list(value: object, *, key: str) -> Tuple[str, ...]:
    if value is None:
        return ()
    return tuple(item.lower() for item in _normalize_optional_str_tuple(value, key=key))


def _normalize_optional_str_tuple(value: object, *, key: str) -> Tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list):
        raise ConfigError('Expected list of strings', key=key)
    values: List[str] = []
    seen = set()
    for item in value:
        token = _require_non_empty_str(item, key=key)
        if token in seen:
            continue
        seen.add(token)
        values.append(token)
    return tuple(values)


def _normalize_optional_str(value: object) -> Optional[str]:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ConfigError('Expected string value')
    token = value.strip()
    return token or None
