"""Format selection policy helpers.

Responsibility: Share format policy rules across scripts and CLI helpers.
Usage: Import to validate format selection rules or emit guidance.
Boundary: Loads policy from TOML with safe fallbacks to built-in defaults.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Set

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text

# ============================================================================
# Exports
# ============================================================================

__all__ = [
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

_DEFAULT_ROOT_ALLOWED_FILES = {
    '.gitlab-ci.yml',
    '.pre-commit-config.yaml',
    '.readthedocs.yml',
    'tox.ini',
}

_DEFAULT_YAML_PREFIXES = {'.config/', '.github/', 'rules/', 'skills/', 'tools/'}
_DEFAULT_XML_PREFIXES = {'.config/'}
_DEFAULT_INI_PREFIXES = {'.config/'}
_DEFAULT_TOOL_PREFIXES = {'.ai/', '.config/', '.github/', 'tools/'}
_DEFAULT_LOG_PREFIXES = {'var/'}
_DEFAULT_JSONL_PREFIXES = {'var/'}
_DEFAULT_TXT_PREFIXES = {
    '.config/requirements/',
    'docs/ssot/',
    'packages/',
    'tests/snapshots/',
    'tools/',
    'var/',
}

_DEFAULT_TXT_ALLOWED_FILES = {
    'docs/ssot/.size_exemptions.txt',
}

_DEFAULT_DISALLOWED_JSON = {
    '.config/ci/test-impact-map.json': 'Use .config/ci/test-impact-map.toml instead.',
    'examples/governance_and_quality/data_map_health_overrides.sample.json': (
        'Use examples/governance_and_quality/data_map_health_overrides.sample.toml instead.'
    ),
}

_DEFAULT_JSON_ALLOWED_FILES = {
    '.ai/mcp/mcp.json',
    '.config/lint/markdown/mermaid.json',
    'packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.json',
    'resources/locks/format-compliance.baseline.json',
    'resources/locks/release.lock.json',
    'resources/locks/section-governance.baseline.json',
    'resources/packs/examples/manifest.json',
    'resources/registry/resources.json',
    'rules/lint/baselines/pydoclint-baseline.json',
    'rules/lint/baselines/vale-baseline.json',
    'rules/lint/module_layout.schema.json',
    'tests/allure_categories.json',
    'tools/likec4/package.json',
    'tools/likec4/package-lock.json',
    'tools/mcp/mcp.gitlab.shared.example.json',
    'tools/mcp/mcp.docs-memory.shared.example.json',
    'tools/mcp/mcp.docs.shared.example.json',
    'tools/mcp/mcp.memory-base.shared.example.json',
    'tools/mcp/mcp.memory.shared.example.json',
    'tools/mcp/mcp.skills.shared.example.json',
    'tools/mcp/mcp.data-platform.shared.example.json',
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.json',
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.shared.json',
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.docs.shared.json',
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory-base.shared.json',
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.memory.shared.json',
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.skills.shared.json',
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.gitlab.shared.json',
    'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.data-platform.shared.json',
}

_DEFAULT_JSON_ALLOWED_PREFIXES = {
    'resources/schema/',
    'rules/lint/',
    'tests/snapshots/',
    'tools/likec4/',
    'tools/monitoring/grafana/dashboards/',
}

_DEFAULT_EXT_ALLOWLIST: Dict[str, Set[str]] = {
    '.yaml': set(_DEFAULT_YAML_PREFIXES),
    '.yml': set(_DEFAULT_YAML_PREFIXES),
    '.xml': set(_DEFAULT_XML_PREFIXES),
    '.ini': set(_DEFAULT_INI_PREFIXES),
    '.cfg': set(_DEFAULT_INI_PREFIXES),
    '.txt': set(_DEFAULT_TXT_PREFIXES),
    '.log': set(_DEFAULT_LOG_PREFIXES),
    '.jsonl': set(_DEFAULT_JSONL_PREFIXES),
    '.json5': set(_DEFAULT_TOOL_PREFIXES),
    '.jsonc': set(_DEFAULT_TOOL_PREFIXES),
    '.hcl': set(_DEFAULT_TOOL_PREFIXES),
    '.cue': set(_DEFAULT_TOOL_PREFIXES),
    '.dhall': set(_DEFAULT_TOOL_PREFIXES),
    '.jsonnet': set(_DEFAULT_TOOL_PREFIXES),
    '.nickel': set(_DEFAULT_TOOL_PREFIXES),
    '.star': set(_DEFAULT_TOOL_PREFIXES),
    '.proto': set(_DEFAULT_TOOL_PREFIXES),
    '.avsc': set(_DEFAULT_TOOL_PREFIXES),
    '.avdl': set(_DEFAULT_TOOL_PREFIXES),
    '.fbs': set(_DEFAULT_TOOL_PREFIXES),
    '.capnp': set(_DEFAULT_TOOL_PREFIXES),
}

ROOT_ALLOWED_FILES = set(_DEFAULT_ROOT_ALLOWED_FILES)
YAML_PREFIXES = set(_DEFAULT_YAML_PREFIXES)
XML_PREFIXES = set(_DEFAULT_XML_PREFIXES)
INI_PREFIXES = set(_DEFAULT_INI_PREFIXES)
TOOL_PREFIXES = set(_DEFAULT_TOOL_PREFIXES)
LOG_PREFIXES = set(_DEFAULT_LOG_PREFIXES)
JSONL_PREFIXES = set(_DEFAULT_JSONL_PREFIXES)
TXT_PREFIXES = set(_DEFAULT_TXT_PREFIXES)
TXT_ALLOWED_FILES = set(_DEFAULT_TXT_ALLOWED_FILES)
DISALLOWED_JSON = dict(_DEFAULT_DISALLOWED_JSON)
JSON_ALLOWED_FILES = set(_DEFAULT_JSON_ALLOWED_FILES)
JSON_ALLOWED_PREFIXES = set(_DEFAULT_JSON_ALLOWED_PREFIXES)
EXT_ALLOWLIST: Dict[str, Set[str]] = {
    ext: set(prefixes) for ext, prefixes in _DEFAULT_EXT_ALLOWLIST.items()
}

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


def _normalize_rel_path(value: str) -> str:
    """Normalize a path token to POSIX relative form.

    Args:
        value (str): Raw path token.

    Returns:
        str: Normalized POSIX-style relative path token.
    """
    token = value.replace('\\', '/').strip()
    if token.startswith('./'):
        token = token[2:]
    return token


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
    """
    if not isinstance(raw, list):
        return set()
    values: Set[str] = set()
    for item in raw:
        if not isinstance(item, str):
            continue
        token = _normalize_rel_path(item) if normalize_paths else _normalize_prefix(item)
        if token:
            values.add(token)
    return values


