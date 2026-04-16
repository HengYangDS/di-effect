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

from di_effect_tooling.repo.policy_loader import load_toml_policy_strict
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

CONFIG_ALLOWED_DIRS = None  # type: object
CONFIG_ALLOWED_FILES = None  # type: object
LINT_BASELINE_PATTERN = None  # type: object
LINT_ALLOWED_FILES = None  # type: object
LINT_ALLOWED_DIRS = None  # type: object
LINT_ALLOWED_SUBDIR_FILES = None  # type: object
LINT_REQUIRED_FILES = None  # type: object
LINT_FORBIDDEN_PATHS = None  # type: object
AGENT_AUTOMATION_ALLOWED_SUFFIXES = None  # type: object
TOOLING_REPO_DIR = None  # type: object
TOOLING_REPO_REQUIRED_FILES = None  # type: object

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(
    raw: object,
    *,
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    """Convert a raw list into a normalized tuple of strings.

    Args:
        raw (object): Candidate list payload.
        normalize_paths (bool): When True, normalize values as relative paths.

    Returns:
        Tuple[str, ...]: Parsed tuple of normalized strings.

    Raises:
        TypeError: If ``raw`` is not ``list[str]``.
    """
    if not isinstance(raw, list):
        raise TypeError(f'Expected list, got {type(raw).__name__}')
    values = []
    for item in raw:
        if not isinstance(item, str):
            raise TypeError(f'Expected list[str], got {type(item).__name__}')
        token = normalize_rel_path(item) if normalize_paths else item.strip()
        if token:
            values.append(token)
    return tuple(values)


def _parse_subdirs(raw: object) -> Dict[str, Tuple[str, ...]]:
    """Parse lint subdir allowed-file rules.

    Args:
        raw (object): Raw subdirectory payload.

    Returns:
        Dict[str, Tuple[str, ...]]: Allowed file map by lint subdirectory.

    Raises:
        TypeError: If subdir keys or values have invalid types.
        ValueError: If a subdir key is empty after normalization.
    """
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
        parsed[name] = _as_string_tuple(
            raw_table_dict['allowed_files'],
        )
    return parsed


def _parse_required_entries(raw: object) -> Tuple[Tuple[str, str], ...]:
    """Parse tooling repo required entries from array-of-table rows.

    Args:
        raw (object): Raw required entry payload.

    Returns:
        Tuple[Tuple[str, str], ...]: Required (path, label) entries.

    Raises:
        TypeError: If entries are not ``dict[str, str]`` rows.
        ValueError: If ``path`` or ``label`` is empty after normalization.
    """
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
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.

    Raises:
        TypeError: If required scalar fields are not strings.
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

    config_root = payload['config_root']
    CONFIG_ALLOWED_DIRS = _as_string_tuple(
        config_root['allowed_dirs'],
    )
    CONFIG_ALLOWED_FILES = _as_string_tuple(
        config_root['allowed_files'],
    )

    lint = payload['lint']
    raw_baseline = lint['baseline_pattern']
    if not isinstance(raw_baseline, str):
        raise TypeError(f'Expected lint.baseline_pattern str, got {type(raw_baseline).__name__}')
    LINT_BASELINE_PATTERN = raw_baseline.strip()
    LINT_ALLOWED_FILES = _as_string_tuple(
        lint['allowed_files'],
    )
    LINT_ALLOWED_DIRS = _as_string_tuple(
        lint['allowed_dirs'],
    )
    LINT_REQUIRED_FILES = _as_string_tuple(
        lint['required_files'],
        normalize_paths=True,
    )
    LINT_FORBIDDEN_PATHS = _as_string_tuple(
        lint['forbidden_paths'],
        normalize_paths=True,
    )
    LINT_ALLOWED_SUBDIR_FILES = _parse_subdirs(lint['subdirs'])

    agent_automation = payload['agent_automation']
    AGENT_AUTOMATION_ALLOWED_SUFFIXES = _as_string_tuple(
        agent_automation['allowed_suffixes'],
    )

    tooling_repo = payload['tooling_repo']
    raw_dir = tooling_repo['directory']
    if not isinstance(raw_dir, str):
        raise TypeError(f'Expected tooling_repo.directory str, got {type(raw_dir).__name__}')
    TOOLING_REPO_DIR = Path(normalize_rel_path(raw_dir))
    TOOLING_REPO_REQUIRED_FILES = _parse_required_entries(tooling_repo['required'])


# ============================================================================
# Module State
# ============================================================================

_POLICY_PAYLOAD = load_toml_policy_strict(
    env_key=CONFIG_LAYOUT_POLICY_ENV,
    default_rel=CONFIG_LAYOUT_POLICY_DEFAULT_PATH,
)
if True:
    _apply_payload(_POLICY_PAYLOAD)
