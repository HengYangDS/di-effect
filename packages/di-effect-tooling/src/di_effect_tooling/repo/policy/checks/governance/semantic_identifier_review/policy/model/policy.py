"""Semantic identifier review policy aggregate model."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen
from di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.policy.model.module import (
    SemanticIdentifierModuleReview,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.policy.model.structured_key import (
    SemanticIdentifierStructuredKeyReview,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.policy.model.symbol import (
    SemanticIdentifierSymbolReview,
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class SemanticIdentifierReviewPolicy:
    """One loaded semantic identifier review policy."""

    scan_python_roots: tuple[str, ...] = field(factory=tuple, converter=tuple)
    module_scan_python_roots: tuple[str, ...] = field(factory=tuple, converter=tuple)
    structured_key_exact_scan_python_roots: tuple[str, ...] = field(factory=tuple, converter=tuple)
    structured_key_scan_python_roots: tuple[str, ...] = field(factory=tuple, converter=tuple)
    symbol_scan_python_roots: tuple[str, ...] = field(factory=tuple, converter=tuple)
    skip_prefixes: tuple[str, ...] = field(factory=tuple, converter=tuple)
    skip_segments: tuple[str, ...] = field(factory=tuple, converter=tuple)
    module_tokens: tuple[str, ...] = field(factory=tuple, converter=tuple)
    module_max_name_length_python_roots: tuple[str, ...] = field(factory=tuple, converter=tuple)
    module_max_name_length: int = 0
    structured_key_exact_keys: tuple[str, ...] = field(factory=tuple, converter=tuple)
    structured_key_suffixes: tuple[str, ...] = field(factory=tuple, converter=tuple)
    symbol_tokens: tuple[str, ...] = field(factory=tuple, converter=tuple)
    symbol_max_name_length: int = 0
    module_entries: tuple[SemanticIdentifierModuleReview, ...] = field(
        factory=tuple, converter=tuple
    )
    structured_key_entries: tuple[SemanticIdentifierStructuredKeyReview, ...] = field(
        factory=tuple, converter=tuple
    )
    symbol_entries: tuple[SemanticIdentifierSymbolReview, ...] = field(
        factory=tuple, converter=tuple
    )

    @property
    def all_scan_python_roots(self) -> tuple[str, ...]:
        """Return every Python root participating in semantic identifier review."""
        return tuple(
            dict.fromkeys(
                self.scan_python_roots
                + self.module_scan_python_roots
                + self.module_max_name_length_python_roots
                + self.structured_key_exact_scan_python_roots
                + self.structured_key_scan_python_roots
                + self.symbol_scan_python_roots
            )
        )
