"""Command-plane argv resolution helpers.

Responsibility: resolve command-plane paths and specs from argv-like command vectors.
Usage: import from inventory, policy execution, and reprobe code that must interpret command argv.
Boundary: argv interpretation only; command construction and command execution live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.runtime.command_plane_registry.model.command_spec import (
    CommandPlaneCommandSpec,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    BOOTSTRAP_ROOT_MODULE,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import DOCTOR_ROOT_MODULE

from .lookup import resolve_command_plane_command_spec_for_module
from .lookup import resolve_command_plane_command_spec_prefix

# ============================================================================
# Types and Constants
# ============================================================================

_PYTHON_MODULE_COMMAND_MIN_LEN = 3
_COMMAND_PLANE_ROOT_MODULES = (DOCTOR_ROOT_MODULE, BOOTSTRAP_ROOT_MODULE)

# ============================================================================
# Public API
# ============================================================================


def normalized_command_argv(command: Sequence[object]) -> Tuple[str, ...]:
    """Return non-empty string tokens from one argv-like command payload."""
    return tuple(str(token or '').strip() for token in command if str(token or '').strip())


def command_plane_path_from_argv(command: Sequence[object]) -> Tuple[str, ...]:
    """Return command-plane path tokens delegated by one public/root command argv."""
    tokens = normalized_command_argv(command)
    if tokens[:1] == (COMMAND_PLANE_PUBLIC_ENTRYPOINT,):
        return tokens[1:]
    if (
        len(tokens) >= _PYTHON_MODULE_COMMAND_MIN_LEN
        and tokens[1] == '-m'
        and tokens[2] in _COMMAND_PLANE_ROOT_MODULES
    ):
        return tokens[3:]
    return ()


def resolve_command_plane_command_spec_from_argv(
    command: Sequence[object],
) -> Optional[CommandPlaneCommandSpec]:
    """Return the command-plane spec delegated by one argv vector, if any."""
    tokens = normalized_command_argv(command)
    path = command_plane_path_from_argv(tokens)
    if path:
        return resolve_command_plane_command_spec_prefix(path)
    if len(tokens) >= _PYTHON_MODULE_COMMAND_MIN_LEN and tokens[1] == '-m':
        return resolve_command_plane_command_spec_for_module(tokens[2])
    return None


def resolve_command_plane_path_and_args_from_argv(
    command: Sequence[object],
) -> Tuple[Tuple[str, ...], Tuple[str, ...]]:
    """Return the canonical command-plane path and trailing args for one argv vector."""
    tokens = normalized_command_argv(command)
    path = command_plane_path_from_argv(tokens)
    if path:
        spec = resolve_command_plane_command_spec_prefix(path)
        if spec is None:
            return (), ()
        path_start = 1 if tokens[:1] == (COMMAND_PLANE_PUBLIC_ENTRYPOINT,) else 3
        return spec.path, tokens[path_start + len(spec.path) :]
    if len(tokens) >= _PYTHON_MODULE_COMMAND_MIN_LEN and tokens[1] == '-m':
        spec = resolve_command_plane_command_spec_for_module(tokens[2])
        if spec is None:
            return (), ()
        return spec.path, tokens[3:]
    return (), ()
