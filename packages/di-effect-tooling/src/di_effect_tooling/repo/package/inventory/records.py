"""Package inventory record model.

Responsibility: define the tracked package metadata record shared across package inventory helpers.
Usage: import `PackageRecord` from repo-owned package inventory code and focused tests.
Boundary: model only; pyproject traversal and record loading live in `inventory.loading`.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class PackageRecord:
    """Tracked package metadata record."""

    name: str
    directory: Path
    pyproject_path: Path
    project: Dict[str, object]
    data: Dict[str, object]

    @property
    def module_name(self) -> str:
        """Return the importable module name for the package."""
        return self.name.replace('-', '_')

    @property
    def directory_name(self) -> str:
        """Return the package directory name."""
        return self.directory.name

    @property
    def src_path(self) -> Path:
        """Return the package src/ directory path."""
        return self.directory / 'src'

    @property
    def module_path(self) -> Path:
        """Return the package module root path."""
        return self.src_path / self.module_name
