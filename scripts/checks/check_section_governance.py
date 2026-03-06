"""Enforce section header governance across non-Markdown text files."""

# ============================================================================
# Imports
# ============================================================================

import fnmatch
import json
import re
import sys
from datetime import date
from datetime import datetime
from datetime import timezone
from itertools import zip_longest
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_core.exceptions.config import ConfigError
from di_effect_stdlib.config.loaders.files import load_toml_file
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import git_ls_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.section_governance_policy import (
    SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH,
)
from di_effect_tooling.repo.section_governance_policy import (
    SECTION_GOVERNANCE_EXCEPTIONS_DEFAULT_PATH,
)
from di_effect_tooling.repo.section_governance_policy import (
    SECTION_GOVERNANCE_TREND_BASELINE_DEFAULT_PATH,
)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_MARKDOWN_SUFFIXES = ('.md', '.markdown', '.mdx')
KNOWN_RULE_CODES = frozenset(
    {
        'trailing_whitespace',
        'blank_after_divider',
        'blank_before_divider',
        'header_prefix_space',
        'closing_divider_mismatch',
        'divider_char',
        'divider_length',
        'min_section_blocks',
        'missing_required_section',
        'section_order',
        'read_error',
        'write_error',
    }
)
REGRESSION_FIELDS = ('violating_files', 'violations')

_DIVIDER_RE = re.compile(r'^(?P<indent>\s*)(?P<prefix>[#;])\s*(?P<bars>[=-]{10,})\s*$')
_HEADER_RE = re.compile(
    r'^(?P<indent>\s*)(?P<prefix>[#;])(?P<space>\s*)(?P<title>.*?)(?P<trail>\s*)$'
)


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
    patterns: Tuple[str, ...]
    files: Tuple[str, ...]
    divider_char: Optional[str]
    divider_length: Optional[int]
    min_section_blocks: int
    required_sections: Tuple[str, ...]
    section_order: Tuple[str, ...]
    bootstrap_sections: Tuple[str, ...]

    def matches(self, rel_path: str) -> bool:
        """Return whether the profile applies to the relative path."""
        if rel_path in self.files:
            return True
        return any(fnmatch.fnmatchcase(rel_path, pattern) for pattern in self.patterns)


@frozen
class Policy:
    """Section-governance policy payload."""

    include_globs: Tuple[str, ...]
    exclude_globs: Tuple[str, ...]
    markdown_suffixes: Tuple[str, ...]
    rules: RuleSet
    profiles: Tuple[Profile, ...]
    fallback_profile: Profile


@frozen
class SectionException:
    """Scoped exception entry for section governance."""

    path: str
    owner: str
    reason: str
    expires_on: date
    profiles: Tuple[str, ...]
    rules: Tuple[str, ...]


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


_FALLBACK_PROFILE = Profile(
    name='fallback',
    patterns=(),
    files=(),
    divider_char=None,
    divider_length=None,
    min_section_blocks=0,
    required_sections=(),
    section_order=(),
    bootstrap_sections=(),
)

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
                emit_line(f'Missing value for option: {token}', file=sys.stderr)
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
        emit_line(f'Unsupported option(s): {" ".join(sorted(set(unsupported)))}', file=sys.stderr)
        return args, 2
    return args, 0


# ============================================================================
# Helpers
# ============================================================================


def _normalize_globs(values: Iterable[str]) -> Tuple[str, ...]:
    """Return normalized glob values."""
    globs: List[str] = []
    seen = set()
    for value in values:
        token = value.strip().replace('\\', '/')
        if not token:
            continue
        lowered = token.lower()
        if lowered in seen:
            continue
        seen.add(lowered)
        globs.append(token)
    return tuple(globs)


def _as_string_tuple(value: object) -> Tuple[str, ...]:
    """Return a tuple of normalized string values."""
    if not isinstance(value, list):
        return ()
    items: List[str] = []
    for raw in value:
        if not isinstance(raw, str):
            continue
        token = raw.strip()
        if token:
            items.append(token)
    return tuple(items)


