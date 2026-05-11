"""Rule models for section-governance tooling.

Responsibility: hold immutable rule/profile models shared by section-governance tooling.
Usage: imported by repo helpers and check scripts that evaluate section-governance policy.
Boundary: data-model definitions only; no filesystem access, process execution, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.section_governance.model.selectors import matches_path_selector

# ============================================================================
# Public API
# ============================================================================


@frozen
class RuleSet:
    """Normalized common rules."""

    trim_trailing_whitespace: bool
    normalize_header_prefix_space: bool
    forbid_blank_between_divider_and_header: bool
    forbid_blank_between_header_and_divider: bool
    normalize_final_newline: bool
    enforce_consistent_divider_style: bool
    min_divider_length: int
    allowed_divider_chars: Tuple[str, ...]


@frozen
class Profile:
    """Profile-specific rules."""

    name: str
    patterns: Tuple[str, ...] = ()
    files: Tuple[str, ...] = ()
    min_section_blocks: int = 0
    required_sections: Tuple[str, ...] = ()
    section_order: Tuple[str, ...] = ()
    bootstrap_sections: Tuple[str, ...] = ()
    route_exclusive: bool = False
    divider_char: Optional[str] = None
    divider_length: Optional[int] = None
    exclude_files: Tuple[str, ...] = ()
    exclude_patterns: Tuple[str, ...] = ()

    def matches(self, rel_path: str) -> bool:
        """Return whether the profile applies to the relative path."""
        return matches_path_selector(
            rel_path,
            self.files,
            self.patterns,
            exclude_files=self.exclude_files,
            exclude_patterns=self.exclude_patterns,
        )