def _resolve_default_policy_path() -> Path:
    """Resolve the default policy path by searching parents from CWD.

    Returns:
        Path: Resolved policy path candidate.
    """
    cwd = Path.cwd().resolve()
    for base in [cwd, *cwd.parents]:
        candidate = (base / FORMAT_SELECTION_POLICY_DEFAULT_PATH).resolve()
        if candidate.is_file():
            return candidate
    return (cwd / FORMAT_SELECTION_POLICY_DEFAULT_PATH).resolve()


def _resolve_policy_path() -> Path:
    """Resolve policy path from env override or repository default.

    Returns:
        Path: Resolved policy file path.
    """
    raw = os.environ.get(FORMAT_SELECTION_POLICY_ENV, '').strip()
    if not raw:
        return _resolve_default_policy_path()
    configured = Path(raw).expanduser()
    if configured.is_absolute():
        return configured.resolve()
    return (Path.cwd().resolve() / configured).resolve()


def _load_payload(path: Path) -> Optional[dict]:
    """Load a TOML payload from disk.

    Args:
        path (Path): Candidate policy file path.

    Returns:
        Optional[dict]: Parsed payload when valid, otherwise ``None``.
    """
    if not path.is_file():
        return None
    try:
        content = read_text(path, encoding='utf-8-sig')
        payload = tomllib.loads(content)
    except Exception:  # noqa: BLE001 - keep defaults on invalid policy files
        return None
    return payload if isinstance(payload, dict) else None


def _parse_disallowed_json(table: object) -> Dict[str, str]:
    """Parse the ``[json.disallowed]`` mapping.

    Args:
        table (object): Raw table payload.

    Returns:
        Dict[str, str]: Normalized path-to-reason mapping.
    """
    if not isinstance(table, dict):
        return {}
    parsed: Dict[str, str] = {}
    for raw_path, raw_reason in table.items():
        if not isinstance(raw_path, str) or not isinstance(raw_reason, str):
            continue
        path = _normalize_rel_path(raw_path)
        reason = raw_reason.strip()
        if path and reason:
            parsed[path] = reason
    return parsed


def _parse_extension_allowlist(table: object) -> Dict[str, Set[str]]:
    """Parse the ``[extension_allowlist]`` mapping.

    Args:
        table (object): Raw allowlist payload.

    Returns:
        Dict[str, Set[str]]: Normalized extension-to-prefix mapping.
    """
    if not isinstance(table, dict):
        return {}
    parsed: Dict[str, Set[str]] = {}
    for raw_ext, raw_prefixes in table.items():
        if not isinstance(raw_ext, str):
            continue
        ext = raw_ext.strip().lower()
        if not ext:
            continue
        if not ext.startswith('.'):
            ext = '.' + ext
        parsed[ext] = _as_string_set(raw_prefixes)
    return parsed


