"""Section-governance single-file helpers.

Responsibility: analyze and normalize one governed text file against policy.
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

from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.io.text import read_text_lines
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.repo.section_governance.model.results import FileResult
from di_effect_tooling.repo.section_governance.model.rules import Profile
from di_effect_tooling.repo.section_governance.model.rules import RuleSet
from di_effect_tooling.repo.section_governance.runtime.structure import IssueRecord
from di_effect_tooling.repo.section_governance.runtime.structure import SectionBlock
from di_effect_tooling.repo.section_governance.runtime.structure import _expected_divider_style
from di_effect_tooling.repo.section_governance.runtime.structure import _extract_section_blocks
from di_effect_tooling.repo.section_governance.runtime.structure import _is_strict_closing
from di_effect_tooling.repo.section_governance.runtime.structure import _normalized_header_line
from di_effect_tooling.repo.section_governance.runtime.structure import _parse_divider
from di_effect_tooling.repo.section_governance.runtime.structure import _parse_header_for_opening
from di_effect_tooling.repo.section_governance.runtime.structure import _render_divider_line
from di_effect_tooling.repo.section_governance.runtime.structure import _scan_section_structure

# ============================================================================
# Public API
# ============================================================================


def collect_issues(lines: Sequence[str], rules: RuleSet, profile: Profile) -> List[str]:
    """Collect string-rendered issues for one in-memory file payload."""
    audit = _audit_lines(lines, rules, profile)
    return [issue.render() for issue in audit.issues]


def normalize_lines(
    lines: Sequence[str],
    rules: RuleSet,
    profile: Profile,
    *,
    init_missing_sections: bool = False,
) -> List[str]:
    """Normalize lines according to the section-governance policy."""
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
    """Analyze one governed file and optionally apply fixes."""
    try:
        content, lines = read_text_lines(path, encoding='utf-8')
    except OSError as exc:
        return FileResult(
            path=rel_path,
            profile=profile.name,
            section_blocks=0,
            issues=(f'1: unable to read file ({exc})',),
            issue_codes=('read_error',),
            updated=False,
        )

    if not fix:
        audit = _audit_lines(lines, rules, profile)
        return FileResult(
            path=rel_path,
            profile=profile.name,
            section_blocks=audit.section_blocks,
            issues=tuple(issue.render() for issue in audit.issues),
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
                write_text_path(path, rendered, encoding='utf-8')
                updated = True
            except OSError as exc:
                return FileResult(
                    path=rel_path,
                    profile=profile.name,
                    section_blocks=len(_extract_section_blocks(lines, rules)),
                    issues=(f'1: unable to write file ({exc})',),
                    issue_codes=('write_error',),
                    updated=False,
                )

    audit = _audit_lines(analyzed_lines, rules, profile)
    return FileResult(
        path=rel_path,
        profile=profile.name,
        section_blocks=audit.section_blocks,
        issues=tuple(issue.render() for issue in audit.issues),
        issue_codes=tuple(issue.code for issue in audit.issues),
        updated=updated,
        would_update=would_update,
    )


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _SectionAudit:
    """Normalized section-governance audit payload."""

    section_blocks: int
    issues: Tuple[IssueRecord, ...]


def _collect_profile_issue_records(
    blocks: Sequence[SectionBlock],
    profile: Profile,
) -> List[IssueRecord]:
    issues: List[IssueRecord] = []
    if profile.min_section_blocks > 0 and len(blocks) < profile.min_section_blocks:
        issues.append(
            IssueRecord(
                line=1,
                code='min_section_blocks',
                message=f'expected at least {profile.min_section_blocks} section block(s) for profile "{profile.name}"',
            )
        )

    title_to_line = {block.title.lower(): block.header_index + 1 for block in blocks}
    for required in profile.required_sections:
        if required.lower() not in title_to_line:
            issues.append(
                IssueRecord(
                    line=1,
                    code='missing_required_section',
                    message=f'missing required section "{required}"',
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
                    IssueRecord(
                        line=block.header_index + 1,
                        code='section_order',
                        message=f'section "{block.title}" is out of configured order',
                    )
                )
                break
            last_seen = current
    return issues


def _dedupe_issue_records(issues: Iterable[IssueRecord]) -> Tuple[IssueRecord, ...]:
    unique: List[IssueRecord] = []
    seen = set()
    for issue in issues:
        key = (issue.line, issue.code, issue.message)
        if key in seen:
            continue
        seen.add(key)
        unique.append(issue)
    return tuple(unique)


def _audit_lines(lines: Sequence[str], rules: RuleSet, profile: Profile) -> _SectionAudit:
    issues: List[IssueRecord] = []
    if rules.trim_trailing_whitespace:
        for index, line in enumerate(lines):
            if line != line.rstrip(' \t'):
                issues.append(
                    IssueRecord(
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
                    IssueRecord(
                        line=block.opening_index + 1,
                        code='divider_char',
                        message=f'divider char should be "{expected_char}" in profile "{profile.name}"',
                    )
                )
            if expected_length is not None and block.opening.length != expected_length:
                issues.append(
                    IssueRecord(
                        line=block.opening_index + 1,
                        code='divider_length',
                        message=f'divider length should be {expected_length} in profile "{profile.name}"',
                    )
                )

    issues.extend(_collect_profile_issue_records(blocks, profile))
    return _SectionAudit(section_blocks=len(blocks), issues=_dedupe_issue_records(issues))


def _choose_comment_prefix(lines: Sequence[str]) -> str:
    for line in lines:
        stripped = line.strip()
        if stripped.startswith('#'):
            return '#'
        if stripped.startswith(';'):
            return ';'
    return '#'


def _bootstrap_divider_char(profile: Profile, rules: RuleSet) -> str:
    if profile.divider_char:
        return profile.divider_char
    if rules.allowed_divider_chars:
        return rules.allowed_divider_chars[0]
    return '='


def _bootstrap_divider_length(profile: Profile, rules: RuleSet) -> int:
    if profile.divider_length is not None:
        return profile.divider_length
    return max(10, rules.min_divider_length)


def _inject_bootstrap_sections(
    lines: Sequence[str],
    rules: RuleSet,
    profile: Profile,
) -> List[str]:
    if not profile.bootstrap_sections:
        return list(lines)
    prefix = _choose_comment_prefix(lines)
    divider = f'{prefix} {_bootstrap_divider_char(profile, rules) * _bootstrap_divider_length(profile, rules)}'
    generated: List[str] = []
    for index, title in enumerate(profile.bootstrap_sections):
        generated.extend([divider, f'{prefix} {title}', divider])
        if index + 1 < len(profile.bootstrap_sections):
            generated.append('')
    if any(line.strip() for line in lines):
        generated.append('')
        generated.extend(lines)
    return generated


def _render_text(lines: Sequence[str], had_final_newline: bool, rules: RuleSet) -> str:
    body = '\n'.join(lines)
    if not body:
        return '\n' if had_final_newline and rules.normalize_final_newline else body
    if rules.normalize_final_newline or had_final_newline:
        return body + '\n'
    return body
