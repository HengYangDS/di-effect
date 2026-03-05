"""Enforce section header governance across non-Markdown text files."""

# ============================================================================
# Imports
# ============================================================================

import fnmatch
import json
import re
import sys
from datetime import datetime
from datetime import timezone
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

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DEFAULT_CONFIG_PATH = Path('.config/lint/toml/section-governance.toml')
DEFAULT_MARKDOWN_SUFFIXES = ('.md', '.markdown', '.mdx')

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
class _FileResult:
    """Per-file evaluation result."""

    path: str
    profile: str
    section_blocks: int
    issues: Tuple[str, ...]
    updated: bool


_FALLBACK_PROFILE = Profile(
    name='fallback',
    patterns=(),
    files=(),
    divider_char=None,
    divider_length=None,
    min_section_blocks=0,
    required_sections=(),
    section_order=(),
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
        config=str(DEFAULT_CONFIG_PATH),
        atlas_out=None,
        profile=[],
        paths=[],
    )
    if any(token in {'-h', '--help'} for token in tokens):
        emit_line(
            'Usage: python -m scripts.checks.check_section_governance '
            '[--check|--fix] [--changed-only] [--base REF] [--head REF] '
            '[--config PATH] [--atlas-out PATH] [--profile NAME] [PATH ...]'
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
        if token in {'--base', '--head', '--config', '--atlas-out', '--profile'}:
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
            elif token == '--atlas-out':
                args.atlas_out = value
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
        profile = Profile(
            name=name.strip(),
            patterns=patterns,
            files=files,
            divider_char=_as_optional_char(raw.get('divider_char')),
            divider_length=_as_optional_int(raw.get('divider_length')),
            min_section_blocks=_as_non_negative_int(raw.get('min_section_blocks')),
            required_sections=required_sections,
            section_order=section_order,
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


def _collect_profile_issues(blocks: Sequence[_SectionBlock], profile: Profile) -> List[str]:
    """Collect profile-level section governance issues."""
    issues: List[str] = []
    if profile.min_section_blocks > 0 and len(blocks) < profile.min_section_blocks:
        issues.append(
            f'1: expected at least {profile.min_section_blocks} section block(s) for profile "{profile.name}"'
        )

    title_to_line = {block.title.lower(): block.header_index + 1 for block in blocks}
    for required in profile.required_sections:
        if required.lower() not in title_to_line:
            issues.append(f'1: missing required section "{required}"')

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
                    f'{block.header_index + 1}: section "{block.title}" is out of configured order'
                )
                break
            last_seen = current
    return issues


def _dedupe_issues(issues: Iterable[str]) -> List[str]:
    """Deduplicate issues while preserving order."""
    unique: List[str] = []
    seen = set()
    for issue in issues:
        if issue in seen:
            continue
        seen.add(issue)
        unique.append(issue)
    return unique


def _collect_issues(lines: Sequence[str], rules: RuleSet, profile: Profile) -> List[str]:
    """Collect all governance issues for lines."""
    issues: List[str] = []

    if rules.trim_trailing_whitespace:
        for index, line in enumerate(lines):
            if line != line.rstrip(' \t'):
                issues.append(f'{index + 1}: trailing whitespace')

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
                f'{index + 2}: blank line between divider and section header is not allowed'
            )

        if (
            rules.forbid_blank_between_header_and_divider
            and _parse_header_for_opening(lines[index + 1], opening, rules) is not None
            and lines[index + 2].strip() == ''
            and _is_matching_closing_divider(lines[index + 3], opening, rules)
        ):
            issues.append(
                f'{index + 3}: blank line between section header and divider is not allowed'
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
            issues.append(f'{index + 3}: closing divider must match opening divider style')
        if (
            rules.normalize_header_prefix_space
            and _is_matching_closing_divider(lines[index + 2], opening, rules)
            and lines[index + 1] != _normalized_header_line(opening, title)
        ):
            issues.append(f'{index + 2}: section header text must use single-space comment prefix')

    blocks = _extract_section_blocks(lines, rules)
    expected_style = _expected_divider_style(blocks, profile, rules)
    if expected_style is not None:
        expected_char, expected_length = expected_style
        for block in blocks:
            if expected_char is not None and block.opening.char != expected_char:
                issues.append(
                    f'{block.opening_index + 1}: divider char should be "{expected_char}" in profile "{profile.name}"'
                )
            if expected_length is not None and block.opening.length != expected_length:
                issues.append(
                    f'{block.opening_index + 1}: divider length should be {expected_length} in profile "{profile.name}"'
                )

    issues.extend(_collect_profile_issues(blocks, profile))
    return _dedupe_issues(issues)


def _normalize_lines(lines: Sequence[str], rules: RuleSet, profile: Profile) -> List[str]:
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
    fix: bool,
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
            updated=False,
        )

    lines = content.splitlines()
    normalized = _normalize_lines(lines, rules, profile)
    updated = False
    if fix and normalized != lines:
        rendered = _render_text(normalized, content.endswith('\n'), rules)
        try:
            write_text(path, rendered, encoding='utf-8', newline='\n')
            updated = True
            lines = normalized
        except OSError as exc:
            return _FileResult(
                path=rel,
                profile=profile.name,
                section_blocks=len(_extract_section_blocks(lines, rules)),
                issues=(f'1: unable to write file ({exc})',),
                updated=False,
            )

    issues = _collect_issues(lines, rules, profile)
    return _FileResult(
        path=rel,
        profile=profile.name,
        section_blocks=len(_extract_section_blocks(lines, rules)),
        issues=tuple(issues),
        updated=updated,
    )


