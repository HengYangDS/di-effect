"""Format selection policy helpers.

Responsibility: Share format policy rules across scripts and CLI helpers.
Usage: Import to validate format selection rules or emit guidance.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Set

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DISALLOWED_EXTENSIONS',
    'DISALLOWED_JSON',
    'EXT_ALLOWLIST',
    'FORMAT_SELECTION_POLICY_DEFAULT_PATH',
    'FORMAT_SELECTION_POLICY_ENV',
    'FORMAT_SELECTION_POLICY_PATH',
    'INI_PREFIXES',
    'JSONL_PREFIXES',
    'JSON_ALLOWED_FILES',
    'JSON_ALLOWED_PREFIXES',
    'LOG_PREFIXES',
    'ROOT_ALLOWED_FILES',
    'TOOL_PREFIXES',
    'TXT_ALLOWED_FILES',
    'TXT_PREFIXES',
    'XML_PREFIXES',
    'YAML_PREFIXES',
    'allowed_prefixes_for_extension',
    'is_extension_allowed',
    'is_json_allowed',
    'is_lock_path',
    'is_runtime_artifact_path',
    'is_schema_path',
    'is_test_path',
    'is_txt_allowed',
    'is_tool_bound_prefix',
]

# ============================================================================
# Types and Constants
# ============================================================================

FORMAT_SELECTION_POLICY_ENV = 'DI_EFFECT_FORMAT_SELECTION_POLICY_PATH'
FORMAT_SELECTION_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/format_selection.toml')
FORMAT_SELECTION_POLICY_PATH = FORMAT_SELECTION_POLICY_DEFAULT_PATH.as_posix()
ROOT_ALLOWED_FILES = set()  # type: Set[str]
YAML_PREFIXES = set()  # type: Set[str]
XML_PREFIXES = set()  # type: Set[str]
INI_PREFIXES = set()  # type: Set[str]
TOOL_PREFIXES = set()  # type: Set[str]
LOG_PREFIXES = set()  # type: Set[str]
JSONL_PREFIXES = set()  # type: Set[str]
TXT_PREFIXES = set()  # type: Set[str]
TXT_ALLOWED_FILES = set()  # type: Set[str]
DISALLOWED_EXTENSIONS = set()  # type: Set[str]
DISALLOWED_JSON = {}  # type: Dict[str, str]
JSON_ALLOWED_FILES = set()  # type: Set[str]
JSON_ALLOWED_PREFIXES = set()  # type: Set[str]
EXT_ALLOWLIST = {}  # type: Dict[str, Set[str]]

# ============================================================================
# Public API
# ============================================================================


def allowed_prefixes_for_extension(ext: str) -> Set[str]:
    """Return allowed prefixes for an extension.

    Args:
        ext (str): File extension (lowercase, leading dot).

    Returns:
        Set[str]: Allowed path prefixes.
    """
    return set(EXT_ALLOWLIST.get(ext, set()))


def is_extension_allowed(rel: str, ext: str) -> bool:
    """Return whether the extension is allowed for the path.

    Args:
        rel (str): Path relative to the repo root.
        ext (str): File extension (lowercase, leading dot).

    Returns:
        bool: True when the extension is allowed for the path.
    """
    if ext == '.txt':
        return is_txt_allowed(rel)
    if ext in ('.log', '.jsonl'):
        return is_runtime_artifact_path(rel)
    if ext in DISALLOWED_EXTENSIONS:
        return False
    if rel in ROOT_ALLOWED_FILES:
        return True
    prefixes = EXT_ALLOWLIST.get(ext)
    if not prefixes:
        return True
    return any(rel.startswith(prefix) for prefix in prefixes)


def is_json_allowed(rel: str) -> bool:
    """Return whether JSON is allowed for the path.

    Args:
        rel (str): Path relative to the repo root.

    Returns:
        bool: True when the JSON file is allowlisted.
    """
    if rel in JSON_ALLOWED_FILES:
        return True
    return any(rel.startswith(prefix) for prefix in JSON_ALLOWED_PREFIXES)


def is_tool_bound_prefix(rel: str) -> bool:
    """Return whether the path is under a tool-bound prefix.

    Args:
        rel (str): Path relative to the repo root.

    Returns:
        bool: True when the path is tool-bound.
    """
    return any(rel.startswith(prefix) for prefix in TOOL_PREFIXES)


def is_runtime_artifact_path(rel: str) -> bool:
    """Return whether the path is a runtime-artifact location.

    Args:
        rel (str): Path relative to the repo root.

    Returns:
        bool: True when the path is a runtime artifact under ``var/``.
    """
    return rel.startswith('var/')


def is_txt_allowed(rel: str) -> bool:
    """Return whether plain text is allowed for the path.

    Args:
        rel (str): Path relative to the repo root.

    Returns:
        bool: True when the path is an approved plain-text contract.

    Plain text is intentionally narrow to avoid ambiguous ad-hoc documents.
    """
    if rel in TXT_ALLOWED_FILES:
        return True
    if rel.startswith('tests/snapshots/'):
        return True
    if is_runtime_artifact_path(rel):
        return True
    if rel.startswith('.config/requirements/'):
        return True
    return rel.endswith('/requirements.txt') and rel.startswith(('packages/', 'tools/'))


def is_schema_path(rel: str) -> bool:
    """Return True when the path looks like a schema artifact.

    Args:
        rel (str): Path relative to the repo root.

    Returns:
        bool: True when the path targets a schema artifact.
    """
    return rel.endswith('.schema.json') or '/schema/' in rel


def is_lock_path(rel: str) -> bool:
    """Return True when the path looks like a lock artifact.

    Args:
        rel (str): Path relative to the repo root.

    Returns:
        bool: True when the path targets a lock artifact.
    """
    return rel.endswith('.lock.json') or 'lock' in Path(rel).name


def is_test_path(rel: str) -> bool:
    """Return True when the path looks like a test artifact.

    Args:
        rel (str): Path relative to the repo root.

    Returns:
        bool: True when the path targets a test artifact.
    """
    return rel.startswith('tests/') or '/tests/' in rel


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_prefix(value: str) -> str:
    """Normalize a prefix token to POSIX form.

    Args:
        value (str): Raw prefix token.

    Returns:
        str: Normalized POSIX-style prefix.
    """
    return value.replace('\\', '/').strip()


def _as_string_set(raw: object, *, normalize_paths: bool = False) -> Set[str]:
    """Return a set of string entries from raw list input.

    Args:
        raw (object): Candidate list payload.
        normalize_paths (bool): When True, normalize entries as relative paths.

    Returns:
        Set[str]: Normalized, deduplicated string entries.

    Raises:
        TypeError: If ``raw`` is not ``list[str]``.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values: Set[str] = set()
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = normalize_rel_path(item) if normalize_paths else _normalize_prefix(item)
        if token:
            values.add(token)
    return values


