"""Artifact comparison normalizers.

Responsibility: normalize generated artifact text before lifecycle comparison.
Usage: pass these functions to artifact projections that need tolerant text comparison.
Boundary: text normalization only; artifact sync orchestration lives in ``artifacts.sync``.
"""

# ============================================================================
# Public API
# ============================================================================


def normalize_stripped_artifact_text(content: str) -> str:
    """Normalize trailing whitespace and surrounding blank lines for artifact comparison."""
    return '\n'.join(line.rstrip() for line in content.splitlines()).strip() + '\n'


def normalize_nonblank_artifact_text(content: str) -> str:
    """Normalize artifact comparison by trimming lines and dropping blank lines."""
    lines = [line.rstrip() for line in content.splitlines() if line.rstrip()]
    return '\n'.join(lines).strip() + '\n' if lines else ''
