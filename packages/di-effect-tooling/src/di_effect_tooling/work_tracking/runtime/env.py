"""Work-tracking runtime env overlay helpers.

Responsibility: Load repo-local env overlays and apply temporary process env state.
Usage: Import in work-tracking scripts that support `--env-file` and MCP fallback flags.
Boundary: Local filesystem and process env only; no network access.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Dict
from typing import Iterator
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.env.files import load_env_file
from di_effect_tooling.repo.env.paths import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.env.resolution import resolve_tools_env_cli_file

# ============================================================================
# Types and Constants
# ============================================================================

WORK_TRACKING_MCP_FALLBACK_OPTION_HELP = (
    'Reserved flag; work-tracking env overlay no longer derives provider values from MCP env.'
)

# ============================================================================
# Public API
# ============================================================================


def load_work_tracking_env_overlay(
    *,
    root: Path,
    env_file: Optional[str],
    no_env_file: bool,
    use_mcp_auth_token_fallback: bool = True,
    source_env: Optional[Mapping[str, str]] = None,
) -> Tuple[Dict[str, str], Dict[str, bool]]:
    """Load overlay-only env values."""
    del source_env
    del use_mcp_auth_token_fallback
    overlay = _load_overlay_file(root=root, env_file=env_file, no_env_file=no_env_file)
    return overlay, _fallback_metadata()


def load_work_tracking_env(
    *,
    root: Path,
    env_file: Optional[str],
    no_env_file: bool,
    use_mcp_auth_token_fallback: bool = True,
    source_env: Optional[Mapping[str, str]] = None,
) -> Tuple[Dict[str, str], Dict[str, bool]]:
    """Load process env plus optional overlay."""
    del use_mcp_auth_token_fallback
    env = _string_env_map(source_env if source_env is not None else os.environ)
    overlay = _load_overlay_file(root=root, env_file=env_file, no_env_file=no_env_file)
    if overlay:
        env.update(overlay)
    return env, _fallback_metadata()


def normalize_work_tracking_env_file_cli_value(env_file: Optional[str]) -> str:
    """Normalize one CLI env-file value to the canonical work-tracking default."""
    value = str(env_file or '').strip()
    return value or TOOLS_ENV_LOCAL_REL


def build_work_tracking_env_file_cli_args(
    *, env_file: Optional[str], no_env_file: bool
) -> List[str]:
    """Build standard `--env-file/--no-env-file` flags for work-tracking commands."""
    if bool(no_env_file):
        return ['--no-env-file']
    return ['--env-file', normalize_work_tracking_env_file_cli_value(env_file)]


def build_work_tracking_env_cli_args(
    *,
    env_file: Optional[str],
    no_env_file: bool,
    use_mcp_auth_token_fallback: bool,
) -> List[str]:
    """Build standard env-related CLI flags for work-tracking commands."""
    args = build_work_tracking_env_file_cli_args(env_file=env_file, no_env_file=no_env_file)
    args.append(
        '--use-mcp-auth-token-fallback'
        if bool(use_mcp_auth_token_fallback)
        else '--no-mcp-auth-token-fallback'
    )
    return args


@contextmanager
def temporary_env_overlay(overlay: Mapping[str, str]) -> Iterator[None]:
    """Apply one env overlay for a scoped block and restore original values."""
    previous = {}
    for key, value in overlay.items():
        normalized_key = str(key)
        previous[normalized_key] = os.environ.get(normalized_key)
        os.environ[normalized_key] = str(value)
    try:
        yield
    finally:
        for key, old_value in previous.items():
            if old_value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = old_value


# ============================================================================
# Private Helpers
# ============================================================================


def _load_overlay_file(*, root: Path, env_file: Optional[str], no_env_file: bool) -> Dict[str, str]:
    if bool(no_env_file):
        return {}
    env_path = resolve_tools_env_cli_file(
        root, normalize_work_tracking_env_file_cli_value(env_file)
    )
    if env_path is None:
        return {}
    loaded = load_env_file(env_path)
    return _string_env_map(loaded)


def _string_env_map(raw: Mapping[str, str]) -> Dict[str, str]:
    env = {}
    for key, value in raw.items():
        env[str(key)] = str(value)
    return env


def _fallback_metadata() -> Dict[str, bool]:
    return {
        'token_fallback_applied': False,
        'url_fallback_applied': False,
    }