def _build_atlas(
    *,
    config_path: Path,
    changed_only: bool,
    fallback_from_changed_only: bool,
    selected_profiles: Sequence[str],
    results: Sequence[_FileResult],
) -> dict:
    """Build atlas payload for machine-readable governance reporting."""
    profile_stats: Dict[str, dict] = {}
    violations = 0
    violating_files = 0
    sectioned_files = 0
    updated_files = 0

    for result in results:
        stats = profile_stats.setdefault(
            result.profile,
            {
                'files': 0,
                'sectioned_files': 0,
                'violating_files': 0,
                'violations': 0,
                'updated_files': 0,
            },
        )
        stats['files'] += 1
        if result.section_blocks > 0:
            stats['sectioned_files'] += 1
            sectioned_files += 1
        if result.issues:
            stats['violating_files'] += 1
            stats['violations'] += len(result.issues)
            violating_files += 1
            violations += len(result.issues)
        if result.updated:
            stats['updated_files'] += 1
            updated_files += 1

    return {
        'meta': {
            'generated_at_utc': datetime.now(timezone.utc).isoformat(),
            'config_path': config_path.as_posix(),
            'changed_only': changed_only,
            'changed_only_diff_fallback': fallback_from_changed_only,
            'selected_profiles': list(selected_profiles),
        },
        'summary': {
            'files': len(results),
            'sectioned_files': sectioned_files,
            'violating_files': violating_files,
            'violations': violations,
            'updated_files': updated_files,
        },
        'profiles': profile_stats,
        'files': [
            {
                'path': result.path,
                'profile': result.profile,
                'section_blocks': result.section_blocks,
                'updated': result.updated,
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


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint."""
    args, code = _parse_args(argv if argv is not None else sys.argv[1:])
    if code != 0:
        return code
    fix = bool(args.fix)

    root = repo_root()
    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = root / config_path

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

    candidates, fallback_from_changed_only = _resolve_candidates(root, args)
    targets = _filter_targets(root, candidates, policy)

    results: List[_FileResult] = []
    for path in targets:
        rel = path.relative_to(root).as_posix()
        profile = _resolve_profile(rel, policy, selected_profiles)
        if profile is None:
            continue
        result = _analyze_file(path, root, policy.rules, profile, fix=fix)
        results.append(result)

    if args.atlas_out:
        atlas = _build_atlas(
            config_path=config_path,
            changed_only=bool(args.changed_only),
            fallback_from_changed_only=fallback_from_changed_only,
            selected_profiles=sorted(selected_profiles),
            results=results,
        )
        _write_atlas(root, args.atlas_out, atlas)

    all_issues: List[str] = []
    updated_files: List[str] = []
    for result in results:
        if result.updated:
            updated_files.append(result.path)
        for issue in result.issues:
            all_issues.append(f'{result.path}:{issue}')

    if fix:
        if updated_files:
            emit_line('Section governance updated:')
            for rel in sorted(updated_files):
                emit_line(f'- {rel}')
        else:
            emit_line('Section governance already satisfied for selected files.')
        if all_issues:
            emit_line('Section governance violations remain:')
            for issue in all_issues:
                emit_line(f'- {issue}')
            return 1
        return 0

    if all_issues:
        emit_line('Section governance violations:')
        for issue in all_issues:
            emit_line(f'- {issue}')
        return 1

    emit_line('Section governance check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