def _build_extension_allowlist() -> Dict[str, Set[str]]:
    """Build extension allowlist from currently resolved prefix groups.

    Returns:
        Dict[str, Set[str]]: Extension allowlist derived from active prefix groups.
    """
    return {
        '.yaml': set(YAML_PREFIXES),
        '.yml': set(YAML_PREFIXES),
        '.xml': set(XML_PREFIXES),
        '.ini': set(INI_PREFIXES),
        '.cfg': set(INI_PREFIXES),
        '.txt': set(TXT_PREFIXES),
        '.log': set(LOG_PREFIXES),
        '.jsonl': set(JSONL_PREFIXES),
        '.json5': set(TOOL_PREFIXES),
        '.jsonc': set(TOOL_PREFIXES),
        '.hcl': set(TOOL_PREFIXES),
        '.cue': set(TOOL_PREFIXES),
        '.dhall': set(TOOL_PREFIXES),
        '.jsonnet': set(TOOL_PREFIXES),
        '.nickel': set(TOOL_PREFIXES),
        '.star': set(TOOL_PREFIXES),
        '.proto': set(TOOL_PREFIXES),
        '.avsc': set(TOOL_PREFIXES),
        '.avdl': set(TOOL_PREFIXES),
        '.fbs': set(TOOL_PREFIXES),
        '.capnp': set(TOOL_PREFIXES),
    }


def _apply_payload(payload: dict) -> None:  # noqa: C901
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
    global DISALLOWED_JSON  # noqa: PLW0603
    global JSON_ALLOWED_FILES  # noqa: PLW0603
    global JSON_ALLOWED_PREFIXES  # noqa: PLW0603
    global EXT_ALLOWLIST  # noqa: PLW0603

    root_table = payload.get('root')
    if isinstance(root_table, dict) and 'allowed_files' in root_table:
        ROOT_ALLOWED_FILES = _as_string_set(root_table.get('allowed_files'), normalize_paths=True)

    yaml_table = payload.get('yaml')
    if isinstance(yaml_table, dict) and 'prefixes' in yaml_table:
        YAML_PREFIXES = _as_string_set(yaml_table.get('prefixes'))

    xml_table = payload.get('xml')
    if isinstance(xml_table, dict) and 'prefixes' in xml_table:
        XML_PREFIXES = _as_string_set(xml_table.get('prefixes'))

    ini_table = payload.get('ini')
    if isinstance(ini_table, dict) and 'prefixes' in ini_table:
        INI_PREFIXES = _as_string_set(ini_table.get('prefixes'))

    tool_table = payload.get('tool')
    if isinstance(tool_table, dict) and 'prefixes' in tool_table:
        TOOL_PREFIXES = _as_string_set(tool_table.get('prefixes'))

    runtime_table = payload.get('runtime')
    if isinstance(runtime_table, dict) and 'log_prefixes' in runtime_table:
        LOG_PREFIXES = _as_string_set(runtime_table.get('log_prefixes'))
    if isinstance(runtime_table, dict) and 'jsonl_prefixes' in runtime_table:
        JSONL_PREFIXES = _as_string_set(runtime_table.get('jsonl_prefixes'))

    txt_table = payload.get('txt')
    if isinstance(txt_table, dict) and 'prefixes' in txt_table:
        TXT_PREFIXES = _as_string_set(txt_table.get('prefixes'))
    if isinstance(txt_table, dict) and 'allowed_files' in txt_table:
        TXT_ALLOWED_FILES = _as_string_set(txt_table.get('allowed_files'), normalize_paths=True)

    json_table = payload.get('json')
    if isinstance(json_table, dict) and 'allowed_files' in json_table:
        JSON_ALLOWED_FILES = _as_string_set(json_table.get('allowed_files'), normalize_paths=True)
    if isinstance(json_table, dict) and 'allowed_prefixes' in json_table:
        JSON_ALLOWED_PREFIXES = _as_string_set(json_table.get('allowed_prefixes'))
    if isinstance(json_table, dict) and 'disallowed' in json_table:
        DISALLOWED_JSON = _parse_disallowed_json(json_table.get('disallowed'))

    parsed_extensions = _parse_extension_allowlist(payload.get('extension_allowlist'))
    EXT_ALLOWLIST = (
        {ext: set(prefixes) for ext, prefixes in parsed_extensions.items()}
        if parsed_extensions
        else _build_extension_allowlist()
    )


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = _load_payload(_resolve_policy_path())
if _POLICY_PAYLOAD is not None:
    _apply_payload(_POLICY_PAYLOAD)
