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

from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.env import load_env_file
from di_effect_tooling.repo.env import resolve_tools_env_cli_file
from di_effect_tooling.work_tracking.env_contract import YOUTRACK_MCP_ENV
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
    'normalize_work_tracking_env_file_cli_value',
    'temporary_env_overlay',
]

# ============================================================================
# Types and Constants
# ============================================================================

WORK_TRACKING_MCP_FALLBACK_OPTION_HELP = (
    'Fill missing DI_EFFECT_YOUTRACK_TOKEN/URL from YOUTRACK_MCP_AUTH_HEADER and YOUTRACK_MCP_URL.'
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
    """Load overlay-only env values and apply YouTrack MCP fallbacks.

    Args:
        root (Path): Repository root path.
        env_file (Optional[str]): Explicit env file path override.
        no_env_file (bool): Skip env file loading when True.
        use_mcp_auth_token_fallback (bool): Apply MCP auth token fallback.
        source_env (Optional[Mapping[str, str]]): Source environment mapping.

    Returns:
        Tuple[Dict[str, str], Dict[str, bool]]: Overlay mapping and fallback metadata.
    """
    overlay = _load_overlay_file(root=root, env_file=env_file, no_env_file=no_env_file)
    metadata = apply_youtrack_mcp_fallbacks(
        overlay,
        source_env=_fallback_source_env(source_env if source_env is not None else os.environ),
        use_token_fallback=bool(use_mcp_auth_token_fallback),
        use_url_fallback=bool(use_mcp_auth_token_fallback),
    )
    return overlay, metadata


def load_work_tracking_env(
    *,
    root: Path,
    env_file: Optional[str],
    no_env_file: bool,
    use_mcp_auth_token_fallback: bool = True,
    source_env: Optional[Mapping[str, str]] = None,
) -> Tuple[Dict[str, str], Dict[str, bool]]:
    """Load process env plus optional overlay and apply YouTrack MCP fallbacks.

    Args:
        root (Path): Repository root path.
        env_file (Optional[str]): Explicit env file path override.
        no_env_file (bool): Skip env file loading when True.
        use_mcp_auth_token_fallback (bool): Apply MCP auth token fallback.
        source_env (Optional[Mapping[str, str]]): Source environment mapping.

    Returns:
        Tuple[Dict[str, str], Dict[str, bool]]: Merged env mapping and fallback metadata.
    """
    env = _string_env_map(source_env if source_env is not None else os.environ)
    overlay = _load_overlay_file(root=root, env_file=env_file, no_env_file=no_env_file)
    if overlay:
        metadata = apply_youtrack_mcp_fallbacks(
            overlay,
            source_env=_fallback_source_env(env),
            use_token_fallback=bool(use_mcp_auth_token_fallback),
            use_url_fallback=bool(use_mcp_auth_token_fallback),
        )
        env.update(overlay)
        return env, metadata
    metadata = apply_youtrack_mcp_fallbacks(
        env,
        use_token_fallback=bool(use_mcp_auth_token_fallback),
        use_url_fallback=bool(use_mcp_auth_token_fallback),
    )
    return env, metadata


def normalize_work_tracking_env_file_cli_value(env_file: Optional[str]) -> str:
    """Normalize one CLI env-file value to the canonical work-tracking default.

    Args:
        env_file (Optional[str]): Raw CLI env-file value.

    Returns:
        str: Normalized env-file path.
    """
    value = str(env_file or '').strip()
    return value or TOOLS_ENV_LOCAL_REL


def build_work_tracking_env_file_cli_args(
    *, env_file: Optional[str], no_env_file: bool
) -> List[str]:
    """Build standard `--env-file/--no-env-file` flags for work-tracking scripts.

    Args:
        env_file (Optional[str]): Explicit env file path override.
        no_env_file (bool): Skip env file loading when True.

    Returns:
        List[str]: CLI argument list.
    """
    if bool(no_env_file):
        return ['--no-env-file']
    return ['--env-file', normalize_work_tracking_env_file_cli_value(env_file)]


def build_work_tracking_env_cli_args(
    *,
    env_file: Optional[str],
    no_env_file: bool,
    use_mcp_auth_token_fallback: bool,
) -> List[str]:
    """Build standard env-related CLI flags for work-tracking scripts.

    Args:
        env_file (Optional[str]): Explicit env file path override.
        no_env_file (bool): Skip env file loading when True.
        use_mcp_auth_token_fallback (bool): Include MCP auth token fallback flag.

    Returns:
        List[str]: CLI argument list.
    """
    args = build_work_tracking_env_file_cli_args(env_file=env_file, no_env_file=no_env_file)
    args.append(
        '--use-mcp-auth-token-fallback'
        if bool(use_mcp_auth_token_fallback)
        else '--no-mcp-auth-token-fallback'
    )
    return args


@contextmanager
def temporary_env_overlay(overlay: Mapping[str, str]) -> Iterator[None]:
    """Apply one env overlay for a scoped block and restore original values.

    Args:
        overlay (Mapping[str, str]): Environment variable overlay to apply.

    Yields:
        None: Context manager scope.
    """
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


def _load_overlay_file(*, root: Path, env_file: Optional[str], no_env_file: bool) -> Dict[str, str]:
    """Load env file overlay into a normalized string mapping.

    Args:
        root (Path): Repository root path.
        env_file (Optional[str]): Explicit env file path override.
        no_env_file (bool): Skip env file loading when True.

    Returns:
        Dict[str, str]: Loaded env overlay mapping.
    """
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
    """Normalize one mapping to string keys and values.

    Args:
        raw (Mapping[str, str]): Input mapping to normalize.

    Returns:
        Dict[str, str]: Normalized string mapping.
    """
    env: Dict[str, str] = {}
    for key, value in raw.items():
        env[str(key)] = str(value)
    return env


def _fallback_source_env(raw: Mapping[str, str]) -> Dict[str, str]:
    """Return only MCP source keys used for YouTrack fallback derivation.

    Args:
        raw (Mapping[str, str]): Input env mapping to filter.

    Returns:
        Dict[str, str]: MCP source env subset used for fallback derivation.
    """
    env = _string_env_map(raw)
    return {key: env[key] for key in YOUTRACK_MCP_ENV if key in env}
