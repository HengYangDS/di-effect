"""Config layout policy helpers.

Responsibility: Load repo config-layout policy from TOML with safe defaults.
Usage: Import policy constants in config layout checks.
Boundary: Parse policy file; no command execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_tooling.repo.policy_loader import load_toml_policy_default
from di_effect_tooling.repo.policy_loader import load_toml_policy_override
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AGENT_AUTOMATION_ALLOWED_SUFFIXES',
    'CONFIG_ALLOWED_DIRS',
    'CONFIG_ALLOWED_FILES',
    'CONFIG_LAYOUT_POLICY_DEFAULT_PATH',
    'CONFIG_LAYOUT_POLICY_ENV',
    'CONFIG_LAYOUT_POLICY_PATH',
    'LINT_ALLOWED_DIRS',
    'LINT_ALLOWED_FILES',
    'LINT_ALLOWED_SUBDIR_FILES',
    'LINT_BASELINE_PATTERN',
    'LINT_FORBIDDEN_PATHS',
    'LINT_REQUIRED_FILES',
    'TOOLING_REPO_DIR',
    'TOOLING_REPO_REQUIRED_FILES',
]

# ============================================================================
# Types and Constants
# ============================================================================

CONFIG_LAYOUT_POLICY_ENV = 'DI_EFFECT_CONFIG_LAYOUT_POLICY_PATH'
CONFIG_LAYOUT_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/config_layout.toml')
CONFIG_LAYOUT_POLICY_PATH = CONFIG_LAYOUT_POLICY_DEFAULT_PATH.as_posix()

_DEFAULT_CONFIG_ALLOWED_DIRS = ()
_DEFAULT_CONFIG_ALLOWED_FILES = ()

_DEFAULT_LINT_BASELINE_PATTERN = ''
_DEFAULT_LINT_ALLOWED_FILES = ()
_DEFAULT_LINT_ALLOWED_DIRS = ()
_DEFAULT_LINT_ALLOWED_SUBDIR_FILES: Dict[str, Tuple[str, ...]] = {}

_DEFAULT_LINT_REQUIRED_FILES = ()

_DEFAULT_LINT_FORBIDDEN_PATHS = ()

_DEFAULT_AGENT_AUTOMATION_ALLOWED_SUFFIXES = ()
_DEFAULT_TOOLING_REPO_DIR = Path('.')
_DEFAULT_TOOLING_REPO_REQUIRED_FILES = ()

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(
    raw: object,
    *,
    fallback: Sequence[str],
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    """Convert a raw list into a normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.
        fallback (Sequence[str]): Fallback values when parsing fails.
        normalize_paths (bool): When True, normalize values as relative paths.

    Returns:
        Tuple[str, ...]: Parsed tuple of normalized strings.
    """
    if not isinstance(raw, list):
        return tuple(fallback)
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values) if values else tuple(fallback)


def _parse_subdirs(raw: object) -> Dict[str, Tuple[str, ...]]:
    """Parse lint subdir allowed-file rules.

    Args:
        raw (object): Raw subdirectory payload.

    Returns:
        Dict[str, Tuple[str, ...]]: Allowed file map by lint subdirectory.
    """
    if not isinstance(raw, dict):
        return {}
    parsed: Dict[str, Tuple[str, ...]] = {}
    raw_dict = cast(Dict[str, object], raw)
    for raw_name, raw_table in raw_dict.items():
        if not isinstance(raw_name, str) or not isinstance(raw_table, dict):
            continue
        name = raw_name.strip()
        if not name:
            continue
        raw_table_dict = cast(Dict[str, object], raw_table)
        parsed[name] = _as_string_tuple(
            raw_table_dict.get('allowed_files'),
            fallback=_DEFAULT_LINT_ALLOWED_SUBDIR_FILES.get(name, ()),
        )
    return parsed


def _parse_required_entries(raw: object) -> Tuple[Tuple[str, str], ...]:
    """Parse tooling repo required entries from array-of-table rows.

    Args:
        raw (object): Raw required entry payload.

    Returns:
        Tuple[Tuple[str, str], ...]: Required (path, label) entries.
    """
    if not isinstance(raw, list):
        return tuple(_DEFAULT_TOOLING_REPO_REQUIRED_FILES)
    parsed = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        item_dict = cast(Dict[str, object], item)
        raw_path = item_dict.get('path')
        raw_label = item_dict.get('label')
        if not isinstance(raw_path, str) or not isinstance(raw_label, str):
            continue
        path = normalize_rel_path(raw_path)
        label = raw_label.strip()
        if path and label:
            parsed.append((path, label))
    return tuple(parsed) if parsed else tuple(_DEFAULT_TOOLING_REPO_REQUIRED_FILES)


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global CONFIG_ALLOWED_DIRS  # noqa: PLW0603
    global CONFIG_ALLOWED_FILES  # noqa: PLW0603
    global LINT_BASELINE_PATTERN  # noqa: PLW0603
    global LINT_ALLOWED_FILES  # noqa: PLW0603
    global LINT_ALLOWED_DIRS  # noqa: PLW0603
    global LINT_ALLOWED_SUBDIR_FILES  # noqa: PLW0603
    global LINT_REQUIRED_FILES  # noqa: PLW0603
    global LINT_FORBIDDEN_PATHS  # noqa: PLW0603
    global AGENT_AUTOMATION_ALLOWED_SUFFIXES  # noqa: PLW0603
    global TOOLING_REPO_DIR  # noqa: PLW0603
    global TOOLING_REPO_REQUIRED_FILES  # noqa: PLW0603

    config_root = payload.get('config_root')
    if isinstance(config_root, dict):
        CONFIG_ALLOWED_DIRS = _as_string_tuple(
            config_root.get('allowed_dirs'),
            fallback=_DEFAULT_CONFIG_ALLOWED_DIRS,
        )
        CONFIG_ALLOWED_FILES = _as_string_tuple(
            config_root.get('allowed_files'),
            fallback=_DEFAULT_CONFIG_ALLOWED_FILES,
        )

    lint = payload.get('lint')
    if isinstance(lint, dict):
        raw_baseline = lint.get('baseline_pattern')
        if isinstance(raw_baseline, str) and raw_baseline.strip():
            LINT_BASELINE_PATTERN = raw_baseline.strip()
        LINT_ALLOWED_FILES = _as_string_tuple(
            lint.get('allowed_files'),
            fallback=_DEFAULT_LINT_ALLOWED_FILES,
        )
        LINT_ALLOWED_DIRS = _as_string_tuple(
            lint.get('allowed_dirs'),
            fallback=_DEFAULT_LINT_ALLOWED_DIRS,
        )
        LINT_REQUIRED_FILES = _as_string_tuple(
            lint.get('required_files'),
            fallback=_DEFAULT_LINT_REQUIRED_FILES,
            normalize_paths=True,
        )
        LINT_FORBIDDEN_PATHS = _as_string_tuple(
            lint.get('forbidden_paths'),
            fallback=_DEFAULT_LINT_FORBIDDEN_PATHS,
            normalize_paths=True,
        )
        parsed_subdirs = _parse_subdirs(lint.get('subdirs'))
        if parsed_subdirs:
            LINT_ALLOWED_SUBDIR_FILES = parsed_subdirs

    agent_automation = payload.get('agent_automation')
    if isinstance(agent_automation, dict):
        AGENT_AUTOMATION_ALLOWED_SUFFIXES = _as_string_tuple(
            agent_automation.get('allowed_suffixes'),
            fallback=_DEFAULT_AGENT_AUTOMATION_ALLOWED_SUFFIXES,
        )

    tooling_repo = payload.get('tooling_repo')
    if isinstance(tooling_repo, dict):
        raw_dir = tooling_repo.get('directory')
        if isinstance(raw_dir, str) and raw_dir.strip():
            TOOLING_REPO_DIR = Path(normalize_rel_path(raw_dir))
        TOOLING_REPO_REQUIRED_FILES = _parse_required_entries(tooling_repo.get('required'))


# ============================================================================
# Module State
# ============================================================================

CONFIG_ALLOWED_DIRS = tuple(_DEFAULT_CONFIG_ALLOWED_DIRS)
CONFIG_ALLOWED_FILES = tuple(_DEFAULT_CONFIG_ALLOWED_FILES)
LINT_BASELINE_PATTERN = _DEFAULT_LINT_BASELINE_PATTERN
LINT_ALLOWED_FILES = tuple(_DEFAULT_LINT_ALLOWED_FILES)
LINT_ALLOWED_DIRS = tuple(_DEFAULT_LINT_ALLOWED_DIRS)
LINT_ALLOWED_SUBDIR_FILES = {
    key: tuple(values) for key, values in _DEFAULT_LINT_ALLOWED_SUBDIR_FILES.items()
}
LINT_REQUIRED_FILES = tuple(_DEFAULT_LINT_REQUIRED_FILES)
LINT_FORBIDDEN_PATHS = tuple(_DEFAULT_LINT_FORBIDDEN_PATHS)
AGENT_AUTOMATION_ALLOWED_SUFFIXES = tuple(_DEFAULT_AGENT_AUTOMATION_ALLOWED_SUFFIXES)
TOOLING_REPO_DIR = Path(_DEFAULT_TOOLING_REPO_DIR)
TOOLING_REPO_REQUIRED_FILES = tuple(_DEFAULT_TOOLING_REPO_REQUIRED_FILES)

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=CONFIG_LAYOUT_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_CONFIG_ALLOWED_DIRS = CONFIG_ALLOWED_DIRS
_DEFAULT_CONFIG_ALLOWED_FILES = CONFIG_ALLOWED_FILES
_DEFAULT_LINT_BASELINE_PATTERN = LINT_BASELINE_PATTERN
_DEFAULT_LINT_ALLOWED_FILES = LINT_ALLOWED_FILES
_DEFAULT_LINT_ALLOWED_DIRS = LINT_ALLOWED_DIRS
_DEFAULT_LINT_ALLOWED_SUBDIR_FILES = LINT_ALLOWED_SUBDIR_FILES
_DEFAULT_LINT_REQUIRED_FILES = LINT_REQUIRED_FILES
_DEFAULT_LINT_FORBIDDEN_PATHS = LINT_FORBIDDEN_PATHS
_DEFAULT_AGENT_AUTOMATION_ALLOWED_SUFFIXES = AGENT_AUTOMATION_ALLOWED_SUFFIXES
_DEFAULT_TOOLING_REPO_DIR = TOOLING_REPO_DIR
_DEFAULT_TOOLING_REPO_REQUIRED_FILES = TOOLING_REPO_REQUIRED_FILES

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=CONFIG_LAYOUT_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)
