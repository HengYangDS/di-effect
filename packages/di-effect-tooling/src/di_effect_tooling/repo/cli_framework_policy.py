"""CLI framework policy helpers.

Responsibility: Load CLI framework scan defaults from policy TOML.
Usage: Import constants in CLI framework checks.
Boundary: Parse policy file with safe fallbacks.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_tooling.repo.layout import CLI_PACKAGE
from di_effect_tooling.repo.layout import PACKAGES_DIRNAME
from di_effect_tooling.repo.layout import SCRIPTS_DIRNAME
from di_effect_tooling.repo.layout import TOOLS_DIRNAME
from di_effect_tooling.repo.policy_loader import load_toml_policy_default
from di_effect_tooling.repo.policy_loader import load_toml_policy_override
from di_effect_tooling.repo.policy_loader import normalize_rel_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CLI_FRAMEWORK_DEFAULT_PATHS',
    'CLI_FRAMEWORK_EXCLUDED_DIRS',
    'CLI_FRAMEWORK_POLICY_DEFAULT_PATH',
    'CLI_FRAMEWORK_POLICY_ENV',
    'CLI_FRAMEWORK_POLICY_PATH',
]

# ============================================================================
# Types and Constants
# ============================================================================

CLI_FRAMEWORK_POLICY_ENV = 'DI_EFFECT_CLI_FRAMEWORK_POLICY_PATH'
CLI_FRAMEWORK_POLICY_DEFAULT_PATH = Path('.config/tooling/repo/cli_framework.toml')
CLI_FRAMEWORK_POLICY_PATH = CLI_FRAMEWORK_POLICY_DEFAULT_PATH.as_posix()

_DEFAULT_PATHS = ()
_DEFAULT_EXCLUDED_DIRS = ()

# ============================================================================
# Private Helpers
# ============================================================================


def _as_string_tuple(
    raw: object,
    *,
    fallback: Sequence[str],
    normalize_paths: bool = False,
) -> Tuple[str, ...]:
    """Convert a raw list into normalized tuple of strings.

    Args:
        raw (object): Raw list-like payload.
        fallback (Sequence[str]): Default tuple when parsing fails.
        normalize_paths (bool): Normalize entries as relative paths when True.

    Returns:
        Tuple[str, ...]: Normalized string tuple.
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


def _apply_payload(payload: dict) -> None:
    """Apply loaded policy payload to module globals.

    Args:
        payload (dict): Parsed policy payload.
    """
    global CLI_FRAMEWORK_DEFAULT_PATHS  # noqa: PLW0603
    global CLI_FRAMEWORK_EXCLUDED_DIRS  # noqa: PLW0603

    scan = payload.get('scan')
    if not isinstance(scan, dict):
        return
    CLI_FRAMEWORK_DEFAULT_PATHS = _as_string_tuple(
        scan.get('default_paths'),
        fallback=_DEFAULT_PATHS,
        normalize_paths=True,
    )
    CLI_FRAMEWORK_EXCLUDED_DIRS = _as_string_tuple(
        scan.get('excluded_dirs'),
        fallback=_DEFAULT_EXCLUDED_DIRS,
    )


# ============================================================================
# Module State
# ============================================================================

CLI_FRAMEWORK_DEFAULT_PATHS = tuple(_DEFAULT_PATHS)
CLI_FRAMEWORK_EXCLUDED_DIRS = tuple(_DEFAULT_EXCLUDED_DIRS)

_DEFAULT_POLICY_PAYLOAD = load_toml_policy_default(
    default_rel=CLI_FRAMEWORK_POLICY_DEFAULT_PATH,
)
if _DEFAULT_POLICY_PAYLOAD is not None:
    _apply_payload(_DEFAULT_POLICY_PAYLOAD)

_DEFAULT_PATHS = CLI_FRAMEWORK_DEFAULT_PATHS
_DEFAULT_EXCLUDED_DIRS = CLI_FRAMEWORK_EXCLUDED_DIRS

_OVERRIDE_POLICY_PAYLOAD = load_toml_policy_override(
    env_key=CLI_FRAMEWORK_POLICY_ENV,
)
if _OVERRIDE_POLICY_PAYLOAD is not None:
    _apply_payload(_OVERRIDE_POLICY_PAYLOAD)
