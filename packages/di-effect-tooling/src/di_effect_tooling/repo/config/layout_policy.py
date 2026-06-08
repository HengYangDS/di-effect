"""Config layout policy helpers.

Responsibility: Load repo config-layout policy from TOML.
Usage: Import policy constants in config layout checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast

from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_toml_policy_attributes
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    CONFIG_ALLOWED_DIRS: tuple[str, ...]
    CONFIG_ALLOWED_FILES: tuple[str, ...]
    LINT_ALLOWED_FILES: tuple[str, ...]
    LINT_ALLOWED_DIRS: tuple[str, ...]
    LINT_ALLOWED_SUBDIR_FILES: dict[str, tuple[str, ...]]
    LINT_REQUIRED_FILES: tuple[str, ...]
    LINT_FORBIDDEN_PATHS: tuple[str, ...]
    CI_ALLOWED_FILES: tuple[str, ...]
    CI_ALLOWED_DIRS: tuple[str, ...]
    CI_ALLOWED_SUBDIR_FILES: dict[str, tuple[str, ...]]
    CI_ALLOWED_SUBDIR_DIRS: dict[str, tuple[str, ...]]
    CI_REQUIRED_FILES: tuple[str, ...]
    CI_FORBIDDEN_PATHS: tuple[str, ...]
    AGENT_AUTOMATION_ALLOWED_SUFFIXES: tuple[str, ...]
    CONFIG_INI_SYNTAX_SUFFIXES: tuple[str, ...]
    CONFIG_INI_SYNTAX_SKIP_DIRS: tuple[str, ...]
    CONFIG_INI_SYNTAX_SKIP_PATHS: tuple[str, ...]
    TOOLING_REPO_DIR: Path
    TOOLING_REPO_REQUIRED_FILES: tuple[tuple[str, str], ...]

# ============================================================================
# Types and Constants
# ============================================================================

_CONFIG_LAYOUT_POLICY_ENV = 'DI_EFFECT_CONFIG_LAYOUT_POLICY_PATH'
_CONFIG_LAYOUT_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/config_layout.toml')
CONFIG_LAYOUT_POLICY_PATH = _CONFIG_LAYOUT_POLICY_DEFAULT_PATH.as_posix()
_LAZY_POLICY_ATTRIBUTE_NAMES = (
    'CONFIG_ALLOWED_DIRS',
    'CONFIG_ALLOWED_FILES',
    'LINT_ALLOWED_FILES',
    'LINT_ALLOWED_DIRS',
    'LINT_ALLOWED_SUBDIR_FILES',
    'LINT_REQUIRED_FILES',
    'LINT_FORBIDDEN_PATHS',
    'CI_ALLOWED_FILES',
    'CI_ALLOWED_DIRS',
    'CI_ALLOWED_SUBDIR_FILES',
    'CI_ALLOWED_SUBDIR_DIRS',
    'CI_REQUIRED_FILES',
    'CI_FORBIDDEN_PATHS',
    'AGENT_AUTOMATION_ALLOWED_SUFFIXES',
    'CONFIG_INI_SYNTAX_SUFFIXES',
    'CONFIG_INI_SYNTAX_SKIP_DIRS',
    'CONFIG_INI_SYNTAX_SKIP_PATHS',
    'TOOLING_REPO_DIR',
    'TOOLING_REPO_REQUIRED_FILES',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _parse_subdir_string_tuples(raw: object, *, field: str) -> dict[str, tuple[str, ...]]:
    if not isinstance(raw, dict):
        raise TypeError(f'Expected dict, got {type(raw).__name__}')
    parsed: dict[str, tuple[str, ...]] = {}
    raw_dict = cast('dict[str, object]', raw)
    for raw_name, raw_table in raw_dict.items():
        if not isinstance(raw_name, str) or not isinstance(raw_table, dict):
            raise TypeError('lint.subdirs entries must be table values with string keys')
        name = raw_name.strip()
        if not name:
            raise ValueError('lint.subdirs keys must be non-empty')
        raw_table_dict = cast('dict[str, object]', raw_table)
        raw_values = raw_table_dict.get(field, [])
        if raw_values == []:
            continue
        parsed[name] = require_string_tuple(
            raw_values,
            field=f'subdirs.{name}.{field}',
        )
    return parsed


def _parse_subdirs(raw: object) -> dict[str, tuple[str, ...]]:
    return _parse_subdir_string_tuples(raw, field='allowed_files')


def _parse_required_entries(raw: object) -> tuple[tuple[str, str], ...]:
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    parsed = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected list[dict], got {type(item).__name__}')
        item_dict = cast('dict[str, object]', item)
        raw_path = item_dict['path']
        raw_label = item_dict['label']
        if not isinstance(raw_path, str) or not isinstance(raw_label, str):
            raise TypeError('tooling_repo.required rows require path:str and label:str')
        path = normalize_rel_path(raw_path)
        label = raw_label.strip()
        if not path or not label:
            raise ValueError('tooling_repo.required path and label must be non-empty')
        parsed.append((path, label))
    return tuple(parsed)


def _apply_payload(namespace: dict[str, object], payload: dict) -> None:
    module_globals = namespace
    config_root = payload['config_root']
    module_globals['CONFIG_ALLOWED_DIRS'] = require_string_tuple(
        config_root['allowed_dirs'],
        field='config_root.allowed_dirs',
    )
    module_globals['CONFIG_ALLOWED_FILES'] = require_string_tuple(
        config_root['allowed_files'],
        field='config_root.allowed_files',
    )

    lint = payload['lint']
    module_globals['LINT_ALLOWED_FILES'] = require_string_tuple(
        lint['allowed_files'],
        field='lint.allowed_files',
    )
    module_globals['LINT_ALLOWED_DIRS'] = require_string_tuple(
        lint['allowed_dirs'],
        field='lint.allowed_dirs',
    )
    module_globals['LINT_REQUIRED_FILES'] = require_string_tuple(
        lint['required_files'],
        field='lint.required_files',
        normalize_paths=True,
    )
    module_globals['LINT_FORBIDDEN_PATHS'] = require_string_tuple(
        lint['forbidden_paths'],
        field='lint.forbidden_paths',
        normalize_paths=True,
    )
    module_globals['LINT_ALLOWED_SUBDIR_FILES'] = _parse_subdirs(lint['subdirs'])

    ci = payload.get('ci', {})
    if not isinstance(ci, dict):
        raise TypeError(f'Expected ci dict, got {type(ci).__name__}')
    module_globals['CI_ALLOWED_FILES'] = require_string_tuple(
        ci.get('allowed_files', []),
        field='ci.allowed_files',
    )
    module_globals['CI_ALLOWED_DIRS'] = require_string_tuple(
        ci.get('allowed_dirs', []),
        field='ci.allowed_dirs',
    )
    module_globals['CI_REQUIRED_FILES'] = require_string_tuple(
        ci.get('required_files', []),
        field='ci.required_files',
        normalize_paths=True,
    )
    module_globals['CI_FORBIDDEN_PATHS'] = require_string_tuple(
        ci.get('forbidden_paths', []),
        field='ci.forbidden_paths',
        normalize_paths=True,
    )
    ci_subdirs = ci.get('subdirs', {})
    module_globals['CI_ALLOWED_SUBDIR_FILES'] = _parse_subdir_string_tuples(
        ci_subdirs,
        field='allowed_files',
    )
    module_globals['CI_ALLOWED_SUBDIR_DIRS'] = _parse_subdir_string_tuples(
        ci_subdirs,
        field='allowed_dirs',
    )

    agent_automation = payload['agent_automation']
    module_globals['AGENT_AUTOMATION_ALLOWED_SUFFIXES'] = require_string_tuple(
        agent_automation['allowed_suffixes'],
        field='agent_automation.allowed_suffixes',
    )

    ini_syntax = payload['ini_syntax']
    module_globals['CONFIG_INI_SYNTAX_SUFFIXES'] = require_string_tuple(
        ini_syntax['suffixes'],
        field='ini_syntax.suffixes',
        lower=True,
    )
    module_globals['CONFIG_INI_SYNTAX_SKIP_DIRS'] = require_string_tuple(
        ini_syntax['skip_dirs'],
        field='ini_syntax.skip_dirs',
    )
    module_globals['CONFIG_INI_SYNTAX_SKIP_PATHS'] = require_string_tuple(
        ini_syntax['skip_paths'],
        field='ini_syntax.skip_paths',
        normalize_paths=True,
    )

    tooling_repo = payload['tooling_repo']
    raw_dir = tooling_repo['directory']
    if not isinstance(raw_dir, str):
        raise TypeError(f'Expected tooling_repo.directory str, got {type(raw_dir).__name__}')
    module_globals['TOOLING_REPO_DIR'] = Path(normalize_rel_path(raw_dir))
    module_globals['TOOLING_REPO_REQUIRED_FILES'] = _parse_required_entries(
        tooling_repo['required']
    )


# ============================================================================
# Module State
# ============================================================================

_BOUND_POLICY_VALUES = bind_lazy_toml_policy_attributes(
    globals(),
    names=_LAZY_POLICY_ATTRIBUTE_NAMES,
    env_key=_CONFIG_LAYOUT_POLICY_ENV,
    default_rel=_CONFIG_LAYOUT_POLICY_DEFAULT_PATH,
    apply_payload=_apply_payload,
)
