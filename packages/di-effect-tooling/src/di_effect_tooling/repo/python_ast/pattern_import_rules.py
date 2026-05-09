"""Public import-oriented AST issue rule models.

Responsibility: Define reusable rule shapes for import findings and paired import-plus-attribute specs.
Usage: Import from `patterns` and policy collectors that build AST issue rule sequences.
Boundary: Data models only; no AST walking, resolution, or filesystem behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class ImportFromIssueRule:
    """One ``from ... import ...`` issue rule."""

    module: str
    symbol: str
    issue_label: str


@frozen
class ImportAttributeIssueSpec:
    """One import-plus-attribute issue family spec."""

    symbol: str
    import_issue_label: str
    attribute_issue_label: str
