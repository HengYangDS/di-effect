"""Command-plane projection helpers.

Responsibility: project canonical command-plane specs into display commands, module tokens, and
canonical source paths.
Usage: import from inventory, quality tooling, or reporting code that needs derived command-plane
views.
Boundary: pure derivation over tracked command-plane registry data and canonical path projections
only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.runtime.command_plane_registry.catalog import (
    iter_command_plane_command_specs,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    BOOTSTRAP_ROOT_MODULE,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import DOCTOR_ROOT_MODULE
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_module,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_prefix,
)
from di_effect_tooling.repo.runtime.surface_registry.module_paths import surface_source_module_token
from di_effect_tooling.repo.runtime.surface_registry.projection import (
    canonical_surface_module_source_path,
)

# ============================================================================
# Types and Constants
# ============================================================================

_PYTHON_MODULE_COMMAND_MIN_LEN = 3

# ============================================================================
# Public API
# ============================================================================


def command_plane_bound_modules() -> Tuple[str, ...]:
    """Return implementation modules absorbed by the public command plane."""
    return tuple(
        module for spec in iter_command_plane_command_specs() for module in spec.bound_modules
    )


def canonicalize_command_plane_tokens(command: Sequence[str]) -> List[str]:  # noqa: PLR0911
    """Render one internal command-plane invocation as the public ``di-effect`` command."""
    tokens = [str(token or '').strip() for token in command if str(token or '').strip()]
    if not tokens:
        return []
    if tokens[0] == COMMAND_PLANE_PUBLIC_ENTRYPOINT:
        return list(tokens)
    direct_source_command = _canonicalize_direct_python_source_command(tokens)
    if direct_source_command:
        return direct_source_command
    if len(tokens) < _PYTHON_MODULE_COMMAND_MIN_LEN or tokens[1] != '-m':
        return list(tokens)
    if tokens[2] == BOOTSTRAP_ROOT_MODULE:
        if tokens[3:4] == ['env']:
            return list(tokens)
        return _build_command_plane_display_command(tokens[3:])
    if tokens[2] == DOCTOR_ROOT_MODULE:
        spec = resolve_command_plane_command_spec_prefix(tokens[3:])
        if spec is not None:
            consumed = 3 + len(spec.path)
            return _build_command_plane_display_command(spec.path, *tokens[consumed:])
        return _build_command_plane_display_command(tokens[3:])
    spec = resolve_command_plane_command_spec_for_module(tokens[2])
    if spec is None:
        return list(tokens)
    return _build_command_plane_display_command(spec.path, *tokens[3:])


def resolve_command_plane_source_path(root: Path, module: str) -> Optional[Path]:
    """Resolve one absorbed command-plane module token to its canonical source path."""
    dotted = str(module or '').strip()
    if not dotted:
        return None
    spec = resolve_command_plane_command_spec_for_module(dotted)
    if spec is None:
        return None
    source_path = canonical_surface_module_source_path(dotted)
    if not source_path:
        source_path = canonical_surface_module_source_path(spec.module)
    if not source_path:
        return None
    return root / source_path


# ============================================================================
# Private Helpers
# ============================================================================


def _build_command_plane_display_command(
    path: Sequence[str],
    *args: str,
) -> List[str]:
    normalized = tuple(str(token or '').strip() for token in path if str(token or '').strip())
    if not normalized:
        return [COMMAND_PLANE_PUBLIC_ENTRYPOINT, *list(args)]
    return [COMMAND_PLANE_PUBLIC_ENTRYPOINT, *list(normalized), *list(args)]


def _canonicalize_direct_python_source_command(tokens: Sequence[str]) -> List[str]:
    if len(tokens) < 2 or not _is_python_executable_token(tokens[0]):  # noqa: PLR2004
        return []
    module_token = surface_source_module_token(tokens[1])
    if not module_token:
        return []
    spec = resolve_command_plane_command_spec_for_module(module_token)
    if spec is None:
        return []
    return _build_command_plane_display_command(spec.path, *tokens[2:])


def _is_python_executable_token(token: str) -> bool:
    name = Path(str(token or '').replace('\\', '/')).name.lower()
    return name.startswith('python')
