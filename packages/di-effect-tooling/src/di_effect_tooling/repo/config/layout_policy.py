"""Config layout policy helpers.

Responsibility: Load repo config-layout policy from TOML.
Usage: Import policy constants in config layout checks.
Boundary: Parse policy file with strict validation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple

# ============================================================================
# Types and Constants
# ============================================================================

_CONFIG_LAYOUT_POLICY_ENV = 'DI_EFFECT_CONFIG_LAYOUT_POLICY_PATH'
_CONFIG_LAYOUT_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/config_layout.toml')
CONFIG_LAYOUT_POLICY_PATH = _CONFIG_LAYOUT_POLICY_DEFAULT_PATH.as_posix()
CONFIG_ALLOWED_DIRS: object
CONFIG_ALLOWED_FILES: object
LINT_ALLOWED_FILES: object
LINT_ALLOWED_DIRS: object
LINT_ALLOWED_SUBDIR_FILES: object
LINT_REQUIRED_FILES: object
LINT_FORBIDDEN_PATHS: object
AGENT_AUTOMATION_ALLOWED_SUFFIXES: object
CONFIG_INI_SYNTAX_SUFFIXES: Tuple[str, ...]
CONFIG_INI_SYNTAX_SKIP_DIRS: Tuple[str, ...]
CONFIG_INI_SYNTAX_SKIP_PATHS: Tuple[str, ...]
TOOLING_REPO_DIR: object
TOOLING_REPO_REQUIRED_FILES: object

# ============================================================================
# Private Helpers
# ============================================================================


def _parse_subdirs(raw: object) -> Dict[str, Tuple[str, ...]]:
    """Parse lint subdir allowed-file rules."""
    if not isinstance(raw, dict):
        raise TypeError(f'Expected dict, got {type(raw).__name__}')
    parsed: Dict[str, Tuple[str, ...]] = {}
    raw_dict = cast(Dict[str, object], raw)
    for raw_name, raw_table in raw_dict.items():
        if not isinstance(raw_name, str) or not isinstance(raw_table, dict):
            raise TypeError('lint.subdirs entries must be table values with string keys')
        name = raw_name.strip()
        if not name:
            raise ValueError('lint.subdirs keys must be non-empty')
        raw_table_dict = cast(Dict[str, object], raw_table)
        parsed[name] = require_string_tuple(
            raw_table_dict['allowed_files'],
            field=f'lint.subdirs.{name}.allowed_files',
        )
    return parsed


def _parse_required_entries(raw: object) -> Tuple[Tuple[str, str], ...]:
    """Parse tooling repo required entries from array-of-table rows."""
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    parsed = []
    for item in raw:
        if not isinstance(item, dict):
            raise TypeError(f'Expected list[dict], got {type(item).__name__}')
        item_dict = cast(Dict[str, object], item)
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


def _apply_payload(payload: dict) -> None:
    module_globals = globals()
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

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=_CONFIG_LAYOUT_POLICY_ENV,
    default_rel=_CONFIG_LAYOUT_POLICY_DEFAULT_PATH,
)
_POLICY_APPLY_RESULT = _apply_payload(_POLICY_PAYLOAD)
