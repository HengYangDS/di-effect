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

from di_effect_tooling.repo.env import load_env_file
from di_effect_tooling.work_tracking.env_contract import apply_youtrack_mcp_fallbacks

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'WORK_TRACKING_MCP_FALLBACK_OPTION_HELP',
    'build_work_tracking_env_cli_args',
    'build_work_tracking_env_file_cli_args',
    'load_work_tracking_env',
    'load_work_tracking_env_overlay',
    'temporary_env_overlay',
]

# ============================================================================
# Config
# ============================================================================

WORK_TRACKING_MCP_FALLBACK_OPTION_HELP = (
    'Fill missing DI_EFFECT_YOUTRACK_TOKEN/URL from '
    'YOUTRACK_MCP_AUTH_HEADER and YOUTRACK_MCP_URL.'
)

# ============================================================================
# Public API
# ============================================================================


def load_work_tracking_env_overlay(
    *,
    root: Path,
    env_file: str,
    no_env_file: bool,
    use_mcp_auth_token_fallback: bool = True,
    source_env: Optional[Mapping[str, str]] = None,
) -> Tuple[Dict[str, str], Dict[str, bool]]:
    """Load overlay-only env values and apply YouTrack MCP fallbacks."""
    overlay = _load_overlay_file(root=root, env_file=env_file, no_env_file=no_env_file)
    metadata = apply_youtrack_mcp_fallbacks(
        overlay,
        source_env=_string_env_map(source_env if source_env is not None else os.environ),
        use_token_fallback=bool(use_mcp_auth_token_fallback),
        use_url_fallback=bool(use_mcp_auth_token_fallback),
    )
    return overlay, metadata


def load_work_tracking_env(
    *,
    root: Path,
    env_file: str,
    no_env_file: bool,
    use_mcp_auth_token_fallback: bool = True,
    source_env: Optional[Mapping[str, str]] = None,
) -> Tuple[Dict[str, str], Dict[str, bool]]:
    """Load process env plus optional overlay and apply YouTrack MCP fallbacks."""
    env = _string_env_map(source_env if source_env is not None else os.environ)
    env.update(_load_overlay_file(root=root, env_file=env_file, no_env_file=no_env_file))
    metadata = apply_youtrack_mcp_fallbacks(
        env,
        use_token_fallback=bool(use_mcp_auth_token_fallback),
        use_url_fallback=bool(use_mcp_auth_token_fallback),
    )
    return env, metadata


def build_work_tracking_env_file_cli_args(*, env_file: str, no_env_file: bool) -> List[str]:
    """Build standard `--env-file/--no-env-file` flags for work-tracking scripts."""
    if bool(no_env_file):
        return ['--no-env-file']
    return ['--env-file', str(env_file)]


def build_work_tracking_env_cli_args(
    *,
    env_file: str,
    no_env_file: bool,
    use_mcp_auth_token_fallback: bool,
) -> List[str]:
    """Build standard env-related CLI flags for work-tracking scripts."""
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
    previous: Dict[str, Optional[str]] = {}
    for key, value in overlay.items():
        previous[str(key)] = os.environ.get(str(key))
        os.environ[str(key)] = str(value)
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


def _load_overlay_file(*, root: Path, env_file: str, no_env_file: bool) -> Dict[str, str]:
    """Load env file overlay into a normalized string mapping."""
    if bool(no_env_file):
        return {}
    env_path = _resolve_env_file_path(root=root, env_file=env_file)
    loaded = load_env_file(env_path)
    return _string_env_map(loaded)


def _resolve_env_file_path(*, root: Path, env_file: str) -> Path:
    """Resolve one work-tracking env file path against repo root when relative."""
    path = Path(str(env_file)).expanduser()
    if path.is_absolute():
        return path.resolve()
    return (root / path).resolve()


def _string_env_map(raw: Mapping[str, str]) -> Dict[str, str]:
    """Normalize one mapping to string keys and values."""
    env: Dict[str, str] = {}
    for key, value in raw.items():
        env[str(key)] = str(value)
    return env
