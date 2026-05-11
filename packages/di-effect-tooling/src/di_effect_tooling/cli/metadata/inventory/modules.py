"""CLI inventory module-backed surface helpers.

Responsibility: Describe explicit non-command-plane public CLI roots.
Usage: Import from CLI inventory builders, cache fingerprints, and focused tests.
Boundary: Module spec and path resolution only; script discovery lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import Optional

from di_effect_tooling.repo.paths.packages import package_src_paths
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)

# ============================================================================
# Types and Constants
# ============================================================================

_EXTRA_CLI_MODULES = (
    {
        'module': 'di_effect_cli.control_plane',
        'doc_module': 'di_effect_cli.control_plane.__main__',
        'command': f'{COMMAND_PLANE_PUBLIC_ENTRYPOINT} control-plane',
    },
)

# ============================================================================
# Public API
# ============================================================================


def iter_cli_module_specs() -> Iterable[Dict[str, str]]:
    """Yield package-backed CLI module specs exposed through the command plane."""
    return _EXTRA_CLI_MODULES


def iter_cli_module_paths(root: Path) -> Iterable[Path]:
    """Yield concrete source files for package-backed CLI modules."""
    seen = set()
    for spec in iter_cli_module_specs():
        doc_module = spec.get('doc_module') or spec.get('module', '')
        if not doc_module:
            continue
        path = resolve_cli_module_path(root, doc_module)
        if path is None or path in seen:
            continue
        seen.add(path)
        yield path


def resolve_cli_module_path(root: Path, module: str) -> Optional[Path]:
    """Resolve a dotted module path against repo package `src/` roots."""
    rel = Path(*module.split('.')).with_suffix('.py')
    for src in package_src_paths(root):
        candidate = src / rel
        if candidate.exists():
            return candidate
    return None
