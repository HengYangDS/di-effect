"""Task-worktree PyCharm launcher resolution.

Responsibility: resolve and launch a PyCharm executable for one task worktree.
Usage: import from post-create orchestration and focused launcher tests.
Boundary: launcher discovery and process start only; command-side workspace initialization lives elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_tooling.process.commands.discovery import find_executable
from di_effect_tooling.process.commands.execution.run import start_detached_command

# ============================================================================
# Types and Constants
# ============================================================================

PYCHARM_LAUNCHER_ENV_NAMES = (
    'DI_EFFECT_PYCHARM_LAUNCHER',
    'PYCHARM_LAUNCHER',
)
PYCHARM_LAUNCHER_CANDIDATES = (
    'pycharm64.exe',
    'pycharm.exe',
    'charm.exe',
    'idea64.exe',
    'idea.exe',
    'pycharm',
    'charm',
    'idea',
)

# ============================================================================
# Public API
# ============================================================================


def resolve_pycharm_launcher(raw_launcher: Optional[str]) -> str:
    """Return one runnable PyCharm launcher token or path."""
    explicit = _resolve_launcher_token(raw_launcher)
    if explicit:
        return explicit
    for env_name in PYCHARM_LAUNCHER_ENV_NAMES:
        resolved = _resolve_launcher_token(str(os.environ.get(env_name) or ''))
        if resolved:
            return resolved
    for candidate in PYCHARM_LAUNCHER_CANDIDATES:
        resolved = find_executable(candidate)
        if resolved:
            return resolved
    for candidate in _iter_windows_launcher_paths():
        if candidate.is_file():
            return str(candidate)
    raise RuntimeError(
        'Unable to resolve a PyCharm launcher. Pass --pycharm-launcher or set '
        'DI_EFFECT_PYCHARM_LAUNCHER/PYCHARM_LAUNCHER.'
    )


def launch_pycharm(*, launcher: str, worktree_root: Path) -> None:
    """Launch PyCharm for one task worktree."""
    resolved_launcher = _resolve_launcher_token(launcher)
    if resolved_launcher is None:
        raise RuntimeError('PyCharm launcher is required.')
    try:
        start_detached_command(
            [resolved_launcher, str(worktree_root)],
            cwd=worktree_root,
        )
    except OSError as exc:
        message = f'Failed to launch PyCharm from {resolved_launcher}: {exc!s}'
        raise RuntimeError(message) from exc


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_launcher_token(raw_launcher: Optional[str]) -> Optional[str]:
    token = str(raw_launcher or '').strip()
    if not token:
        return None
    candidate = Path(token).expanduser()
    if candidate.is_file():
        return str(candidate.resolve())
    resolved = find_executable(token)
    if resolved:
        return resolved
    message = f'Requested PyCharm launcher was not found: {token}'
    raise RuntimeError(message)


def _iter_windows_launcher_paths() -> Tuple[Path, ...]:
    if not sys.platform.startswith('win'):
        return ()
    patterns = (
        ('LOCALAPPDATA', 'Programs/PyCharm*/bin/pycharm64.exe'),
        ('LOCALAPPDATA', 'Programs/PyCharm*/bin/pycharm.exe'),
        ('ProgramFiles', 'JetBrains/PyCharm*/bin/pycharm64.exe'),
        ('ProgramFiles', 'JetBrains/PyCharm*/bin/pycharm.exe'),
        ('ProgramFiles(x86)', 'JetBrains/PyCharm*/bin/pycharm64.exe'),
        ('ProgramFiles(x86)', 'JetBrains/PyCharm*/bin/pycharm.exe'),
    )
    candidates = []
    for env_name, pattern in patterns:
        base = str(os.environ.get(env_name, '') or '').strip()
        if not base:
            continue
        candidates.extend(sorted(Path(base).glob(pattern), reverse=True))
    return tuple(candidates)
