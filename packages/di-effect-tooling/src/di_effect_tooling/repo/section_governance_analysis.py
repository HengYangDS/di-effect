"""Section-governance analysis and normalization helpers.

Responsibility: analyze governed text files and normalize section blocks against policy.
Usage: imported by the section-governance CLI and focused unit tests.
Boundary: filesystem reads and optional writes for one target file only; no process execution or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Sequence
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.repo.section_governance_result_models import FileResult
from di_effect_tooling.repo.section_governance_rule_models import Profile
from di_effect_tooling.repo.section_governance_rule_models import RuleSet
from di_effect_tooling.repo.section_governance_structure import _expected_divider_style
from di_effect_tooling.repo.section_governance_structure import _extract_section_blocks
from di_effect_tooling.repo.section_governance_structure import _is_strict_closing
from di_effect_tooling.repo.section_governance_structure import _IssueRecord
from di_effect_tooling.repo.section_governance_structure import _normalized_header_line
from di_effect_tooling.repo.section_governance_structure import _parse_divider
from di_effect_tooling.repo.section_governance_structure import _parse_header_for_opening
from di_effect_tooling.repo.section_governance_structure import _render_divider_line
from di_effect_tooling.repo.section_governance_structure import _scan_section_structure
from di_effect_tooling.repo.section_governance_structure import _SectionBlock

# ============================================================================
# Exports
# ============================================================================

__all__ = ['analyze_file', 'collect_issues', 'normalize_lines']

# ============================================================================
# Public API
# ============================================================================


def collect_issues(lines: Sequence[str], rules: RuleSet, profile: Profile) -> List[str]:
    """Collect string-rendered issues for one in-memory file payload.

    Args:
        lines (Sequence[str]): File content split into lines.
        rules (RuleSet): Shared section-governance rules.
        profile (Profile): Profile applied to the file.

    Returns:
        List[str]: Human-readable issue strings for the file payload.
    """
    audit = _audit_lines(lines, rules, profile)
    return [issue._render() for issue in audit.issues]


def normalize_lines(
    lines: Sequence[str],
    rules: RuleSet,
    profile: Profile,
    *,
    init_missing_sections: bool = False,
) -> List[str]:
    """Normalize lines according to the section-governance policy.

    Args:
        lines (Sequence[str]): File content split into lines.
        rules (RuleSet): Shared section-governance rules.
        profile (Profile): Profile applied to the file.
        init_missing_sections (bool): Whether missing bootstrap sections may be inserted.

    Returns:
        List[str]: Normalized file lines after applying fix-up rules.
    """
    normalized = list(lines)
    if rules.trim_trailing_whitespace:
        normalized = [line.rstrip(' \t') for line in normalized]

    index = 0
    while index < len(normalized) - 3:
        opening = _parse_divider(normalized[index], rules)
        if opening is None:
            index += 1
            continue

        if (
            rules.forbid_blank_between_divider_and_header
            and normalized[index + 1].strip() == ''
            and _parse_header_for_opening(normalized[index + 2], opening, rules) is not None
            and _is_strict_closing(opening, _parse_divider(normalized[index + 3], rules))
        ):
            del normalized[index + 1]
            continue

        if (
            rules.forbid_blank_between_header_and_divider
            and _parse_header_for_opening(normalized[index + 1], opening, rules) is not None
            and normalized[index + 2].strip() == ''
            and _is_strict_closing(opening, _parse_divider(normalized[index + 3], rules))
        ):
            del normalized[index + 2]
            continue

        title = _parse_header_for_opening(normalized[index + 1], opening, rules)
        if (
            title is not None
            and rules.normalize_header_prefix_space
            and _is_strict_closing(opening, _parse_divider(normalized[index + 2], rules))
        ):
            normalized[index + 1] = _normalized_header_line(opening, title)
        index += 1

    blocks = _extract_section_blocks(normalized, rules)
    if init_missing_sections and not blocks and profile.bootstrap_sections:
        normalized = _inject_bootstrap_sections(normalized, rules, profile)
        blocks = _extract_section_blocks(normalized, rules)

    expected_style = _expected_divider_style(blocks, profile, rules)
    if expected_style is not None:
        expected_char, expected_length = expected_style
        for block in blocks:
            char = expected_char if expected_char is not None else block.opening.char
            length = expected_length if expected_length is not None else block.opening.length
            normalized[block.opening_index] = _render_divider_line(block.opening, char, length)
            normalized[block.closing_index] = _render_divider_line(block.closing, char, length)

    return normalized


def analyze_file(
    path: Path,
    rel_path: str,
    rules: RuleSet,
    profile: Profile,
    *,
    fix: bool,
    dry_run: bool = False,
    init_missing_sections: bool = False,
) -> FileResult:
    """Analyze one governed file and optionally apply fixes.

    Args:
        path (Path): Absolute file path to analyze.
        rel_path (str): Repository-relative file path used in reports.
        rules (RuleSet): Shared section-governance rules.
        profile (Profile): Profile applied to the file.
        fix (bool): Whether fixes may be written back to disk.
        dry_run (bool): Whether fixes should be reported without writing.
        init_missing_sections (bool): Whether missing bootstrap sections may be inserted.

    Returns:
        FileResult: Analysis result for the file, including issues and fix metadata.
    """
    try:
        content = read_text(path, encoding='utf-8-sig')
    except OSError as exc:
        return FileResult(
            path=rel_path,
            profile=profile.name,
            section_blocks=0,
            issues=('1: unable to read file ({0})'.format(exc),),
            issue_codes=('read_error',),
            updated=False,
        )

    lines = content.splitlines()
    if not fix:
        audit = _audit_lines(lines, rules, profile)
        return FileResult(
            path=rel_path,
            profile=profile.name,
            section_blocks=audit.section_blocks,
            issues=tuple(issue._render() for issue in audit.issues),
            issue_codes=tuple(issue.code for issue in audit.issues),
            updated=False,
            would_update=False,
        )

    normalized = normalize_lines(
        lines,
        rules,
        profile,
        init_missing_sections=init_missing_sections and fix,
    )
    updated = False
    would_update = False
    analyzed_lines = lines
    if normalized != lines:
        analyzed_lines = normalized
        if dry_run:
            would_update = True
        else:
            rendered = _render_text(normalized, content.endswith('\n'), rules)
            try:
                write_text(path, rendered, encoding='utf-8', newline='\n')
                updated = True
            except OSError as exc:
                return FileResult(
                    path=rel_path,
                    profile=profile.name,
                    section_blocks=len(_extract_section_blocks(lines, rules)),
                    issues=('1: unable to write file ({0})'.format(exc),),
                    issue_codes=('write_error',),
                    updated=False,
                )

    audit = _audit_lines(analyzed_lines, rules, profile)
    return FileResult(
        path=rel_path,
        profile=profile.name,
        section_blocks=audit.section_blocks,
        issues=tuple(issue._render() for issue in audit.issues),
        issue_codes=tuple(issue.code for issue in audit.issues),
        updated=updated,
        would_update=would_update,
    )


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _SectionAudit:
    """Normalized section-governance audit payload.

    Attributes:
        section_blocks (int): Number of strict section blocks found in the file.
        issues (Tuple[_IssueRecord, ...]): Deduplicated issue records for the file.
    """

    section_blocks: int
    issues: Tuple[_IssueRecord, ...]


def _collect_profile_issue_records(
    blocks: Sequence[_SectionBlock],
    profile: Profile,
) -> List[_IssueRecord]:
    """Collect profile-level section-governance issues.

    Args:
        blocks (Sequence[_SectionBlock]): Strict section blocks found in the file.
        profile (Profile): Applied file profile.

    Returns:
        List[_IssueRecord]: Profile-specific issue records.
    """
    issues: List[_IssueRecord] = []
    if profile.min_section_blocks > 0 and len(blocks) < profile.min_section_blocks:
        issues.append(
            _IssueRecord(
                line=1,
                code='min_section_blocks',
                message='expected at least {0} section block(s) for profile "{1}"'.format(
                    profile.min_section_blocks,
                    profile.name,
                ),
            )
        )

    title_to_line = {block.title.lower(): block.header_index + 1 for block in blocks}
    for required in profile.required_sections:
        if required.lower() not in title_to_line:
            issues.append(
                _IssueRecord(
                    line=1,
                    code='missing_required_section',
                    message='missing required section "{0}"'.format(required),
                )
            )

    if profile.section_order:
        order_index: Dict[str, int] = {
            title.lower(): idx for idx, title in enumerate(profile.section_order)
        }
        last_seen = -1
        for block in blocks:
            current = order_index.get(block.title.lower())
            if current is None:
                continue
            if current < last_seen:
                issues.append(
                    _IssueRecord(
                        line=block.header_index + 1,
                        code='section_order',
                        message='section "{0}" is out of configured order'.format(block.title),
                    )
                )
                break
            last_seen = current
    return issues


def _dedupe_issue_records(issues: Iterable[_IssueRecord]) -> Tuple[_IssueRecord, ...]:
    """Deduplicate issue records while preserving order.

    Args:
        issues (Iterable[_IssueRecord]): Issue records that may contain duplicates.

    Returns:
        Tuple[_IssueRecord, ...]: Deduplicated issue records in original order.
    """
    unique: List[_IssueRecord] = []
    seen = set()
    for issue in issues:
        key = (issue.line, issue.code, issue.message)
        if key in seen:
            continue
        seen.add(key)
        unique.append(issue)
    return tuple(unique)


def _audit_lines(lines: Sequence[str], rules: RuleSet, profile: Profile) -> _SectionAudit:
    """Collect normalized issues and section-block counts for one file.

    Args:
        lines (Sequence[str]): File content split into lines.
        rules (RuleSet): Shared section-governance rules.
        profile (Profile): Applied file profile.

    Returns:
        _SectionAudit: Deduplicated issue records and section-block count for the file.
    """
    issues: List[_IssueRecord] = []
    if rules.trim_trailing_whitespace:
        for index, line in enumerate(lines):
            if line != line.rstrip(' \t'):
                issues.append(
                    _IssueRecord(
                        line=index + 1,
                        code='trailing_whitespace',
                        message='trailing whitespace',
                    )
                )

    scan = _scan_section_structure(lines, rules)
    blocks = scan.blocks
    issues.extend(scan.issues)

    expected_style = _expected_divider_style(blocks, profile, rules)
    if expected_style is not None:
        expected_char, expected_length = expected_style
        for block in blocks:
            if expected_char is not None and block.opening.char != expected_char:
                issues.append(
                    _IssueRecord(
                        line=block.opening_index + 1,
                        code='divider_char',
                        message='divider char should be "{0}" in profile "{1}"'.format(
                            expected_char,
                            profile.name,
                        ),
                    )
                )
            if expected_length is not None and block.opening.length != expected_length:
                issues.append(
                    _IssueRecord(
                        line=block.opening_index + 1,
                        code='divider_length',
                        message='divider length should be {0} in profile "{1}"'.format(
                            expected_length,
                            profile.name,
                        ),
                    )
                )

    issues.extend(_collect_profile_issue_records(blocks, profile))
    return _SectionAudit(section_blocks=len(blocks), issues=_dedupe_issue_records(issues))


def _choose_comment_prefix(lines: Sequence[str]) -> str:
    """Choose one comment prefix for bootstrapped section blocks.

    Args:
        lines (Sequence[str]): File content split into lines.

    Returns:
        str: Preferred comment prefix for generated section blocks.
    """
    for line in lines:
        stripped = line.strip()
        if stripped.startswith('#'):
            return '#'
        if stripped.startswith(';'):
            return ';'
    return '#'


def _bootstrap_divider_char(profile: Profile, rules: RuleSet) -> str:
    """Return divider char for generated section blocks.

    Args:
        profile (Profile): Applied file profile.
        rules (RuleSet): Shared section-governance rules.

    Returns:
        str: Divider character for generated bootstrap sections.
    """
    if profile.divider_char:
        return profile.divider_char
    if rules.allowed_divider_chars:
        return rules.allowed_divider_chars[0]
    return '='


def _bootstrap_divider_length(profile: Profile, rules: RuleSet) -> int:
    """Return divider length for generated section blocks.

    Args:
        profile (Profile): Applied file profile.
        rules (RuleSet): Shared section-governance rules.

    Returns:
        int: Divider length for generated bootstrap sections.
    """
    if profile.divider_length is not None:
        return profile.divider_length
    return max(10, rules.min_divider_length)


def _inject_bootstrap_sections(
    lines: Sequence[str],
    rules: RuleSet,
    profile: Profile,
) -> List[str]:
    """Inject section blocks at file top when one profile provides bootstrap sections.

    Args:
        lines (Sequence[str]): Original file content split into lines.
        rules (RuleSet): Shared section-governance rules.
        profile (Profile): Applied file profile with bootstrap section names.

    Returns:
        List[str]: File lines with generated bootstrap sections prepended when needed.
    """
    if not profile.bootstrap_sections:
        return list(lines)
    prefix = _choose_comment_prefix(lines)
    divider = '{0} {1}'.format(
        prefix,
        _bootstrap_divider_char(profile, rules) * _bootstrap_divider_length(profile, rules),
    )
    generated: List[str] = []
    for index, title in enumerate(profile.bootstrap_sections):
        generated.extend([divider, '{0} {1}'.format(prefix, title), divider])
        if index + 1 < len(profile.bootstrap_sections):
            generated.append('')
    if any(line.strip() for line in lines):
        generated.append('')
        generated.extend(lines)
    return generated


def _render_text(lines: Sequence[str], had_final_newline: bool, rules: RuleSet) -> str:
    """Render normalized lines back into text.

    Args:
        lines (Sequence[str]): Normalized file lines.
        had_final_newline (bool): Whether the original file ended with a newline.
        rules (RuleSet): Shared section-governance rules.

    Returns:
        str: Rendered file text using LF newlines.
    """
    body = '\n'.join(lines)
    if not body:
        return '\n' if had_final_newline and rules.normalize_final_newline else body
    if rules.normalize_final_newline or had_final_newline:
        return body + '\n'
    return body
