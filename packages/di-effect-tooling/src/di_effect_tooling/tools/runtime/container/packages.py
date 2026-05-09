"""Container package bootstrap helpers.

Responsibility: install optional container-local Python packages from declarative command plans.
Usage: call from package-owned tool container commands before provider CLIs need optional extras.
Boundary: Python package bootstrap only; provider lifecycle commands stay in stack-specific modules.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import shlex
import subprocess
import sys
from typing import Mapping
from typing import Sequence
from typing import Tuple

from di_effect_core.normalize.tokens.sequences.text import collect_text_tokens

# ============================================================================
# Public API
# ============================================================================


def ensure_python_packages(
    packages: Sequence[str],
    *,
    env: Mapping[str, str],
    required_modules: Sequence[str] = (),
) -> None:
    """Install packages when explicitly requested or required modules are missing."""
    _ = env
    requested = tuple(collect_text_tokens(packages))
    if not requested:
        return
    if required_modules and all(
        importlib.util.find_spec(name) is not None for name in required_modules
    ):
        return
    subprocess.check_call(  # noqa: S603 - declarative package tokens are controlled by repo env.
        [sys.executable, '-m', 'pip', 'install', '--no-cache-dir', *requested]
    )


def package_tokens_from_env(
    env: Mapping[str, str],
    key: str,
    *,
    defaults: Sequence[str] = (),
) -> Tuple[str, ...]:
    """Return normalized package tokens from defaults plus one env var."""
    raw = str(env.get(key, '') or '').strip()
    return tuple(collect_text_tokens((*defaults, *shlex.split(raw))))