def _as_lower_string_tuple(value: object) -> Tuple[str, ...]:
    """Return lower-cased tuple of normalized string values."""
    return tuple(item.lower() for item in _as_string_tuple(value))


def _as_optional_char(value: object) -> Optional[str]:
    """Return a normalized optional divider char."""
    if not isinstance(value, str):
        return None
    token = value.strip()
    if len(token) != 1:
        return None
    return token


def _as_optional_int(value: object) -> Optional[int]:
    """Return a positive optional integer."""
    if not isinstance(value, int):
        return None
    if value <= 0:
        return None
    return value


def _as_non_negative_int(value: object, default: int = 0) -> int:
    """Return a non-negative integer."""
    if not isinstance(value, int):
        return default
    return value if value >= 0 else default


def _as_bool(value: object, default: bool) -> bool:
    """Return a bool with fallback default."""
    if isinstance(value, bool):
        return value
    return default


def _read_toml(path: Path) -> dict:
    """Read TOML payload from path."""
    try:
        payload = load_toml_file(str(path))
    except ConfigError as exc:
        raise ValueError(f'Unable to read governance config {path}: {exc}') from exc
    if not isinstance(payload, dict):
        raise TypeError(f'Governance config must be a TOML object: {path}')
    return payload


def _load_profiles(payload: dict) -> Tuple[Profile, ...]:
    """Load profile definitions from parsed TOML payload."""
    raw_profiles = payload.get('profiles')
    if not isinstance(raw_profiles, list):
        return ()
    profiles: List[Profile] = []
    for raw in raw_profiles:
        if not isinstance(raw, dict):
            continue
        name = raw.get('name')
        if not isinstance(name, str) or not name.strip():
            continue
        patterns = _normalize_globs(_as_string_tuple(raw.get('patterns')))
        files = _normalize_globs(_as_string_tuple(raw.get('files')))
        required_sections = _as_string_tuple(raw.get('required_sections'))
        section_order = _as_string_tuple(raw.get('section_order'))
        bootstrap_sections = _as_string_tuple(raw.get('bootstrap_sections'))
        profile = Profile(
            name=name.strip(),
            patterns=patterns,
            files=files,
            divider_char=_as_optional_char(raw.get('divider_char')),
            divider_length=_as_optional_int(raw.get('divider_length')),
            min_section_blocks=_as_non_negative_int(raw.get('min_section_blocks')),
            required_sections=required_sections,
            section_order=section_order,
            bootstrap_sections=bootstrap_sections,
        )
        profiles.append(profile)
    return tuple(profiles)


def _load_policy(config_path: Path) -> Policy:
    """Load governance policy from TOML config."""
    payload = _read_toml(config_path)
    scan = payload.get('scan')
    rules = payload.get('rules')

    scan_table = scan if isinstance(scan, dict) else {}
    rules_table = rules if isinstance(rules, dict) else {}

    include_globs = _normalize_globs(_as_string_tuple(scan_table.get('include_globs')))
    exclude_globs = _normalize_globs(_as_string_tuple(scan_table.get('exclude_globs')))

    markdown_suffixes = tuple(
        suffix.lower()
        for suffix in _as_string_tuple(scan_table.get('markdown_suffixes'))
        if suffix.strip()
    )
    if not markdown_suffixes:
        markdown_suffixes = DEFAULT_MARKDOWN_SUFFIXES

    allowed_chars = tuple(
        char for char in str(rules_table.get('allowed_divider_chars', '=-')).strip() if char
    )
    if not allowed_chars:
        allowed_chars = ('=', '-')

    policy_rules = RuleSet(
        trim_trailing_whitespace=_as_bool(rules_table.get('trim_trailing_whitespace'), True),
        normalize_header_prefix_space=_as_bool(
            rules_table.get('normalize_header_prefix_space'), True
        ),
        forbid_blank_between_divider_and_header=_as_bool(
            rules_table.get('forbid_blank_between_divider_and_header'), True
        ),
        forbid_blank_between_header_and_divider=_as_bool(
            rules_table.get('forbid_blank_between_header_and_divider'), True
        ),
        normalize_final_newline=_as_bool(rules_table.get('normalize_final_newline'), True),
        enforce_consistent_divider_style=_as_bool(
            rules_table.get('enforce_consistent_divider_style'), True
        ),
        min_divider_length=_as_non_negative_int(rules_table.get('min_divider_length'), default=10),
        allowed_divider_chars=allowed_chars,
    )

    profiles = _load_profiles(payload)
    return Policy(
        include_globs=include_globs,
        exclude_globs=exclude_globs,
        markdown_suffixes=markdown_suffixes,
        rules=policy_rules,
        profiles=profiles,
        fallback_profile=_FALLBACK_PROFILE,
    )


