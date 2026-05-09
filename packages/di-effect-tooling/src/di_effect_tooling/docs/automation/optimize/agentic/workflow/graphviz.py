"""Graphviz executable resolution for agentic Mermaid workflows."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path
from pathlib import PosixPath
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.process.commands.discovery import find_executable

# ============================================================================
# Types and Constants
# ============================================================================

_COMMON_GRAPHVIZ_BIN_CANDIDATES = (
    Path('/opt/homebrew/bin'),
    Path('/usr/local/bin'),
    Path('/opt/local/bin'),
)

# ============================================================================
# Public API
# ============================================================================


def resolve_graphviz_bin_dir() -> Optional[Path]:
    """Resolve a Graphviz bin directory containing dot and unflatten."""
    override = _resolve_graphviz_bin_override(os.getenv('DI_EFFECT_GRAPHVIZ_BIN', ''))
    if override is not None:
        return override
    dot_from_path = find_executable('dot')
    unflatten_from_path = find_executable('unflatten')
    if dot_from_path and unflatten_from_path:
        return Path(dot_from_path).resolve().parent
    for candidate in _iter_graphviz_bin_candidates():
        resolved = _resolve_graphviz_bin_override(str(candidate))
        if resolved is not None:
            return resolved
    return None


def build_env_with_graphviz_bin(graphviz_bin: Path) -> Dict[str, str]:
    """Build environment with Graphviz bin prepended to PATH once."""
    env = dict(os.environ)
    current_path = env.get('PATH', '')
    parts = current_path.split(os.pathsep) if current_path else []
    graphviz_text = str(graphviz_bin)
    if graphviz_text not in parts:
        env['PATH'] = graphviz_text + (os.pathsep + current_path if current_path else '')
    return env


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_graphviz_bin_override(raw: str) -> Optional[Path]:
    token = str(raw or '').strip()
    if not token:
        return None
    resolved = _resolve_graphviz_bin_candidate(_path_from_text(token).expanduser())
    if resolved is not None:
        return resolved
    resolved_command = find_executable(token)
    if resolved_command:
        return _resolve_graphviz_bin_candidate(_path_from_text(resolved_command))
    return None


def _iter_graphviz_bin_candidates() -> List[Path]:
    candidates: List[Path] = []
    for env_key in ('ProgramW6432', 'PROGRAMFILES', 'ProgramFiles(x86)'):
        raw = str(os.environ.get(env_key) or '').strip()
        if raw:
            candidates.append(_path_from_text(raw) / 'Graphviz' / 'bin')
    candidates.extend(_COMMON_GRAPHVIZ_BIN_CANDIDATES)
    unique: List[Path] = []
    for candidate in candidates:
        if candidate not in unique:
            unique.append(candidate)
    return unique


def _path_from_text(raw: str) -> Path:
    if os.name == 'nt' and sys.platform != 'win32':
        return PosixPath(raw)
    try:
        return Path(raw)
    except NotImplementedError:
        return PosixPath(raw)


def _resolve_graphviz_bin_candidate(candidate: Path) -> Optional[Path]:
    if candidate.is_file():
        candidate = candidate.parent
    try:
        resolved = candidate.resolve()
    except OSError:
        return None
    if not resolved.is_dir():
        return None
    suffix = '.exe' if os.name == 'nt' else ''
    required = (resolved / f'dot{suffix}', resolved / f'unflatten{suffix}')
    if all(path.exists() and path.is_file() for path in required):
        return resolved
    return None
