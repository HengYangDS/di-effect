"""Loaded format-selection policy state.

Responsibility: load and validate canonical format-policy data from TOML into module state.
Usage: import policy constants from this module when a caller needs authoritative selection data.
Boundary: strict policy loading and parsing only; no path classification or selection decisions.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING

from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path
from di_effect_tooling.repo.runtime.policy.require_scalar import require_int
from di_effect_tooling.repo.runtime.policy.require_scalar import require_string
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    ROOT_ALLOWED_FILES: set[str]
    _YAML_PREFIXES: set[str]
    _XML_PREFIXES: set[str]
    _INI_PREFIXES: set[str]
    TOOL_PREFIXES: set[str]
    _LOG_PREFIXES: set[str]
    _JSONL_PREFIXES: set[str]
    TXT_PREFIXES: set[str]
    TXT_ALLOWED_FILES: set[str]
    DISALLOWED_FILES: dict[str, str]
    DISALLOWED_EXTENSIONS: set[str]
    DISALLOWED_JSON: dict[str, str]
    JSON_ALLOWED_FILES: set[str]
    JSON_ALLOWED_PREFIXES: set[str]
    EXT_ALLOWLIST: dict[str, set[str]]
    EVIDENCE_STORAGE_APPEND_ONLY_FORMAT: str
    EVIDENCE_STORAGE_LARGE_JSONL_BYTES: int
    EVIDENCE_STORAGE_TAIL_SAMPLE_ROWS: int
    EVIDENCE_STORAGE_TAIL_SAMPLE_BYTES: int
    EVIDENCE_STORAGE_PARSER_DEPENDENCY_POLICY: str
    EVIDENCE_STORAGE_PROJECTION_RULE: str
    EVIDENCE_STORAGE_ORJSON_GATE: tuple[str, ...]

# ============================================================================
# Types and Constants
# ============================================================================

_FORMAT_SELECTION_POLICY_ENV = 'DI_EFFECT_FORMAT_SELECTION_POLICY_PATH'
_FORMAT_SELECTION_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/format_selection.toml')
_FORMAT_SELECTION_POLICY_PATH = _FORMAT_SELECTION_POLICY_DEFAULT_PATH.as_posix()
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'ROOT_ALLOWED_FILES',
    '_YAML_PREFIXES',
    '_XML_PREFIXES',
    '_INI_PREFIXES',
    'TOOL_PREFIXES',
    '_LOG_PREFIXES',
    '_JSONL_PREFIXES',
    'TXT_PREFIXES',
    'TXT_ALLOWED_FILES',
    'DISALLOWED_FILES',
    'DISALLOWED_EXTENSIONS',
    'DISALLOWED_JSON',
    'JSON_ALLOWED_FILES',
    'JSON_ALLOWED_PREFIXES',
    'EXT_ALLOWLIST',
    'EVIDENCE_STORAGE_APPEND_ONLY_FORMAT',
    'EVIDENCE_STORAGE_LARGE_JSONL_BYTES',
    'EVIDENCE_STORAGE_TAIL_SAMPLE_ROWS',
    'EVIDENCE_STORAGE_TAIL_SAMPLE_BYTES',
    'EVIDENCE_STORAGE_PARSER_DEPENDENCY_POLICY',
    'EVIDENCE_STORAGE_PROJECTION_RULE',
    'EVIDENCE_STORAGE_ORJSON_GATE',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_prefix(value: str) -> str:
    return value.replace('\\', '/').strip()


def _as_string_set(raw: object, *, normalize_paths: bool = False) -> set[str]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values: set[str] = set()
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = normalize_rel_path(item) if normalize_paths else _normalize_prefix(item)
        if token:
            values.add(token)
    return values


def _parse_path_reason_table(table: object, *, label: str) -> dict[str, str]:
    if not isinstance(table, dict):
        raise TypeError(f'Expected dict, got {type(table).__name__}')
    parsed: dict[str, str] = {}
    for raw_path, raw_reason in table.items():
        if not isinstance(raw_path, str) or not isinstance(raw_reason, str):
            raise TypeError(f'{label} keys and values must be strings')
        path = normalize_rel_path(raw_path)
        reason = raw_reason.strip()
        if not path or not reason:
            raise ValueError(f'{label} entries must have non-empty path and reason')
        parsed[path] = reason
    return parsed


def _parse_extension_allowlist(table: object) -> dict[str, set[str]]:
    if not isinstance(table, dict):
        raise TypeError(f'Expected dict, got {type(table).__name__}')
    parsed: dict[str, set[str]] = {}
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


def _apply_payload(namespace: dict[str, object], payload: dict) -> None:
    root_table = payload['root']
    namespace['ROOT_ALLOWED_FILES'] = _as_string_set(
        root_table['allowed_files'],
        normalize_paths=True,
    )

    yaml_table = payload['yaml']
    namespace['_YAML_PREFIXES'] = _as_string_set(yaml_table['prefixes'])

    xml_table = payload['xml']
    namespace['_XML_PREFIXES'] = _as_string_set(xml_table['prefixes'])

    ini_table = payload['ini']
    namespace['_INI_PREFIXES'] = _as_string_set(ini_table['prefixes'])

    tool_table = payload['tool']
    namespace['TOOL_PREFIXES'] = _as_string_set(tool_table['prefixes'])

    runtime_table = payload['runtime']
    namespace['_LOG_PREFIXES'] = _as_string_set(runtime_table['log_prefixes'])
    namespace['_JSONL_PREFIXES'] = _as_string_set(runtime_table['jsonl_prefixes'])

    evidence_storage_table = payload['evidence_storage']
    namespace['EVIDENCE_STORAGE_APPEND_ONLY_FORMAT'] = require_string(
        evidence_storage_table.get('append_only_format'),
        field='evidence_storage.append_only_format',
    )
    namespace['EVIDENCE_STORAGE_LARGE_JSONL_BYTES'] = require_int(
        evidence_storage_table.get('large_jsonl_bytes'),
        field='evidence_storage.large_jsonl_bytes',
        minimum=1,
    )
    namespace['EVIDENCE_STORAGE_TAIL_SAMPLE_ROWS'] = require_int(
        evidence_storage_table.get('tail_sample_rows'),
        field='evidence_storage.tail_sample_rows',
        minimum=1,
    )
    namespace['EVIDENCE_STORAGE_TAIL_SAMPLE_BYTES'] = require_int(
        evidence_storage_table.get('tail_sample_bytes'),
        field='evidence_storage.tail_sample_bytes',
        minimum=1,
    )
    namespace['EVIDENCE_STORAGE_PARSER_DEPENDENCY_POLICY'] = require_string(
        evidence_storage_table.get('parser_dependency_policy'),
        field='evidence_storage.parser_dependency_policy',
    )
    namespace['EVIDENCE_STORAGE_PROJECTION_RULE'] = require_string(
        evidence_storage_table.get('projection_rule'),
        field='evidence_storage.projection_rule',
    )
    namespace['EVIDENCE_STORAGE_ORJSON_GATE'] = require_string_tuple(
        evidence_storage_table.get('orjson_gate'),
        field='evidence_storage.orjson_gate',
    )

    txt_table = payload['txt']
    namespace['TXT_PREFIXES'] = _as_string_set(txt_table['prefixes'])
    namespace['TXT_ALLOWED_FILES'] = _as_string_set(
        txt_table['allowed_files'],
        normalize_paths=True,
    )

    extensions_table = payload['extensions']
    namespace['DISALLOWED_EXTENSIONS'] = _as_string_set(extensions_table['disallowed'])

    files_table = payload['files']
    namespace['DISALLOWED_FILES'] = _parse_path_reason_table(
        files_table['disallowed'],
        label='files.disallowed',
    )

    json_table = payload['json']
    namespace['JSON_ALLOWED_FILES'] = _as_string_set(
        json_table['allowed_files'],
        normalize_paths=True,
    )
    namespace['JSON_ALLOWED_PREFIXES'] = _as_string_set(json_table['allowed_prefixes'])
    namespace['DISALLOWED_JSON'] = _parse_path_reason_table(
        json_table['disallowed'],
        label='json.disallowed',
    )

    ext_allowlist = _parse_extension_allowlist(payload['extension_allowlist'])
    namespace['EXT_ALLOWLIST'] = {ext: set(prefixes) for ext, prefixes in ext_allowlist.items()}


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=_FORMAT_SELECTION_POLICY_ENV,
    default_rel=_FORMAT_SELECTION_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