def _parse_iso_date(raw: object) -> Optional[date]:
    """Parse an ISO date token."""
    if not isinstance(raw, str):
        return None
    token = raw.strip()
    if not token:
        return None
    try:
        return date.fromisoformat(token)
    except ValueError:
        return None


def _load_exceptions(path: Path) -> Tuple[Tuple[SectionException, ...], Tuple[str, ...]]:
    """Load scoped section governance exceptions."""
    if not path.is_file():
        return (), (f'missing exception registry: {path.as_posix()}',)

    try:
        payload = _read_toml(path)
    except (TypeError, ValueError) as exc:
        return (), (str(exc),)
    raw_entries = payload.get('exceptions')
    if raw_entries is None:
        return (), ()
    if not isinstance(raw_entries, list):
        return (), (f'exception registry must use [[exceptions]] list: {path.as_posix()}',)

    entries: List[SectionException] = []
    issues: List[str] = []
    today = datetime.now(timezone.utc).date()
    for index, raw in enumerate(raw_entries, start=1):
        if not isinstance(raw, dict):
            issues.append(f'exceptions[{index}] must be a TOML table')
            continue

        raw_path = raw.get('path')
        owner = raw.get('owner')
        reason = raw.get('reason')
        expires_on = _parse_iso_date(raw.get('expires_on'))
        profiles = _as_lower_string_tuple(raw.get('profiles'))
        rules = _as_lower_string_tuple(raw.get('rules'))

        if not isinstance(raw_path, str) or not raw_path.strip():
            issues.append(f'exceptions[{index}] missing required string field: path')
            continue
        if not isinstance(owner, str) or not owner.strip():
            issues.append(f'exceptions[{index}] missing required string field: owner')
            continue
        if not isinstance(reason, str) or not reason.strip():
            issues.append(f'exceptions[{index}] missing required string field: reason')
            continue
        if expires_on is None:
            issues.append(
                f'exceptions[{index}] invalid expires_on (expected YYYY-MM-DD): {raw.get("expires_on")!r}'
            )
            continue

        normalized_path = raw_path.strip().replace('\\', '/')
        if normalized_path.startswith('./'):
            normalized_path = normalized_path[2:]
        if expires_on < today:
            issues.append(
                'exceptions[{0}] expired on {1}: {2}'.format(
                    index,
                    expires_on.isoformat(),
                    normalized_path,
                )
            )
            continue

        unknown_rules = sorted(rule for rule in rules if rule not in KNOWN_RULE_CODES)
        if unknown_rules:
            issues.append(
                'exceptions[{0}] unknown rule code(s): {1}'.format(
                    index,
                    ', '.join(unknown_rules),
                )
            )
            continue

        entries.append(
            SectionException(
                path=normalized_path,
                owner=owner.strip(),
                reason=reason.strip(),
                expires_on=expires_on,
                profiles=tuple(dict.fromkeys(profiles)),
                rules=tuple(dict.fromkeys(rules)),
            )
        )

    return tuple(entries), tuple(issues)


