#!/usr/bin/env python
"""Shared hook access to canonical repo env resolution helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from types import SimpleNamespace
from typing import Dict
from typing import Optional
from typing import Tuple
from typing import Union

# ============================================================================
# Config
# ============================================================================

_REPO_ROOT = Path(__file__).resolve().parent.parent
_TOOLING_SRC = _REPO_ROOT / 'packages' / 'di-effect-tooling' / 'src'
_STDLIB_SRC = _REPO_ROOT / 'packages' / 'di-effect-stdlib' / 'src'
_ENV_MODULE_PATH = _TOOLING_SRC / 'di_effect_tooling' / 'repo' / 'env.py'
_FALLBACKS = SimpleNamespace(
    TOOLS_ENV_LOCAL_REL='.config/env/tools/.env.tools.local',
    TOOLS_ENV_EXAMPLE_REL='.config/env/tools/.env.tools.example',
)

# ============================================================================
# Helpers
# ============================================================================


def _load_env_module() -> Union[ModuleType, SimpleNamespace]:
    """Load canonical repo env helpers by path with conservative fallbacks."""
    inserted: Tuple[str, ...] = tuple(
        str(path) for path in (_TOOLING_SRC, _STDLIB_SRC) if path.is_dir()
    )
    try:
        for path in reversed(inserted):
            if path not in sys.path:
                sys.path.insert(0, path)
        spec = importlib.util.spec_from_file_location(
            '_repo_env_helpers',
            _ENV_MODULE_PATH,
        )
        if spec is None or spec.loader is None:
            return _FALLBACKS
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    except (AttributeError, FileNotFoundError, ImportError, OSError, ValueError):
        return _FALLBACKS
    finally:
        for path in inserted:
            while path in sys.path:
                sys.path.remove(path)


def _fallback_load_env_file(path: Path) -> Dict[str, str]:
    """Parse one dotenv-like file without third-party dependencies."""
    values: Dict[str, str] = {}
    if not path.exists():
        return values
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        values[key.strip()] = value.strip()
    return values


def _fallback_resolve_tools_env_file(root: Path, env_file: Optional[str] = None) -> Optional[Path]:
    """Resolve the canonical tools env file with local-first fallback."""
    if env_file:
        candidate = Path(str(env_file)).expanduser()
        return candidate.resolve() if candidate.is_absolute() else (root / candidate).resolve()
    local = (root / TOOLS_ENV_LOCAL_RELATIVE).resolve()
    if local.exists():
        return local
    example = (root / TOOLS_ENV_EXAMPLE_RELATIVE).resolve()
    if example.exists():
        return example
    return None


_ENV_HELPERS = _load_env_module()

# ============================================================================
# Exports
# ============================================================================

TOOLS_ENV_LOCAL_RELATIVE = Path(
    str(getattr(_ENV_HELPERS, 'TOOLS_ENV_LOCAL_REL', _FALLBACKS.TOOLS_ENV_LOCAL_REL))
)
TOOLS_ENV_EXAMPLE_RELATIVE = Path(
    str(getattr(_ENV_HELPERS, 'TOOLS_ENV_EXAMPLE_REL', _FALLBACKS.TOOLS_ENV_EXAMPLE_REL))
)

load_env_file = getattr(_ENV_HELPERS, 'load_env_file', _fallback_load_env_file)
resolve_tools_env_file = getattr(
    _ENV_HELPERS,
    'resolve_tools_env_file',
    _fallback_resolve_tools_env_file,
)
