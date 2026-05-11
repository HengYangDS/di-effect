"""Shared bootstrap test support."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from tests._toml import write_toml_text_file

# ============================================================================
# Public API
# ============================================================================


def write_repo_markers(root: Path) -> None:
    """Create minimal repo markers for bootstrap tests."""
    (root / '.git').mkdir(parents=True, exist_ok=True)
    (root / 'packages').mkdir(parents=True, exist_ok=True)
    write_toml_text_file(root / 'pyproject.toml', '[project]\nname = "bootstrap-test"\n')


def write_package_topology(root: Path) -> None:
    """Create one package-topology policy with folded and kept packages."""
    write_toml_text_file(
        root / '.config' / 'tooling' / 'repo' / 'package_metadata.toml',
        """
[defaults]
canonical_package = "pkg-a"

[[package]]
name = "pkg-b"
track = "shared"
role = "kernel"
disposition = "keep"
reason = "first kept package"

[[package]]
name = "pkg-retired"
track = "shared"
role = "adapter"
disposition = "fold"
target = "pkg-a"
reason = "retired package"

[[package]]
name = "pkg-a"
track = "shared"
role = "foundation"
disposition = "keep"
reason = "second kept package"
""".strip()
        + '\n',
        ensure_parent=True,
    )
