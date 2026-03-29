"""Enforce section header governance across non-Markdown text files."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from itertools import zip_longest
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.section_governance_policy import SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH
from di_effect_tooling.repo.section_governance_policy import (
    SECTION_GOVERNANCE_EXCEPTIONS_DEFAULT_PATH,
)
from di_effect_tooling.repo.section_governance_policy import (
    SECTION_GOVERNANCE_TREND_BASELINE_DEFAULT_PATH,
)
from scripts.checks import section_governance_exceptions as exception_helpers
from scripts.checks import section_governance_policy as policy_helpers
from scripts.checks import section_governance_reporting as reporting_helpers

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_MARKDOWN_SUFFIXES = policy_helpers.DEFAULT_MARKDOWN_SUFFIXES
KNOWN_RULE_CODES = policy_helpers.KNOWN_RULE_CODES
REGRESSION_FIELDS = reporting_helpers.REGRESSION_FIELDS

RuleSet = policy_helpers.RuleSet
Profile = policy_helpers.Profile
Policy = policy_helpers.Policy
SectionException = policy_helpers.SectionException
_FALLBACK_PROFILE = policy_helpers._FALLBACK_PROFILE
datetime = policy_helpers.datetime
timezone = policy_helpers.timezone

_DIVIDER_RE = re.compile(r'^(?P<indent>\s*)(?P<prefix>[#;])\s*(?P<bars>[=-]{10,})\s*$')
_HEADER_RE = re.compile(
    r'^(?P<indent>\s*)(?P<prefix>[#;])(?P<space>\s*)(?P<title>.*?)(?P<trail>\s*)$'
)


@frozen
class _Divider:
    """Divider metadata."""

    indent: str
    prefix: str
    char: str
    length: int


@frozen
class _SectionBlock:
    """Structured section block."""

    opening_index: int
    header_index: int
    closing_index: int
    title: str
    opening: _Divider
    closing: _Divider


@frozen
class _IssueRecord:
    """Single normalized governance issue."""

    line: int
    code: str
    message: str

    def render(self) -> str:
        """Render issue for output."""
        return f'{self.line}: {self.message}'


@frozen
class _FileResult:
    """Per-file evaluation result."""

    path: str
    profile: str
    section_blocks: int
    issues: Tuple[str, ...]
    issue_codes: Tuple[str, ...] = ()
    updated: bool = False
    would_update: bool = False
    suppressed_issues: int = 0


# ============================================================================
# CLI
# ============================================================================


def _parse_args(argv: Sequence[str]) -> Tuple[SimpleNamespace, int]:
    """Parse CLI arguments."""
    tokens = [token for token in argv if token]
    args = SimpleNamespace(
        check=False,
        fix=False,
        changed_only=False,
        base=None,
        head=None,
        config=SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH,
        exceptions=SECTION_GOVERNANCE_EXCEPTIONS_DEFAULT_PATH,
        atlas_out=None,
        profile=[],
        warn_only=False,
        dry_run=False,
        init_missing_sections=False,
        trend_baseline=None,
        fail_on_regression=False,
        paths=[],
    )
    if any(token in {'-h', '--help'} for token in tokens):
        emit_line(
            'Usage: python -m scripts.checks.check_section_governance '
            '[--check|--fix] [--changed-only] [--base REF] [--head REF] '
            '[--config PATH] [--exceptions PATH] [--atlas-out PATH] [--profile NAME] '
            '[--warn-only] [--dry-run] [--init-missing-sections] '
            '[--trend-baseline PATH] [--fail-on-regression] [PATH ...]'
        )
        emit_line('Check/fix section-header governance for non-Markdown text files.')
        return args, 0

    unsupported: List[str] = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token == '--check':
            args.check = True
            index += 1
            continue
        if token == '--fix':
            args.fix = True
            index += 1
            continue
        if token == '--changed-only':
            args.changed_only = True
            index += 1
            continue
        if token == '--warn-only':
            args.warn_only = True
            index += 1
            continue
        if token == '--dry-run':
            args.dry_run = True
            index += 1
            continue
        if token == '--init-missing-sections':
            args.init_missing_sections = True
            index += 1
            continue
        if token == '--fail-on-regression':
            args.fail_on_regression = True
            index += 1
            continue
        if token in {
            '--base',
            '--head',
            '--config',
            '--exceptions',
            '--atlas-out',
            '--profile',
            '--trend-baseline',
        }:
            if index + 1 >= len(tokens):
                emit_check_error(
                    'Section governance',
                    reason='missing value for option: {0}'.format(token),
                )
                return args, 2
            value = tokens[index + 1]
            if token == '--base':
                args.base = value
            elif token == '--head':
                args.head = value
            elif token == '--config':
                args.config = value
            elif token == '--exceptions':
                args.exceptions = value
            elif token == '--atlas-out':
                args.atlas_out = value
            elif token == '--trend-baseline':
                args.trend_baseline = value
            else:
                args.profile.append(value)
            index += 2
            continue
        if token.startswith('-'):
            unsupported.append(token)
            index += 1
            continue
        args.paths.append(token)
        index += 1

    if unsupported:
        emit_check_error(
            'Section governance',
            reason='unsupported option(s): {0}'.format(' '.join(sorted(set(unsupported)))),
        )
        return args, 2
    return args, 0


# ============================================================================
# Helpers
# ============================================================================

_normalize_globs = policy_helpers._normalize_globs
_as_string_tuple = policy_helpers._as_string_tuple
_as_lower_string_tuple = policy_helpers._as_lower_string_tuple
_as_optional_char = policy_helpers._as_optional_char
_as_optional_int = policy_helpers._as_optional_int
_as_non_negative_int = policy_helpers._as_non_negative_int
_as_bool = policy_helpers._as_bool
_read_toml = policy_helpers._read_toml
_load_profiles = policy_helpers._load_profiles
_load_policy = policy_helpers._load_policy
_parse_iso_date = policy_helpers._parse_iso_date
_load_exceptions = policy_helpers._load_exceptions
_resolve_candidates = policy_helpers._resolve_candidates
_is_probably_text = policy_helpers._is_probably_text
_matches_any_glob = policy_helpers._matches_any_glob
_is_markdown = policy_helpers._is_markdown
_filter_targets = policy_helpers._filter_targets
_resolve_profile = policy_helpers._resolve_profile


def _parse_divider(line: str, rules: RuleSet) -> Optional[_Divider]:
    """Parse divider metadata if line matches policy."""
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


def _parse_header_for_opening(line: str, opening: _Divider, rules: RuleSet) -> Optional[str]:
    """Return stripped section title if line matches opening style."""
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
    """Return whether opening/closing dividers share indentation and prefix."""
    return opening.indent == closing.indent and opening.prefix == closing.prefix


def _is_matching_closing_divider(line: str, opening: _Divider, rules: RuleSet) -> bool:
    """Return whether line is a strict closing divider for opening."""
    closing = _parse_divider(line, rules)
    if closing is None:
        return False
    return _is_same_frame(opening, closing) and (
        closing.char == opening.char and closing.length == opening.length
    )


def _extract_section_blocks(lines: Sequence[str], rules: RuleSet) -> List[_SectionBlock]:
    """Extract strict section blocks from lines."""
    blocks: List[_SectionBlock] = []
    index = 0
    while index <= len(lines) - 3:
        opening = _parse_divider(lines[index], rules)
        if opening is None:
            index += 1
            continue
        title = _parse_header_for_opening(lines[index + 1], opening, rules)
        if title is None:
            index += 1
            continue
        closing = _parse_divider(lines[index + 2], rules)
        if closing is None:
            index += 1
            continue
        if not _is_same_frame(opening, closing):
            index += 1
            continue
        if closing.char != opening.char or closing.length != opening.length:
            index += 1
            continue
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
    return blocks


def _normalized_header_line(opening: _Divider, title: str) -> str:
    """Render normalized section header line."""
    return f'{opening.indent}{opening.prefix} {title}'


def _render_divider_line(divider: _Divider, char: str, length: int) -> str:
    """Render divider with the provided style."""
    return f'{divider.indent}{divider.prefix} {char * length}'


def _expected_divider_style(
    blocks: Sequence[_SectionBlock],
    profile: Profile,
    rules: RuleSet,
) -> Optional[Tuple[Optional[str], Optional[int]]]:
    """Return expected divider style for profile/rules."""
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


def _collect_profile_issue_records(
    blocks: Sequence[_SectionBlock], profile: Profile
) -> List[_IssueRecord]:
    """Collect profile-level section governance issues."""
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
                    _IssueRecord(
                        line=block.header_index + 1,
                        code='section_order',
                        message=f'section "{block.title}" is out of configured order',
                    )
                )
                break
            last_seen = current
    return issues


def _dedupe_issue_records(issues: Iterable[_IssueRecord]) -> List[_IssueRecord]:
    """Deduplicate issue records while preserving order."""
    unique: List[_IssueRecord] = []
    seen = set()
    for issue in issues:
        key = (issue.line, issue.code, issue.message)
        if key in seen:
            continue
        seen.add(key)
        unique.append(issue)
    return unique


def _collect_issue_records(
    lines: Sequence[str], rules: RuleSet, profile: Profile
) -> List[_IssueRecord]:
    """Collect all governance issues for lines."""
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

    for index in range(max(0, len(lines) - 3)):
        opening = _parse_divider(lines[index], rules)
        if opening is None:
            continue

        if (
            rules.forbid_blank_between_divider_and_header
            and lines[index + 1].strip() == ''
            and _parse_header_for_opening(lines[index + 2], opening, rules) is not None
            and _is_matching_closing_divider(lines[index + 3], opening, rules)
        ):
            issues.append(
                _IssueRecord(
                    line=index + 2,
                    code='blank_after_divider',
                    message='blank line between divider and section header is not allowed',
                )
            )

        if (
            rules.forbid_blank_between_header_and_divider
            and _parse_header_for_opening(lines[index + 1], opening, rules) is not None
            and lines[index + 2].strip() == ''
            and _is_matching_closing_divider(lines[index + 3], opening, rules)
        ):
            issues.append(
                _IssueRecord(
                    line=index + 3,
                    code='blank_before_divider',
                    message='blank line between section header and divider is not allowed',
                )
            )

        title = _parse_header_for_opening(lines[index + 1], opening, rules)
        if title is None:
            continue
        closing = _parse_divider(lines[index + 2], rules)
        if (
            closing is not None
            and _is_same_frame(opening, closing)
            and (closing.char != opening.char or closing.length != opening.length)
        ):
            issues.append(
                _IssueRecord(
                    line=index + 3,
                    code='closing_divider_mismatch',
                    message='closing divider must match opening divider style',
                )
            )
        if (
            rules.normalize_header_prefix_space
            and _is_matching_closing_divider(lines[index + 2], opening, rules)
            and lines[index + 1] != _normalized_header_line(opening, title)
        ):
            issues.append(
                _IssueRecord(
                    line=index + 2,
                    code='header_prefix_space',
                    message='section header text must use single-space comment prefix',
                )
            )

    blocks = _extract_section_blocks(lines, rules)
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
    return _dedupe_issue_records(issues)


def _collect_issues(lines: Sequence[str], rules: RuleSet, profile: Profile) -> List[str]:
    """Collect string-rendered issues for tests/backward compatibility."""
    return [issue.render() for issue in _collect_issue_records(lines, rules, profile)]


def _choose_comment_prefix(lines: Sequence[str]) -> str:
    """Choose comment prefix for bootstrapped section blocks."""
    for line in lines:
        stripped = line.strip()
        if stripped.startswith('#'):
            return '#'
        if stripped.startswith(';'):
            return ';'
    return '#'


def _bootstrap_divider_char(profile: Profile, rules: RuleSet) -> str:
    """Return divider char for generated section blocks."""
    if profile.divider_char:
        return profile.divider_char
    if rules.allowed_divider_chars:
        return rules.allowed_divider_chars[0]
    return '='


def _bootstrap_divider_length(profile: Profile, rules: RuleSet) -> int:
    """Return divider length for generated section blocks."""
    if profile.divider_length is not None:
        return profile.divider_length
    return max(10, rules.min_divider_length)


def _inject_bootstrap_sections(lines: Sequence[str], rules: RuleSet, profile: Profile) -> List[str]:
    """Inject section blocks at file top when profile provides bootstrap sections."""
    if not profile.bootstrap_sections:
        return list(lines)
    prefix = _choose_comment_prefix(lines)
    divider = '{0} {1}'.format(
        prefix,
        _bootstrap_divider_char(profile, rules) * _bootstrap_divider_length(profile, rules),
    )
    generated: List[str] = []
    for index, title in enumerate(profile.bootstrap_sections):
        generated.extend([divider, f'{prefix} {title}', divider])
        if index + 1 < len(profile.bootstrap_sections):
            generated.append('')
    if any(line.strip() for line in lines):
        generated.append('')
        generated.extend(lines)
    return generated


def _normalize_lines(
    lines: Sequence[str],
    rules: RuleSet,
    profile: Profile,
    *,
    init_missing_sections: bool = False,
) -> List[str]:
    """Normalize lines according to governance policy."""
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
            and _is_matching_closing_divider(normalized[index + 3], opening, rules)
        ):
            del normalized[index + 1]
            continue

        if (
            rules.forbid_blank_between_header_and_divider
            and _parse_header_for_opening(normalized[index + 1], opening, rules) is not None
            and normalized[index + 2].strip() == ''
            and _is_matching_closing_divider(normalized[index + 3], opening, rules)
        ):
            del normalized[index + 2]
            continue

        title = _parse_header_for_opening(normalized[index + 1], opening, rules)
        if (
            title is not None
            and rules.normalize_header_prefix_space
            and _is_matching_closing_divider(normalized[index + 2], opening, rules)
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


def _render_text(lines: Sequence[str], had_final_newline: bool, rules: RuleSet) -> str:
    """Render normalized lines back into text."""
    body = '\n'.join(lines)
    if not body:
        return '\n' if had_final_newline and rules.normalize_final_newline else body
    if rules.normalize_final_newline or had_final_newline:
        return body + '\n'
    return body


def _analyze_file(
    path: Path,
    root: Path,
    rules: RuleSet,
    profile: Profile,
    *,
    fix: bool,
    dry_run: bool = False,
    init_missing_sections: bool = False,
) -> _FileResult:
    """Analyze one file and optionally apply fixes."""
    rel = path.relative_to(root).as_posix()
    try:
        content = read_text(path, encoding='utf-8-sig')
    except OSError as exc:
        return _FileResult(
            path=rel,
            profile=profile.name,
            section_blocks=0,
            issues=(f'1: unable to read file ({exc})',),
            issue_codes=('read_error',),
            updated=False,
        )

    lines = content.splitlines()
    normalized = _normalize_lines(
        lines,
        rules,
        profile,
        init_missing_sections=init_missing_sections and fix,
    )
    updated = False
    would_update = False
    analyzed_lines = lines
    if fix and normalized != lines:
        analyzed_lines = normalized
        if dry_run:
            would_update = True
        else:
            rendered = _render_text(normalized, content.endswith('\n'), rules)
            try:
                write_text(path, rendered, encoding='utf-8', newline='\n')
                updated = True
            except OSError as exc:
                return _FileResult(
                    path=rel,
                    profile=profile.name,
                    section_blocks=len(_extract_section_blocks(lines, rules)),
                    issues=(f'1: unable to write file ({exc})',),
                    issue_codes=('write_error',),
                    updated=False,
                )

    issue_records = _collect_issue_records(analyzed_lines, rules, profile)
    return _FileResult(
        path=rel,
        profile=profile.name,
        section_blocks=len(_extract_section_blocks(analyzed_lines, rules)),
        issues=tuple(issue.render() for issue in issue_records),
        issue_codes=tuple(issue.code for issue in issue_records),
        updated=updated,
        would_update=would_update,
    )


_path_matches_exception = exception_helpers._path_matches_exception
_is_exception_match = exception_helpers._is_exception_match


def _apply_exceptions(
    results: Sequence[_FileResult],
    exceptions: Sequence[SectionException],
) -> Tuple[List[_FileResult], int]:
    """Apply scoped exceptions and return filtered results."""
    if not exceptions:
        return list(results), 0

    filtered: List[_FileResult] = []
    suppressed_total = 0
    for result in results:
        kept_issues: List[str] = []
        kept_codes: List[str] = []
        suppressed = 0
        for issue, code in zip_longest(result.issues, result.issue_codes, fillvalue='unknown'):
            normalized_code = str(code).lower()
            if any(
                _is_exception_match(
                    exception,
                    rel_path=result.path,
                    profile_name=result.profile,
                    rule_code=normalized_code,
                )
                for exception in exceptions
            ):
                suppressed += 1
                suppressed_total += 1
                continue
            kept_issues.append(str(issue))
            kept_codes.append(normalized_code)
        filtered.append(
            _FileResult(
                path=result.path,
                profile=result.profile,
                section_blocks=result.section_blocks,
                issues=tuple(kept_issues),
                issue_codes=tuple(kept_codes),
                updated=result.updated,
                would_update=result.would_update,
                suppressed_issues=suppressed,
            )
        )
    return filtered, suppressed_total


_top_level_bucket, _empty_stats, _accumulate_stats = (
    reporting_helpers._top_level_bucket,
    reporting_helpers._empty_stats,
    reporting_helpers._accumulate_stats,
)
_load_trend_baseline, _summary_from_baseline, _as_int, _compare_baseline = (
    reporting_helpers._load_trend_baseline,
    reporting_helpers._summary_from_baseline,
    reporting_helpers._as_int,
    reporting_helpers._compare_baseline,
)
_build_atlas, _write_atlas = (reporting_helpers._build_atlas, reporting_helpers._write_atlas)


def _summarize_results(
    results: Sequence[_FileResult],
    *,
    suppressed_total: int,
) -> dict:
    """Return aggregate stats for human-facing reporting."""
    summary = _empty_stats()
    for result in results:
        _accumulate_stats(summary, result)
    if suppressed_total > 0:
        summary['suppressed_issues'] = suppressed_total
    return summary


def _split_supplemental_issues(
    issues: Sequence[str],
) -> Tuple[List[str], List[str], List[str], List[str]]:
    """Split supplemental issues into stable report sections."""
    exception_issues: List[str] = []
    baseline_issues: List[str] = []
    regression_issues: List[str] = []
    other_issues: List[str] = []
    for issue in issues:
        if issue.startswith('exceptions:'):
            exception_issues.append(issue.split(':', 1)[1])
            continue
        if issue.startswith('baseline:'):
            baseline_issues.append(issue.split(':', 1)[1])
            continue
        if issue.startswith('regression:'):
            regression_issues.append(issue.split(':', 1)[1])
            continue
        other_issues.append(issue)
    return (
        exception_issues,
        baseline_issues,
        regression_issues,
        other_issues,
    )


def _change_bullets(
    *,
    fix: bool,
    dry_run: bool,
    updated_files: Sequence[str],
    would_update_files: Sequence[str],
) -> List[str]:
    """Return change/action bullets for fix and dry-run flows."""
    if not fix:
        return []
    if dry_run:
        if would_update_files:
            return ['would update: {0}'.format(rel) for rel in sorted(would_update_files)]
        return ['no file updates needed']
    if updated_files:
        return ['updated: {0}'.format(rel) for rel in sorted(updated_files)]
    return ['already satisfied for selected files']


def _render_section_governance_report(
    *,
    status: str,
    results: Sequence[_FileResult],
    file_issues: Sequence[str],
    supplemental_issues: Sequence[str],
    suppressed_total: int,
    fix: bool,
    dry_run: bool,
    updated_files: Sequence[str],
    would_update_files: Sequence[str],
) -> str:
    """Render one structured section-governance report."""
    summary = _summarize_results(results, suppressed_total=suppressed_total)
    (
        exception_issues,
        baseline_issues,
        regression_issues,
        other_issues,
    ) = _split_supplemental_issues(supplemental_issues)
    sections = [
        render_section(
            'Summary',
            rows=[
                ('Status', status),
                ('Files', summary['files']),
                ('Sectioned files', summary['sectioned_files']),
                ('Violating files', summary['violating_files']),
                (
                    'Issues',
                    len(file_issues)
                    + len(exception_issues)
                    + len(baseline_issues)
                    + len(regression_issues)
                    + len(other_issues),
                ),
                ('Suppressed issues', suppressed_total),
                ('Updated files', len(updated_files)),
                ('Would update files', len(would_update_files)),
            ],
        )
    ]
    change_items = _change_bullets(
        fix=fix,
        dry_run=dry_run,
        updated_files=updated_files,
        would_update_files=would_update_files,
    )
    if change_items:
        sections.append(render_section('Changes', bullets=change_items))
    if file_issues:
        sections.append(
            render_section(
                'Warnings' if status == 'warning' else 'Violations',
                bullets=list(file_issues),
            )
        )
    if exception_issues:
        sections.append(render_section('Exception registry issues', bullets=exception_issues))
    if baseline_issues:
        sections.append(render_section('Trend baseline issues', bullets=baseline_issues))
    if regression_issues:
        sections.append(render_section('Regressions', bullets=regression_issues))
    if other_issues:
        sections.append(render_section('Supplemental issues', bullets=other_issues))
    return render_report('Section governance', sections)


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    args, code = _parse_args(argv if argv is not None else sys.argv[1:])
    if code != 0:
        return code
    if args.dry_run and not args.fix:
        emit_check_error('Section governance', reason='--dry-run requires --fix')
        return 2
    if args.init_missing_sections and not args.fix:
        emit_check_error('Section governance', reason='--init-missing-sections requires --fix')
        return 2
    if args.fail_on_regression and not (
        args.trend_baseline or SECTION_GOVERNANCE_TREND_BASELINE_DEFAULT_PATH
    ):
        emit_check_error(
            'Section governance', reason='--fail-on-regression requires --trend-baseline'
        )
        return 2

    root = repo_root()
    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = root / config_path
    exceptions_path = Path(args.exceptions)
    if not exceptions_path.is_absolute():
        exceptions_path = root / exceptions_path

    try:
        policy = _load_policy(config_path)
    except (ValueError, TypeError) as exc:
        emit_check_error('Section governance', reason=str(exc))
        return 2

    selected_profiles = {name.strip().lower() for name in args.profile if name.strip()}
    known_profiles = {profile.name.lower() for profile in policy.profiles}
    unknown_profiles = sorted(selected_profiles - known_profiles)
    if unknown_profiles:
        emit_check_error(
            'Section governance',
            reason='unknown profile(s): {0}'.format(', '.join(unknown_profiles)),
        )
        return 2

    default_exceptions_path = None
    if SECTION_GOVERNANCE_EXCEPTIONS_DEFAULT_PATH:
        default_exceptions_path = Path(SECTION_GOVERNANCE_EXCEPTIONS_DEFAULT_PATH)
        if not default_exceptions_path.is_absolute():
            default_exceptions_path = root / default_exceptions_path

    exceptions, exception_issues = _load_exceptions(
        exceptions_path,
        default_path=default_exceptions_path,
    )

    candidates, fallback_from_changed_only = _resolve_candidates(root, args)
    targets = _filter_targets(root, candidates, policy)

    results: List[_FileResult] = []
    for path in targets:
        rel = path.relative_to(root).as_posix()
        profile = _resolve_profile(rel, policy, selected_profiles)
        if profile is None:
            continue
        result = _analyze_file(
            path,
            root,
            policy.rules,
            profile,
            fix=bool(args.fix),
            dry_run=bool(args.dry_run),
            init_missing_sections=bool(args.init_missing_sections),
        )
        results.append(result)

    filtered_results, suppressed_total = _apply_exceptions(results, exceptions)

    supplemental_issues: List[str] = [f'exceptions:{message}' for message in exception_issues]
    trend_baseline_path: Optional[Path] = None
    trend_compare: Optional[dict] = None
    trend_baseline_token = args.trend_baseline
    if not trend_baseline_token and args.fail_on_regression:
        trend_baseline_token = SECTION_GOVERNANCE_TREND_BASELINE_DEFAULT_PATH
    if trend_baseline_token:
        trend_baseline_path = Path(trend_baseline_token)
        if not trend_baseline_path.is_absolute():
            trend_baseline_path = root / trend_baseline_path
        baseline_payload, baseline_issues = _load_trend_baseline(trend_baseline_path)
        supplemental_issues.extend(f'baseline:{message}' for message in baseline_issues)
        if not baseline_issues:
            summary_for_trend = _empty_stats()
            for result in filtered_results:
                _accumulate_stats(summary_for_trend, result)
            trend_compare, regression_issues = _compare_baseline(
                summary_for_trend, baseline_payload
            )
            if args.fail_on_regression:
                supplemental_issues.extend(f'regression:{message}' for message in regression_issues)

    if args.atlas_out:
        atlas = _build_atlas(
            config_path=config_path,
            exceptions_path=exceptions_path,
            changed_only=bool(args.changed_only),
            fallback_from_changed_only=fallback_from_changed_only,
            selected_profiles=sorted(selected_profiles),
            results=filtered_results,
            trend_baseline_path=trend_baseline_path,
            trend_compare=trend_compare,
        )
        _write_atlas(root, args.atlas_out, atlas)

    all_issues: List[str] = []
    file_issues: List[str] = []
    updated_files: List[str] = []
    would_update_files: List[str] = []
    for result in filtered_results:
        if result.updated:
            updated_files.append(result.path)
        if result.would_update:
            would_update_files.append(result.path)
        for issue in result.issues:
            rendered_issue = f'{result.path}:{issue}'
            file_issues.append(rendered_issue)
            all_issues.append(rendered_issue)
    all_issues.extend(supplemental_issues)

    if all_issues:
        status = 'warning' if args.warn_only else 'failed'
        emit_report(
            _render_section_governance_report(
                status=status,
                results=filtered_results,
                file_issues=file_issues,
                supplemental_issues=supplemental_issues,
                suppressed_total=suppressed_total,
                fix=bool(args.fix),
                dry_run=bool(args.dry_run),
                updated_files=updated_files,
                would_update_files=would_update_files,
            ),
            level='warning' if args.warn_only else 'error',
        )
        if args.warn_only:
            return 0
        return 1

    if args.fix and (updated_files or would_update_files):
        emit_report(
            _render_section_governance_report(
                status='passed',
                results=filtered_results,
                file_issues=(),
                supplemental_issues=(),
                suppressed_total=suppressed_total,
                fix=bool(args.fix),
                dry_run=bool(args.dry_run),
                updated_files=updated_files,
                would_update_files=would_update_files,
            )
        )

    if args.fix and args.dry_run:
        if would_update_files:
            emit_check_success(
                'Section governance',
                detail='dry-run; {0} file(s) would update'.format(len(would_update_files)),
            )
            return 0
        emit_check_success('Section governance', detail='dry-run; no file updates needed')
        return 0
    if args.fix and updated_files:
        emit_check_success(
            'Section governance',
            detail='updated {0} file(s)'.format(len(updated_files)),
        )
        return 0
    if args.fix:
        emit_check_success('Section governance', detail='already satisfied for selected files')
        return 0
    if suppressed_total > 0:
        emit_check_success(
            'Section governance',
            detail='clean after suppressing {0} issue(s) via exceptions'.format(suppressed_total),
        )
        return 0
    emit_check_success('Section governance')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
