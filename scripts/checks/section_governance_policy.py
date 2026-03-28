"""Policy and target-resolution helpers for section governance checks."""

# ============================================================================
# Imports
# ============================================================================

import fnmatch
from datetime import date
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_compat.datetime import date_fromisoformat
from di_effect_core.exceptions.config import ConfigError
from di_effect_stdlib.config.loaders.files import load_toml_file
from di_effect_tooling.cli.check_reporting import emit_check_notice
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import git_ls_files

# ============================================================================
# Types and Constants
# ============================================================================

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
    """Return a non-negative integer with default fallback."""
    if isinstance(value, int) and value >= 0:
        return value
    return default


def _as_bool(value: object, default: bool) -> bool:
    """Return boolean value with default fallback."""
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
            rules_table.get('forbid_blank_between_divider_and_header'),
            True,
        ),
        forbid_blank_between_header_and_divider=_as_bool(
            rules_table.get('forbid_blank_between_header_and_divider'),
            True,
        ),
        normalize_final_newline=_as_bool(rules_table.get('normalize_final_newline'), True),
        enforce_consistent_divider_style=_as_bool(
            rules_table.get('enforce_consistent_divider_style'),
            True,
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
    """Parse a strict YYYY-MM-DD date string."""
    if not isinstance(raw, str):
        return None
    token = raw.strip()
    if not token:
        return None
    try:
        return date_fromisoformat(token)
    except ValueError:
        return None


def _paths_match(path: Path, other: Optional[Path]) -> bool:
    """Return whether two paths point at the same normalized location."""
    if other is None:
        return False
    try:
        return path.resolve(strict=False) == other.resolve(strict=False)
    except OSError:
        return path.as_posix() == other.as_posix()


def _load_exceptions(
    path: Path,
    *,
    default_path: Optional[Path] = None,
) -> Tuple[Tuple[SectionException, ...], Tuple[str, ...]]:
    """Load scoped section governance exceptions."""
    if not path.is_file():
        if _paths_match(path, default_path):
            return (), ()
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


def _resolve_candidates(root: Path, args: object) -> Tuple[List[Path], bool]:
    """Resolve candidate files before policy filtering."""
    fallback_from_changed_only = False
    if getattr(args, 'paths', None):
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

    if getattr(args, 'changed_only', False):
        changed = git_changed_files(root, getattr(args, 'base', None), getattr(args, 'head', None))
        if changed is not None:
            candidates = []
            for rel in changed:
                path = (root / rel).resolve()
                candidates.append(path)
            return candidates, fallback_from_changed_only
        emit_check_notice(
            'Section governance',
            notice='unable to resolve git changed files; falling back to tracked full scan',
        )
        fallback_from_changed_only = True

    tracked = git_ls_files(root, ['.'], include_untracked=False, suffixes=None)
    if tracked is not None:
        return [path.resolve() for path in tracked], fallback_from_changed_only

    emit_check_notice(
        'Section governance',
        notice='unable to resolve tracked files from git; falling back to filesystem scan',
    )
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
    """Return whether path matches any provided glob."""
    return any(fnmatch.fnmatchcase(path, pattern) for pattern in globs)


def _is_markdown(path: str, markdown_suffixes: Tuple[str, ...]) -> bool:
    """Return whether path is markdown by suffix."""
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