def _resolve_candidates(root: Path, args: SimpleNamespace) -> Tuple[List[Path], bool]:
    """Resolve candidate files before policy filtering."""
    fallback_from_changed_only = False
    if args.paths:
        candidates = []
        for raw in args.paths:
            path = Path(raw)
            if not path.is_absolute():
                path = root / path
            try:
                resolved = path.resolve()
            except OSError:
                continue
            candidates.append(resolved)
        return candidates, fallback_from_changed_only

    if args.changed_only:
        changed = git_changed_files(root, args.base, args.head)
        if changed is not None:
            candidates = []
            for rel in changed:
                path = (root / rel).resolve()
                candidates.append(path)
            return candidates, fallback_from_changed_only
        emit_line('Unable to resolve git changed files; falling back to tracked full scan.')
        fallback_from_changed_only = True

    tracked = git_ls_files(root, ['.'], include_untracked=False, suffixes=None)
    if tracked is not None:
        return [path.resolve() for path in tracked], fallback_from_changed_only

    emit_line('Unable to resolve tracked files from git; falling back to filesystem scan.')
    candidates = [path.resolve() for path in root.rglob('*') if path.is_file()]
    return candidates, fallback_from_changed_only


def _is_probably_text(path: Path) -> bool:
    """Return True when file appears to be text."""
    try:
        with path.open('rb') as handle:
            chunk = handle.read(4096)
    except OSError:
        return False
    return b'\0' not in chunk


def _matches_any_glob(path: str, globs: Tuple[str, ...]) -> bool:
    """Return whether path matches at least one glob."""
    return any(fnmatch.fnmatchcase(path, glob) for glob in globs)


def _is_markdown(path: str, markdown_suffixes: Tuple[str, ...]) -> bool:
    """Return whether path is a Markdown file by suffix."""
    lowered = path.lower()
    return any(lowered.endswith(suffix) for suffix in markdown_suffixes)


def _filter_targets(root: Path, candidates: Iterable[Path], policy: Policy) -> List[Path]:
    """Apply repository-wide policy target filtering."""
    filtered: List[Path] = []
    seen = set()
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        if resolved in seen:
            continue
        seen.add(resolved)
        if not resolved.is_file():
            continue
        try:
            rel = resolved.relative_to(root).as_posix()
        except ValueError:
            continue
        if _is_markdown(rel, policy.markdown_suffixes):
            continue
        if policy.include_globs and not _matches_any_glob(rel, policy.include_globs):
            continue
        if policy.exclude_globs and _matches_any_glob(rel, policy.exclude_globs):
            continue
        if not _is_probably_text(resolved):
            continue
        filtered.append(resolved)
    return sorted(filtered)


def _resolve_profile(
    rel_path: str,
    policy: Policy,
    selected_profiles: Set[str],
) -> Optional[Profile]:
    """Resolve best profile for relative path."""
    for profile in policy.profiles:
        key = profile.name.lower()
        if selected_profiles and key not in selected_profiles:
            continue
        if profile.matches(rel_path):
            return profile
    if selected_profiles:
        return None
    return policy.fallback_profile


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


def _path_matches_exception(rel_path: str, pattern: str) -> bool:
    """Return whether rel_path matches exception path pattern."""
    if any(token in pattern for token in '*?['):
        return fnmatch.fnmatchcase(rel_path, pattern)
    return rel_path == pattern


def _is_exception_match(
    exception: SectionException,
    *,
    rel_path: str,
    profile_name: str,
    rule_code: str,
) -> bool:
    """Return whether an exception entry applies to one issue."""
    if not _path_matches_exception(rel_path, exception.path):
        return False
    if exception.profiles and profile_name.lower() not in exception.profiles:
        return False
    return not (exception.rules and rule_code.lower() not in exception.rules)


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


