"""Package-boundary layout rendering helpers.

Responsibility: provide canonical package-boundary titles and text rendering.
Usage: import from module-layout scaffolds and package-boundary policy checks.
Boundary: package-boundary string semantics only; AST scans and target selection stay with callers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

VERBOSE_PACKAGE_BOUNDARY_DOCSTRING_LINES = (
    'Responsibility: declare this package namespace.',
    'Usage: import concrete child modules directly when behavior is needed.',
    'Boundary: package marker only; no forwarding imports or executable behavior.',
)

# ============================================================================
# Public API
# ============================================================================


def package_boundary_title(path: Path) -> str:
    """Return a human-readable package boundary title for one init path."""
    stem = path.parent.name if path.name == '__init__.py' else path.stem
    normalized = stem.strip('_-').replace('_', ' ').replace('-', ' ').strip()
    return (normalized or stem).title()


def render_package_boundary_text(title: str) -> str:
    """Render canonical declaration-only package boundary module text."""
    return f'"""{title} package boundary."""\n'


def package_boundary_docstring_is_verbose_template(value: str) -> bool:
    """Return whether one boundary docstring is the retired verbose template."""
    return all(line in value for line in VERBOSE_PACKAGE_BOUNDARY_DOCSTRING_LINES)
