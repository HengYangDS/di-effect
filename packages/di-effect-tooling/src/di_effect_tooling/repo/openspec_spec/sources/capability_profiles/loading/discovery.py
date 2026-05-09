"""OpenSpec capability-profile source discovery."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.constants import (
    OPENSPEC_CAPABILITY_PROFILE_FILENAME,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Public API
# ============================================================================


def live_capability_dirs(root: Optional[Path] = None) -> Tuple[Path, ...]:
    """Return live capability directories that publish a normative spec."""
    resolved_root = (root or repo_root()).resolve()
    specs_root = resolved_root / 'openspec' / 'specs'
    if not specs_root.is_dir():
        return ()
    directories: List[Path] = []
    for child in sorted(specs_root.iterdir()):
        if child.is_dir() and (child / 'spec.md').is_file():
            directories.append(child)
    return tuple(directories)


def capability_profile_path(capability_dir: Path) -> Path:
    """Return the canonical local profile path for one capability directory."""
    return capability_dir / OPENSPEC_CAPABILITY_PROFILE_FILENAME