def _top_level_bucket(rel_path: str) -> str:
    """Return top-level bucket key for relative path."""
    head, sep, _tail = rel_path.partition('/')
    return head if sep else '.'


def _empty_stats() -> dict:
    """Return an empty stats payload."""
    return {
        'files': 0,
        'sectioned_files': 0,
        'violating_files': 0,
        'violations': 0,
        'updated_files': 0,
        'would_update_files': 0,
        'suppressed_issues': 0,
    }


def _accumulate_stats(stats: dict, result: _FileResult) -> None:
    """Accumulate one file result into stats."""
    stats['files'] += 1
    if result.section_blocks > 0:
        stats['sectioned_files'] += 1
    if result.issues:
        stats['violating_files'] += 1
        stats['violations'] += len(result.issues)
    if result.updated:
        stats['updated_files'] += 1
    if result.would_update:
        stats['would_update_files'] += 1
    if result.suppressed_issues > 0:
        stats['suppressed_issues'] += result.suppressed_issues


def _load_trend_baseline(path: Path) -> Tuple[dict, Tuple[str, ...]]:
    """Load trend baseline JSON payload."""
    if not path.is_file():
        return {}, (f'missing trend baseline: {path.as_posix()}',)
    try:
        payload = json.loads(read_text(path, encoding='utf-8'))
    except OSError as exc:
        return {}, (f'unable to read trend baseline {path.as_posix()}: {exc}',)
    except Exception as exc:  # noqa: BLE001 - strict parse errors
        return {}, (f'unable to parse trend baseline {path.as_posix()}: {exc}',)
    if not isinstance(payload, dict):
        return {}, (f'trend baseline must be a JSON object: {path.as_posix()}',)
    return payload, ()


def _summary_from_baseline(payload: dict) -> Optional[dict]:
    """Return normalized baseline summary payload."""
    summary = payload.get('summary')
    if isinstance(summary, dict):
        return summary
    nested = payload.get('section_governance')
    if isinstance(nested, dict):
        nested_summary = nested.get('summary')
        if isinstance(nested_summary, dict):
            return nested_summary
    return None


def _as_int(value: object, default: int = 0) -> int:
    """Return integer-like value with fallback."""
    if isinstance(value, int):
        return value
    return default


def _compare_baseline(current_summary: dict, baseline_payload: dict) -> Tuple[dict, List[str]]:
    """Compare current summary with baseline summary."""
    baseline_summary = _summary_from_baseline(baseline_payload)
    if baseline_summary is None:
        return {}, ['trend baseline is missing summary block']

    comparisons: List[dict] = []
    regression_messages: List[str] = []
    has_regression = False
    for field in REGRESSION_FIELDS:
        current = _as_int(current_summary.get(field))
        baseline = _as_int(baseline_summary.get(field))
        delta = current - baseline
        regressed = delta > 0
        if regressed:
            has_regression = True
            regression_messages.append(
                'regression detected for "{0}": baseline={1}, current={2}'.format(
                    field,
                    baseline,
                    current,
                )
            )
        comparisons.append(
            {
                'field': field,
                'baseline': baseline,
                'current': current,
                'delta': delta,
                'regressed': regressed,
            }
        )
    return (
        {
            'has_regression': has_regression,
            'comparisons': comparisons,
            'baseline_fields': list(REGRESSION_FIELDS),
        },
        regression_messages,
    )


