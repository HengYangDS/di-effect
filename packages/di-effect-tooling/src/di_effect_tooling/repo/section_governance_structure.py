"""Section-governance structural parsing helpers.

Responsibility: parse section frames, structural issues, and divider style from governed text.
Usage: imported by section-governance analysis helpers.
Boundary: pure in-memory parsing only; no filesystem, process, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.section_governance_rule_models import Profile
from di_effect_tooling.repo.section_governance_rule_models import RuleSet

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_Divider',
    '_IssueRecord',
    '_SectionBlock',
    '_SectionStructureScan',
    '_expected_divider_style',
    '_extract_section_blocks',
    '_is_strict_closing',
    '_normalized_header_line',
    '_parse_divider',
    '_parse_header_for_opening',
    '_render_divider_line',
    '_scan_section_structure',
]

# ============================================================================
# Types and Constants
# ============================================================================

_DIVIDER_RE = re.compile(r'^(?P<indent>\s*)(?P<prefix>[#;])\s*(?P<bars>[=-]{10,})\s*$')
_HEADER_RE = re.compile(
    r'^(?P<indent>\s*)(?P<prefix>[#;])(?P<space>\s*)(?P<title>.*?)(?P<trail>\s*)$'
)


@frozen
class _Divider:
    """Divider metadata.

    Attributes:
        indent (str): Leading indentation before the comment prefix.
        prefix (str): Comment prefix character that starts the divider.
        char (str): Divider fill character.
        length (int): Number of divider fill characters.
    """

    indent: str
    prefix: str
    char: str
    length: int


@frozen
class _SectionBlock:
    """Structured section block.

    Attributes:
        opening_index (int): Zero-based index of the opening divider.
        header_index (int): Zero-based index of the section header.
        closing_index (int): Zero-based index of the closing divider.
        title (str): Normalized section title.
        opening (_Divider): Opening divider metadata.
        closing (_Divider): Closing divider metadata.
    """

    opening_index: int
    header_index: int
    closing_index: int
    title: str
    opening: _Divider
    closing: _Divider


@frozen
class _IssueRecord:
    """Single normalized governance issue.

    Attributes:
        line (int): One-based line number reported for the issue.
        code (str): Stable rule code for the issue.
        message (str): Human-readable issue description.
    """

    line: int
    code: str
    message: str

    def _render(self) -> str:
        """Render one issue for output.

        Returns:
            str: Human-readable issue string for CLI output.
        """
        return '{0}: {1}'.format(self.line, self.message)


@frozen
class _SectionStructureScan:
    """Single-pass structural scan result.

    Attributes:
        blocks (Tuple[_SectionBlock, ...]): Strictly matched section blocks.
        issues (Tuple[_IssueRecord, ...]): Structural issues found during scanning.
    """

    blocks: Tuple[_SectionBlock, ...]
    issues: Tuple[_IssueRecord, ...]


# ============================================================================
# Public API
# ============================================================================


def _parse_divider(line: str, rules: RuleSet) -> Optional[_Divider]:
    """Parse divider metadata when one line matches policy.

    Args:
        line (str): Candidate source line.
        rules (RuleSet): Rule set that constrains divider syntax.

    Returns:
        Optional[_Divider]: Parsed divider metadata when the line matches policy.
    """
    match = _DIVIDER_RE.match(line)
    if match is None:
        return None
    bars = match.group('bars')
    if len(bars) < rules.min_divider_length:
        return None
    if len(set(bars)) != 1:
        return None
    char = bars[0]
    if char not in rules.allowed_divider_chars:
        return None
    return _Divider(
        indent=match.group('indent'),
        prefix=match.group('prefix'),
        char=char,
        length=len(bars),
    )


def _parse_header_for_opening(
    line: str,
    opening: _Divider,
    rules: RuleSet,
) -> Optional[str]:
    """Return normalized section title when the header matches the opening style.

    Args:
        line (str): Candidate header line.
        opening (_Divider): Opening divider that anchors the section frame.
        rules (RuleSet): Rule set that constrains header formatting.

    Returns:
        Optional[str]: Normalized section title when the header matches the opening style.
    """
    match = _HEADER_RE.match(line)
    if match is None:
        return None
    if match.group('indent') != opening.indent:
        return None
    if match.group('prefix') != opening.prefix:
        return None
    raw_title = match.group('title')
    if not raw_title:
        return None
    title = raw_title.strip()
    if not title:
        return None
    if set(title).issubset(set(rules.allowed_divider_chars)):
        return None
    return title


def _is_same_frame(opening: _Divider, closing: _Divider) -> bool:
    """Return whether opening and closing dividers share indentation and prefix.

    Args:
        opening (_Divider): Opening divider metadata.
        closing (_Divider): Closing divider metadata.

    Returns:
        bool: True when both dividers share indentation and prefix.
    """
    return opening.indent == closing.indent and opening.prefix == closing.prefix


def _is_strict_closing(opening: _Divider, closing: Optional[_Divider]) -> bool:
    """Return whether one closing divider matches the opening exactly.

    Args:
        opening (_Divider): Opening divider metadata.
        closing (Optional[_Divider]): Candidate closing divider metadata.

    Returns:
        bool: True when the closing divider fully matches the opening divider style.
    """
    return (
        closing is not None
        and _is_same_frame(opening, closing)
        and closing.char == opening.char
        and closing.length == opening.length
    )


def _scan_section_structure(lines: Sequence[str], rules: RuleSet) -> _SectionStructureScan:
    """Collect strict section blocks and structural issues in one pass.

    Args:
        lines (Sequence[str]): File content split into lines.
        rules (RuleSet): Rule set used to recognize governed section frames.

    Returns:
        _SectionStructureScan: Parsed blocks and structural issues for the file content.
    """
    blocks: List[_SectionBlock] = []
    issues: List[_IssueRecord] = []
    index = 0
    max_index = len(lines) - 3
    while index <= max_index:
        opening = _parse_divider(lines[index], rules)
        if opening is None:
            index += 1
            continue

        title = _parse_header_for_opening(lines[index + 1], opening, rules)
        closing = _parse_divider(lines[index + 2], rules)
        closing_after_blank = _closing_after_blank(lines, rules, index=index)

        if _has_blank_after_divider(
            lines, rules, opening, index=index, closing=closing_after_blank
        ):
            issues.append(
                _IssueRecord(
                    line=index + 2,
                    code='blank_after_divider',
                    message='blank line between divider and section header is not allowed',
                )
            )
        if _has_blank_before_divider(
            lines, rules, opening, title, index=index, closing=closing_after_blank
        ):
            issues.append(
                _IssueRecord(
                    line=index + 3,
                    code='blank_before_divider',
                    message='blank line between section header and divider is not allowed',
                )
            )
        if title is None:
            index += 1
            continue
        if _has_closing_divider_mismatch(opening, closing):
            issues.append(
                _IssueRecord(
                    line=index + 3,
                    code='closing_divider_mismatch',
                    message='closing divider must match opening divider style',
                )
            )
        if _has_header_spacing_issue(lines, rules, opening, title, index=index, closing=closing):
            issues.append(
                _IssueRecord(
                    line=index + 2,
                    code='header_prefix_space',
                    message='section header text must use single-space comment prefix',
                )
            )
        if closing is not None and _is_strict_closing(opening, closing):
            blocks.append(
                _SectionBlock(
                    opening_index=index,
                    header_index=index + 1,
                    closing_index=index + 2,
                    title=title,
                    opening=opening,
                    closing=closing,
                )
            )
            index += 3
            continue
        index += 1
    return _SectionStructureScan(blocks=tuple(blocks), issues=tuple(issues))


def _extract_section_blocks(lines: Sequence[str], rules: RuleSet) -> Tuple[_SectionBlock, ...]:
    """Extract strict section blocks from in-memory lines.

    Args:
        lines (Sequence[str]): File content split into lines.
        rules (RuleSet): Rule set used to recognize governed section frames.

    Returns:
        Tuple[_SectionBlock, ...]: Strictly matched governed section blocks.
    """
    return _scan_section_structure(lines, rules).blocks


def _normalized_header_line(opening: _Divider, title: str) -> str:
    """Render one normalized section header line.

    Args:
        opening (_Divider): Opening divider metadata for indentation and prefix.
        title (str): Normalized section title.

    Returns:
        str: Canonical section header line.
    """
    return '{0}{1} {2}'.format(opening.indent, opening.prefix, title)


def _render_divider_line(divider: _Divider, char: str, length: int) -> str:
    """Render one divider with the provided style.

    Args:
        divider (_Divider): Divider metadata that supplies indentation and prefix.
        char (str): Divider fill character to render.
        length (int): Number of fill characters to render.

    Returns:
        str: Rendered divider line.
    """
    return '{0}{1} {2}'.format(divider.indent, divider.prefix, char * length)


def _expected_divider_style(
    blocks: Sequence[_SectionBlock],
    profile: Profile,
    rules: RuleSet,
) -> Optional[Tuple[Optional[str], Optional[int]]]:
    """Return expected divider char and length for one file.

    Args:
        blocks (Sequence[_SectionBlock]): Strictly matched section blocks for the file.
        profile (Profile): File profile that may define explicit divider style.
        rules (RuleSet): Rule set that controls style inheritance.

    Returns:
        Optional[Tuple[Optional[str], Optional[int]]]: Expected divider character and length when
            one style can be determined.
    """
    expected_char = profile.divider_char
    expected_length = profile.divider_length
    if blocks and rules.enforce_consistent_divider_style:
        anchor = blocks[0].opening
        if expected_char is None:
            expected_char = anchor.char
        if expected_length is None:
            expected_length = anchor.length
    if expected_char is None and expected_length is None:
        return None
    return expected_char, expected_length


# ============================================================================
# Private Helpers
# ============================================================================


def _closing_after_blank(
    lines: Sequence[str],
    rules: RuleSet,
    *,
    index: int,
) -> Optional[_Divider]:
    """Return the closing divider after an optional blank separator.

    Args:
        lines (Sequence[str]): File content split into lines.
        rules (RuleSet): Rule set used to recognize governed section frames.
        index (int): Zero-based index of the opening divider candidate.

    Returns:
        Optional[_Divider]: Closing divider metadata when the blank-separated frame is valid.
    """
    if index + 3 >= len(lines):
        return None
    return _parse_divider(lines[index + 3], rules)


def _has_blank_after_divider(
    lines: Sequence[str],
    rules: RuleSet,
    opening: _Divider,
    *,
    index: int,
    closing: Optional[_Divider],
) -> bool:
    """Return whether a blank line appears between divider and header.

    Args:
        lines (Sequence[str]): File content split into lines.
        rules (RuleSet): Rule set that may forbid blank lines after dividers.
        opening (_Divider): Opening divider metadata.
        index (int): Zero-based index of the opening divider candidate.
        closing (Optional[_Divider]): Candidate closing divider after the blank separator.

    Returns:
        bool: True when the file contains a forbidden blank line after the divider.
    """
    return (
        rules.forbid_blank_between_divider_and_header
        and lines[index + 1].strip() == ''
        and _parse_header_for_opening(lines[index + 2], opening, rules) is not None
        and _is_strict_closing(opening, closing)
    )


def _has_blank_before_divider(
    lines: Sequence[str],
    rules: RuleSet,
    opening: _Divider,
    title: Optional[str],
    *,
    index: int,
    closing: Optional[_Divider],
) -> bool:
    """Return whether a blank line appears between header and divider.

    Args:
        lines (Sequence[str]): File content split into lines.
        rules (RuleSet): Rule set that may forbid blank lines before closing dividers.
        opening (_Divider): Opening divider metadata.
        title (Optional[str]): Parsed section title when the header is valid.
        index (int): Zero-based index of the opening divider candidate.
        closing (Optional[_Divider]): Candidate closing divider after the header.

    Returns:
        bool: True when the file contains a forbidden blank line before the divider.
    """
    return (
        rules.forbid_blank_between_header_and_divider
        and title is not None
        and lines[index + 2].strip() == ''
        and _is_strict_closing(opening, closing)
    )


def _has_closing_divider_mismatch(
    opening: _Divider,
    closing: Optional[_Divider],
) -> bool:
    """Return whether a closing divider matches the frame but not the full style.

    Args:
        opening (_Divider): Opening divider metadata.
        closing (Optional[_Divider]): Candidate closing divider metadata.

    Returns:
        bool: True when the closing divider shares the frame but not the full style.
    """
    return (
        closing is not None
        and _is_same_frame(opening, closing)
        and (closing.char != opening.char or closing.length != opening.length)
    )


def _has_header_spacing_issue(
    lines: Sequence[str],
    rules: RuleSet,
    opening: _Divider,
    title: str,
    *,
    index: int,
    closing: Optional[_Divider],
) -> bool:
    """Return whether a header uses non-canonical spacing.

    Args:
        lines (Sequence[str]): File content split into lines.
        rules (RuleSet): Rule set that may normalize header prefix spacing.
        opening (_Divider): Opening divider metadata.
        title (str): Normalized section title.
        index (int): Zero-based index of the opening divider candidate.
        closing (Optional[_Divider]): Candidate closing divider metadata.

    Returns:
        bool: True when the header line uses non-canonical spacing.
    """
    return (
        rules.normalize_header_prefix_space
        and _is_strict_closing(opening, closing)
        and lines[index + 1] != _normalized_header_line(opening, title)
    )
