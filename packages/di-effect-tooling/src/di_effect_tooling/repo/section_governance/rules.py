"""Rule models for section-governance tooling.

Responsibility: hold immutable rule/profile models shared by section-governance tooling.
Usage: imported by repo helpers and check scripts that evaluate section-governance policy.
Boundary: data-model definitions only; no filesystem access, process execution, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

import fnmatch
from typing import Optional
from typing import Tuple

from di_effect_compat.attrs import frozen

# ============================================================================
# Exports
# ============================================================================

__all__ = ['Profile', 'RuleSet']

# ============================================================================
# Public API
# ============================================================================


@frozen
class RuleSet:
    """Normalized common rules.

    Attributes:
        trim_trailing_whitespace (bool): Whether trailing whitespace must be removed.
        normalize_header_prefix_space (bool): Whether headers use a single comment-prefix space.
        forbid_blank_between_divider_and_header (bool): Whether blank lines after dividers are banned.
        forbid_blank_between_header_and_divider (bool): Whether blank lines before dividers are banned.
        normalize_final_newline (bool): Whether files end with one normalized trailing newline.
        enforce_consistent_divider_style (bool): Whether opener and closer dividers must match.
        min_divider_length (int): Minimum allowed divider width.
        allowed_divider_chars (Tuple[str, ...]): Divider characters allowed by policy.
    """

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
    """Profile-specific rules.

    Attributes:
        name (str): Stable profile name.
        patterns (Tuple[str, ...]): Glob patterns that select matching files.
        files (Tuple[str, ...]): Explicit repo-relative files assigned to the profile.
        divider_char (Optional[str]): Required divider character when the profile overrides it.
        divider_length (Optional[int]): Required divider length when the profile overrides it.
        min_section_blocks (int): Minimum number of section blocks required for matching files.
        required_sections (Tuple[str, ...]): Required section names for matching files.
        section_order (Tuple[str, ...]): Expected section ordering for matching files.
        bootstrap_sections (Tuple[str, ...]): Sections to insert when bootstrapping missing content.
    """

    name: str
    patterns: Tuple[str, ...]
    files: Tuple[str, ...]
    divider_char: Optional[str]
    divider_length: Optional[int]
    min_section_blocks: int
    required_sections: Tuple[str, ...]
    section_order: Tuple[str, ...]
    bootstrap_sections: Tuple[str, ...]

    def matches(self, rel_path: str) -> bool:
        """Return whether the profile applies to the relative path.

        Args:
            rel_path (str): Repository-relative file path to evaluate.

        Returns:
            bool: True when the path matches an explicit file or one profile glob.
        """
        if rel_path in self.files:
            return True
        return any(fnmatch.fnmatchcase(rel_path, pattern) for pattern in self.patterns)