def _parse_disallowed_json(table: object) -> Dict[str, str]:
    """Parse the ``[json.disallowed]`` mapping.

    Args:
        table (object): Raw table payload.

    Returns:
        Dict[str, str]: Normalized path-to-reason mapping.

    Raises:
        TypeError: If ``table`` is not ``dict[str, str]``.
        ValueError: If any path or reason is empty after normalization.
    """
    if not isinstance(table, dict):
        raise TypeError(f'Expected dict, got {type(table).__name__}')
    parsed: Dict[str, str] = {}
    for raw_path, raw_reason in table.items():
        if not isinstance(raw_path, str) or not isinstance(raw_reason, str):
            raise TypeError('json.disallowed keys and values must be strings')
        path = normalize_rel_path(raw_path)
        reason = raw_reason.strip()
        if not path or not reason:
            raise ValueError('json.disallowed entries must have non-empty path and reason')
        parsed[path] = reason
    return parsed


def _parse_extension_allowlist(table: object) -> Dict[str, Set[str]]:
    """Parse the ``[extension_allowlist]`` mapping.

    Args:
        table (object): Raw allowlist payload.

    Returns:
        Dict[str, Set[str]]: Normalized extension-to-prefix mapping.

    Raises:
        TypeError: If ``table`` contains invalid key/value types.
        ValueError: If any extension key is empty.
    """
    if not isinstance(table, dict):
        raise TypeError(f'Expected dict, got {type(table).__name__}')
    parsed: Dict[str, Set[str]] = {}
    for raw_ext, raw_prefixes in table.items():
        if not isinstance(raw_ext, str):
            raise TypeError('extension_allowlist keys must be strings')
        ext = raw_ext.strip().lower()
        if not ext:
            raise ValueError('extension_allowlist keys must be non-empty')
        if not ext.startswith('.'):
            ext = '.' + ext
        parsed[ext] = _as_string_set(raw_prefixes)
    return parsed


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global ROOT_ALLOWED_FILES  # noqa: PLW0603
    global YAML_PREFIXES  # noqa: PLW0603
    global XML_PREFIXES  # noqa: PLW0603
    global INI_PREFIXES  # noqa: PLW0603
    global TOOL_PREFIXES  # noqa: PLW0603
    global LOG_PREFIXES  # noqa: PLW0603
    global JSONL_PREFIXES  # noqa: PLW0603
    global TXT_PREFIXES  # noqa: PLW0603
    global TXT_ALLOWED_FILES  # noqa: PLW0603
    global DISALLOWED_EXTENSIONS  # noqa: PLW0603
    global DISALLOWED_JSON  # noqa: PLW0603
    global JSON_ALLOWED_FILES  # noqa: PLW0603
    global JSON_ALLOWED_PREFIXES  # noqa: PLW0603
    global EXT_ALLOWLIST  # noqa: PLW0603

    root_table = payload['root']
    ROOT_ALLOWED_FILES = _as_string_set(root_table['allowed_files'], normalize_paths=True)

    yaml_table = payload['yaml']
    YAML_PREFIXES = _as_string_set(yaml_table['prefixes'])

    xml_table = payload['xml']
    XML_PREFIXES = _as_string_set(xml_table['prefixes'])

    ini_table = payload['ini']
    INI_PREFIXES = _as_string_set(ini_table['prefixes'])

    tool_table = payload['tool']
    TOOL_PREFIXES = _as_string_set(tool_table['prefixes'])

    runtime_table = payload['runtime']
    LOG_PREFIXES = _as_string_set(runtime_table['log_prefixes'])
    JSONL_PREFIXES = _as_string_set(runtime_table['jsonl_prefixes'])

    txt_table = payload['txt']
    TXT_PREFIXES = _as_string_set(txt_table['prefixes'])
    TXT_ALLOWED_FILES = _as_string_set(txt_table['allowed_files'], normalize_paths=True)

    extensions_table = payload['extensions']
    DISALLOWED_EXTENSIONS = _as_string_set(extensions_table['disallowed'])

    json_table = payload['json']
    JSON_ALLOWED_FILES = _as_string_set(json_table['allowed_files'], normalize_paths=True)
    JSON_ALLOWED_PREFIXES = _as_string_set(json_table['allowed_prefixes'])
    DISALLOWED_JSON = _parse_disallowed_json(json_table['disallowed'])

    parsed_extensions = _parse_extension_allowlist(payload['extension_allowlist'])
    EXT_ALLOWLIST = {ext: set(prefixes) for ext, prefixes in parsed_extensions.items()}


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=FORMAT_SELECTION_POLICY_ENV,
    default_rel=FORMAT_SELECTION_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
