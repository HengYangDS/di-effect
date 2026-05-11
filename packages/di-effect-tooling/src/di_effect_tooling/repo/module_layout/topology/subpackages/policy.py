"""Module-layout semantic-subpackage policy helpers.

Responsibility: provide private namespace-family and flat-directory policy normalization helpers.
Usage: import from sibling semantic-subpackage modules only.
Boundary: private policy shaping only; no filesystem inspection or message rendering.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional
from typing import Tuple

# ============================================================================
# Types and Constants
# ============================================================================

_MIN_PREFIX_TOKENS_FALLBACK = 2
_MIN_NAMESPACE_FAMILY_MEMBERS = 2
_NAMESPACE_FAMILY_SIZE_FALLBACK = 4
_MIN_FLAT_DIRECTORY_MODULES = 2
_FLAT_DIRECTORY_SIZE_FALLBACK = 8
_FLAT_DIRECTORY_LEVEL_FALLBACK = 'warning'
_MIN_ROLE_SUFFIX_MEMBERS = 2
_MIN_ROLE_SUFFIX_STEM_TOKENS = 2
_ROLE_SUFFIX_SIZE_FALLBACK = 3
_ROLE_SUFFIX_STEM_TOKEN_FALLBACK = 2
_ROLE_SUFFIX_LEVEL_FALLBACK = 'warning'
_ROLE_SUFFIXES_FALLBACK = (
    'access',
    'bootstrap',
    'cache',
    'commands',
    'config',
    'contract',
    'contracts',
    'control',
    'defaults',
    'entrypoints',
    'execution',
    'imports',
    'io',
    'metadata',
    'paths',
    'policy',
    'reporting',
    'runtime',
    'scope',
    'state',
    'support',
    'surfaces',
    'sync',
    'targets',
    'validation',
    'worktree',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _subpackage_config(policy: dict) -> Optional[dict]:
    raw = policy.get('namespace_families')
    if not isinstance(raw, dict):
        return None
    enabled = raw.get('enabled', True)
    if isinstance(enabled, bool) and not enabled:
        return None
    return raw


def _family_contexts(config: dict) -> Tuple[str, ...]:
    raw = config.get('contexts')
    if not isinstance(raw, list):
        return ('library',)
    contexts = []
    for item in raw:
        if isinstance(item, str):
            token = item.strip()
            if token and token not in contexts:
                contexts.append(token)
    return tuple(contexts) or ('library',)


def _min_prefix_tokens(config: dict) -> int:
    raw = config.get('min_prefix_tokens')
    return raw if isinstance(raw, int) and raw >= 1 else _MIN_PREFIX_TOKENS_FALLBACK


def _min_family_size(config: dict) -> int:
    raw = config.get('min_family_size')
    if isinstance(raw, int) and raw >= _MIN_NAMESPACE_FAMILY_MEMBERS:
        return raw
    return _NAMESPACE_FAMILY_SIZE_FALLBACK


def _min_family_size_for_directory(config: dict, *, rel_directory: str) -> int:
    for entry in _matching_directory_override_entries(config, rel_directory=rel_directory):
        raw = entry.get('min_family_size')
        if isinstance(raw, int) and raw >= _MIN_NAMESPACE_FAMILY_MEMBERS:
            return raw
    return _min_family_size(config)


def _result_level(config: dict) -> str:
    raw = config.get('level')
    if isinstance(raw, str) and raw.strip().lower() == 'warning':
        return 'warning'
    return 'error'


def _directory_override_entries(config: dict) -> Tuple[dict, ...]:
    raw = config.get('directory_overrides')
    if not isinstance(raw, list):
        return ()
    overrides: List[dict] = []
    seen = set()
    for item in raw:
        if not isinstance(item, dict):
            continue
        path = _normalize_directory_override_token(item.get('path'))
        path_suffix = _normalize_directory_override_token(item.get('path_suffix'))
        if not path and not path_suffix:
            continue
        key = (path, path_suffix)
        if key in seen:
            continue
        seen.add(key)
        overrides.append(
            {
                'path': path,
                'path_suffix': path_suffix,
                **item,
            }
        )
    return tuple(overrides)


def _targeted_only(config: dict) -> bool:
    raw = config.get('targeted_only')
    if isinstance(raw, bool):
        return raw
    return True


def _flat_directory_config(config: dict) -> Optional[dict]:
    raw = config.get('flat_directories')
    if not isinstance(raw, dict):
        return None
    enabled = raw.get('enabled', True)
    if isinstance(enabled, bool) and not enabled:
        return None
    return raw


def _role_suffix_config(config: dict) -> Optional[dict]:
    raw = config.get('role_suffixes')
    if not isinstance(raw, dict):
        return None
    enabled = raw.get('enabled', True)
    if isinstance(enabled, bool) and not enabled:
        return None
    return raw


def _role_suffix_tokens(config: dict) -> Tuple[str, ...]:
    raw = config.get('suffixes')
    if not isinstance(raw, list):
        return _ROLE_SUFFIXES_FALLBACK
    tokens = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = item.strip().strip('_').lower()
        if token and token not in tokens:
            tokens.append(token)
    return tuple(tokens) or _ROLE_SUFFIXES_FALLBACK


def _role_suffix_contexts(config: dict, *, default: Tuple[str, ...]) -> Tuple[str, ...]:
    raw = config.get('contexts')
    if not isinstance(raw, list):
        return default
    contexts = []
    for item in raw:
        if isinstance(item, str):
            token = item.strip()
            if token and token not in contexts:
                contexts.append(token)
    return tuple(contexts) or default


def _role_suffix_min_role_count(config: dict) -> int:
    raw = config.get('min_role_count')
    if isinstance(raw, int) and raw >= _MIN_ROLE_SUFFIX_MEMBERS:
        return raw
    return _ROLE_SUFFIX_SIZE_FALLBACK


def _role_suffix_min_role_count_for_directory(
    config: dict,
    *,
    rel_directory: str,
) -> int:
    for entry in _matching_role_suffix_override_entries(config, rel_directory=rel_directory):
        raw = entry.get('min_role_count')
        if isinstance(raw, int) and raw >= _MIN_ROLE_SUFFIX_MEMBERS:
            return raw
    return _role_suffix_min_role_count(config)


def _role_suffix_min_stem_tokens(config: dict) -> int:
    raw = config.get('min_stem_tokens')
    if isinstance(raw, int) and raw >= _MIN_ROLE_SUFFIX_STEM_TOKENS:
        return raw
    return _ROLE_SUFFIX_STEM_TOKEN_FALLBACK


def _role_suffix_level(config: dict) -> str:
    raw = config.get('level')
    if isinstance(raw, str) and raw.strip().lower() == 'error':
        return 'error'
    return _ROLE_SUFFIX_LEVEL_FALLBACK


def _role_suffix_targeted_only(config: dict, *, default: bool) -> bool:
    raw = config.get('targeted_only')
    if isinstance(raw, bool):
        return raw
    return default


def _role_suffix_public_only(config: dict) -> bool:
    raw = config.get('public_only')
    if isinstance(raw, bool):
        return raw
    return True


def _flat_directory_contexts(config: dict, *, default: Tuple[str, ...]) -> Tuple[str, ...]:
    raw = config.get('contexts')
    if not isinstance(raw, list):
        return default
    contexts = []
    for item in raw:
        if isinstance(item, str):
            token = item.strip()
            if token and token not in contexts:
                contexts.append(token)
    return tuple(contexts) or default


def _flat_directory_min_module_count(config: dict) -> int:
    raw = config.get('min_module_count')
    if isinstance(raw, int) and raw >= _MIN_FLAT_DIRECTORY_MODULES:
        return raw
    return _FLAT_DIRECTORY_SIZE_FALLBACK


def _flat_directory_min_module_count_for_directory(
    config: dict,
    *,
    rel_directory: str,
) -> int:
    for entry in _matching_flat_directory_override_entries(config, rel_directory=rel_directory):
        raw = entry.get('min_module_count')
        if isinstance(raw, int) and raw >= _MIN_FLAT_DIRECTORY_MODULES:
            return raw
    return _flat_directory_min_module_count(config)


def _flat_directory_level(config: dict) -> str:
    raw = config.get('level')
    if isinstance(raw, str) and raw.strip().lower() == 'error':
        return 'error'
    return _FLAT_DIRECTORY_LEVEL_FALLBACK


def _flat_directory_targeted_only(config: dict, *, default: bool) -> bool:
    raw = config.get('targeted_only')
    if isinstance(raw, bool):
        return raw
    return default


def _flat_directory_public_only(config: dict) -> bool:
    raw = config.get('public_only')
    if isinstance(raw, bool):
        return raw
    return True


def _flat_directory_closed_directories(config: dict) -> Tuple[str, ...]:
    return tuple(
        entry['path'] for entry in _flat_directory_closed_directory_entries(config) if entry['path']
    )


def _flat_directory_is_closed_directory(config: dict, *, rel_directory: str) -> bool:
    return bool(
        _matching_override_entries(_flat_directory_closed_directory_entries(config), rel_directory)
    )


def _flat_directory_closed_directory_entries(config: dict) -> Tuple[dict, ...]:
    raw = config.get('closed_directories')
    if not isinstance(raw, list):
        return ()
    entries: List[dict] = []
    seen = set()
    for item in raw:
        if isinstance(item, str):
            path = _normalize_directory_override_token(item)
            path_suffix = ''
        elif isinstance(item, dict):
            path = _normalize_directory_override_token(item.get('path'))
            path_suffix = _normalize_directory_override_token(item.get('path_suffix'))
        else:
            continue
        if not path and not path_suffix:
            continue
        key = (path, path_suffix)
        if key in seen:
            continue
        seen.add(key)
        entries.append(
            {
                'path': path,
                'path_suffix': path_suffix,
            }
        )
    return tuple(entries)


def _flat_directory_directory_override_entries(config: dict) -> Tuple[dict, ...]:
    raw = config.get('directory_overrides')
    if not isinstance(raw, list):
        return ()
    overrides: List[dict] = []
    seen = set()
    for item in raw:
        if not isinstance(item, dict):
            continue
        path = _normalize_directory_override_token(item.get('path'))
        path_suffix = _normalize_directory_override_token(item.get('path_suffix'))
        if not path and not path_suffix:
            continue
        key = (path, path_suffix)
        if key in seen:
            continue
        seen.add(key)
        overrides.append(
            {
                'path': path,
                'path_suffix': path_suffix,
                **item,
            }
        )
    return tuple(overrides)


def _role_suffix_directory_override_entries(config: dict) -> Tuple[dict, ...]:
    raw = config.get('directory_overrides')
    if not isinstance(raw, list):
        return ()
    overrides: List[dict] = []
    seen = set()
    for item in raw:
        if not isinstance(item, dict):
            continue
        path = _normalize_directory_override_token(item.get('path'))
        path_suffix = _normalize_directory_override_token(item.get('path_suffix'))
        if not path and not path_suffix:
            continue
        key = (path, path_suffix)
        if key in seen:
            continue
        seen.add(key)
        overrides.append(
            {
                'path': path,
                'path_suffix': path_suffix,
                **item,
            }
        )
    return tuple(overrides)


def _matching_directory_override_entries(
    config: dict,
    *,
    rel_directory: str,
) -> Tuple[dict, ...]:
    return _matching_override_entries(_directory_override_entries(config), rel_directory)


def _matching_flat_directory_override_entries(
    config: dict,
    *,
    rel_directory: str,
) -> Tuple[dict, ...]:
    return _matching_override_entries(
        _flat_directory_directory_override_entries(config), rel_directory
    )


def _matching_role_suffix_override_entries(
    config: dict,
    *,
    rel_directory: str,
) -> Tuple[dict, ...]:
    return _matching_override_entries(
        _role_suffix_directory_override_entries(config), rel_directory
    )


def _matching_override_entries(
    overrides: Tuple[dict, ...],
    rel_directory: str,
) -> Tuple[dict, ...]:
    exact_matches = []
    suffix_matches = []
    for entry in overrides:
        path = _normalize_directory_override_token(entry.get('path'))
        if path and rel_directory == path:
            exact_matches.append(entry)
            continue
        path_suffix = _normalize_directory_override_token(entry.get('path_suffix'))
        if path_suffix and _path_has_suffix(rel_directory, path_suffix):
            suffix_matches.append(entry)
    suffix_matches.sort(
        key=lambda entry: len(_normalize_directory_override_token(entry.get('path_suffix'))),
        reverse=True,
    )
    return tuple(exact_matches + suffix_matches)


def _normalize_directory_override_token(value: object) -> str:
    return str(value or '').strip().strip('/')


def _path_has_suffix(path: str, suffix: str) -> bool:
    return path == suffix or path.endswith('/' + suffix)
