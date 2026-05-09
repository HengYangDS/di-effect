"""JetBrains host path discovery helpers.

Responsibility: Resolve JetBrains config and data roots across supported hosts.
Usage: Import from MCP/runtime or bootstrap flows that need host JetBrains paths.
Boundary: Path discovery only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Mapping
from typing import Tuple

# ============================================================================
# Types and Constants
# ============================================================================

JETBRAINS_CONFIG_HOME_ENV = 'JETBRAINS_CONFIG_HOME'
XDG_CONFIG_HOME_ENV = 'XDG_CONFIG_HOME'
XDG_DATA_HOME_ENV = 'XDG_DATA_HOME'

# ============================================================================
# Public API
# ============================================================================


def resolve_jetbrains_config_base(*, platform: str, env: Mapping[str, str], home: Path) -> Path:
    """Resolve the host-standard JetBrains config base directory."""
    explicit = str(env.get(JETBRAINS_CONFIG_HOME_ENV) or '').strip()
    if explicit:
        return Path(explicit).expanduser()
    if str(platform).startswith('win'):
        appdata = str(env.get('APPDATA') or '').strip()
        if appdata:
            return Path(appdata) / 'JetBrains'
        return home / 'AppData' / 'Roaming' / 'JetBrains'
    if str(platform) == 'darwin':
        return home / 'Library' / 'Application Support' / 'JetBrains'
    xdg_config_home = str(env.get(XDG_CONFIG_HOME_ENV) or '').strip()
    if xdg_config_home:
        return Path(xdg_config_home) / 'JetBrains'
    return home / '.config' / 'JetBrains'


def resolve_jetbrains_data_roots(*, env: Mapping[str, str], home: Path) -> Tuple[Path, ...]:
    """Return existing JetBrains data roots across supported host platforms."""
    candidates: List[Path] = []
    for env_key in ('LOCALAPPDATA', 'APPDATA', XDG_DATA_HOME_ENV):
        raw = str(env.get(env_key) or '').strip()
        if raw:
            _append_existing_path(candidates, Path(raw) / 'JetBrains')

    _append_existing_path(candidates, home / 'AppData' / 'Local' / 'JetBrains')
    _append_existing_path(candidates, home / 'AppData' / 'Roaming' / 'JetBrains')
    _append_existing_path(candidates, home / 'Library' / 'Application Support' / 'JetBrains')
    _append_existing_path(candidates, home / '.local' / 'share' / 'JetBrains')
    _append_existing_path(candidates, home / '.config' / 'JetBrains')
    return tuple(candidates)


# ============================================================================
# Private Helpers
# ============================================================================


def _append_existing_path(candidates: List[Path], path: Path) -> None:
    try:
        resolved = path.expanduser().resolve()
    except OSError:
        return
    if resolved.exists() and resolved not in candidates:
        candidates.append(resolved)