def _build_atlas(
    *,
    config_path: Path,
    exceptions_path: Path,
    changed_only: bool,
    fallback_from_changed_only: bool,
    selected_profiles: Sequence[str],
    results: Sequence[_FileResult],
    trend_baseline_path: Optional[Path],
    trend_compare: Optional[dict],
) -> dict:
    """Build atlas payload for machine-readable governance reporting."""
    summary = _empty_stats()
    profile_stats: Dict[str, dict] = {}
    directory_stats: Dict[str, dict] = {}

    for result in results:
        _accumulate_stats(summary, result)
        profile_payload = profile_stats.setdefault(result.profile, _empty_stats())
        _accumulate_stats(profile_payload, result)
        directory_payload = directory_stats.setdefault(
            _top_level_bucket(result.path), _empty_stats()
        )
        _accumulate_stats(directory_payload, result)

    return {
        'meta': {
            'generated_at_utc': datetime.now(timezone.utc).isoformat(),
            'config_path': config_path.as_posix(),
            'exceptions_path': exceptions_path.as_posix(),
            'changed_only': changed_only,
            'changed_only_diff_fallback': fallback_from_changed_only,
            'selected_profiles': list(selected_profiles),
            'trend_baseline_path': trend_baseline_path.as_posix()
            if trend_baseline_path is not None
            else None,
        },
        'summary': summary,
        'profiles': profile_stats,
        'directories': directory_stats,
        'trend': trend_compare,
        'files': [
            {
                'path': result.path,
                'profile': result.profile,
                'section_blocks': result.section_blocks,
                'updated': result.updated,
                'would_update': result.would_update,
                'suppressed_issues': result.suppressed_issues,
                'issues': list(result.issues),
            }
            for result in results
        ],
    }


def _write_atlas(root: Path, atlas_out: str, payload: dict) -> None:
    """Write atlas payload to JSON file."""
    output_path = Path(atlas_out)
    if not output_path.is_absolute():
        output_path = root / output_path
    write_text(
        output_path,
        json.dumps(payload, indent=2, sort_keys=True) + '\n',
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    args, code = _parse_args(argv if argv is not None else sys.argv[1:])
    if code != 0:
        return code
    if args.dry_run and not args.fix:
        emit_line('--dry-run requires --fix', file=sys.stderr)
        return 2
    if args.init_missing_sections and not args.fix:
        emit_line('--init-missing-sections requires --fix', file=sys.stderr)
        return 2
    if args.fail_on_regression and not (
        args.trend_baseline or SECTION_GOVERNANCE_TREND_BASELINE_DEFAULT_PATH
    ):
        emit_line('--fail-on-regression requires --trend-baseline', file=sys.stderr)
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
        emit_line(str(exc), file=sys.stderr)
        return 2

    selected_profiles = {name.strip().lower() for name in args.profile if name.strip()}
    known_profiles = {profile.name.lower() for profile in policy.profiles}
    unknown_profiles = sorted(selected_profiles - known_profiles)
    if unknown_profiles:
        emit_line('Unknown profile(s): {0}'.format(', '.join(unknown_profiles)), file=sys.stderr)
        return 2

    exceptions, exception_issues = _load_exceptions(exceptions_path)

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
    updated_files: List[str] = []
    would_update_files: List[str] = []
    for result in filtered_results:
        if result.updated:
            updated_files.append(result.path)
        if result.would_update:
            would_update_files.append(result.path)
        for issue in result.issues:
            all_issues.append(f'{result.path}:{issue}')
    all_issues.extend(supplemental_issues)

    if args.fix:
        if args.dry_run:
            emit_line('Section governance dry-run (no files written):')
            if would_update_files:
                for rel in sorted(would_update_files):
                    emit_line(f'- would update: {rel}')
            else:
                emit_line('- no file updates needed')
        elif updated_files:
            emit_line('Section governance updated:')
            for rel in sorted(updated_files):
                emit_line(f'- {rel}')
        else:
            emit_line('Section governance already satisfied for selected files.')

    if suppressed_total > 0:
        emit_line(f'Section governance exceptions suppressed {suppressed_total} issue(s).')

    if all_issues:
        if args.warn_only:
            emit_line('Section governance warnings:')
            for issue in all_issues:
                emit_line(f'- {issue}')
            return 0
        emit_line('Section governance violations:')
        for issue in all_issues:
            emit_line(f'- {issue}')
        return 1

    emit_line('Section governance check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
