"""Semantic naming scan helpers.

Responsibility: collect semantic naming violations and exception-inventory drift.
Usage: import from package-owned CLI surfaces or focused runtime tests.
Boundary: naming policy evaluation only; no script bootstrap or CLI report emission.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List
from typing import Optional
from typing import Pattern
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_tooling.repo.policy.checks.governance.semantic_naming.policy.loading import (
    EXCEPTIONS,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_naming.policy.loading import (
    FORBIDDEN_PATTERNS as POLICY_FORBIDDEN_PATTERNS,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_naming.policy.loading import (
    FORBIDDEN_TOKENS,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_naming.policy.loading import (
    REGISTERED_SERIES_PREFIXES as POLICY_REGISTERED_SERIES_PREFIXES,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_naming.policy.loading import (
    SCAN_CHANGE_ROOTS,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_naming.policy.loading import (
    SCAN_CODE_ROOTS,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_naming.policy.loading import (
    SCAN_MARKDOWN_ROOTS,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_naming.policy.loading import (
    SERIES_PREFIX_PATTERN,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_naming.policy.loading import (
    SKIP_PREFIXES,
)
from di_effect_tooling.repo.policy.checks.governance.semantic_naming.policy.loading import (
    SKIP_SEGMENTS,
)

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_SCAN_ROOTS: Tuple[str, ...] = (
    *SCAN_MARKDOWN_ROOTS,
    *SCAN_CODE_ROOTS,
    *SCAN_CHANGE_ROOTS,
)
_CHANGE_SCOPE_MIN_PARTS = 3
_ARCHIVED_CHANGE_SCOPE_MIN_PARTS = 4
FORBIDDEN_PATTERNS: Tuple[Tuple[str, Pattern[str]], ...] = tuple(
    (entry.name, re.compile(entry.regex, re.IGNORECASE)) for entry in POLICY_FORBIDDEN_PATTERNS
)
SERIES_PREFIX_RE = re.compile(SERIES_PREFIX_PATTERN, re.IGNORECASE)
REGISTERED_SERIES_PREFIXES = {entry.prefix: entry for entry in POLICY_REGISTERED_SERIES_PREFIXES}
EXCEPTION_MAP = {entry.path: entry for entry in EXCEPTIONS}

# ============================================================================
# Public API
# ============================================================================


def normalize_semantic_naming_path(path: str) -> str:
    """Normalize one path to slash-separated repo-relative format."""
    rel = path.replace('\\', '/').strip()
    if rel.startswith('./'):
        return rel[2:]
    return rel


def iter_default_semantic_naming_files(root: Path) -> Sequence[str]:
    """Yield repo-relative files for default scan roots."""
    collected: List[str] = []
    for rel_root in DEFAULT_SCAN_ROOTS:
        abs_root = root / rel_root
        if not abs_root.exists():
            continue
        for file_path in abs_root.rglob('*'):
            if not file_path.is_file():
                continue
            rel = file_path.relative_to(root).as_posix()
            if _should_skip_path(rel):
                continue
            collected.append(rel)
    return sorted(set(collected))


def validate_semantic_naming_exception_inventory(root: Path) -> List[str]:
    """Return semantic naming policy drift errors for registered exceptions."""
    issues: List[str] = []
    for normalized, entry in sorted(EXCEPTION_MAP.items()):
        issues.extend(_exception_inventory_issues(root, normalized, entry))
    return issues


def collect_semantic_naming_issues(
    root: Path, *, targets: Sequence[str], allow_exceptions: bool = True
) -> List[str]:
    """Collect semantic naming violations across governed surfaces."""
    issues: List[str] = []
    checked_scopes = set()
    checked_directories = set()
    for rel in sorted(set(targets)):
        issues.extend(
            _target_semantic_naming_issues(
                root,
                rel,
                allow_exceptions=allow_exceptions,
                checked_scopes=checked_scopes,
                checked_directories=checked_directories,
            )
        )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _change_scope_from_path(path: str) -> str:
    normalized = normalize_semantic_naming_path(path)
    parts = normalized.split('/')
    if len(parts) < _CHANGE_SCOPE_MIN_PARTS or parts[0] != 'openspec' or parts[1] != 'changes':
        return ''
    if parts[2] == 'archive':
        if len(parts) < _ARCHIVED_CHANGE_SCOPE_MIN_PARTS:
            return ''
        return '/'.join(parts[:_ARCHIVED_CHANGE_SCOPE_MIN_PARTS])
    if parts[2] in {'README.md', 'template.md'}:
        return ''
    return '/'.join(parts[:_CHANGE_SCOPE_MIN_PARTS])


def _active_change_path(root: Path, change_slug: str) -> Path:
    return root / 'openspec' / 'changes' / change_slug


def _path_in_roots(path: str, roots: Sequence[str]) -> bool:
    normalized = normalize_semantic_naming_path(path)
    return any(normalized == root or normalized.startswith(f'{root}/') for root in roots)


def _should_skip_path(path: str) -> bool:
    normalized = normalize_semantic_naming_path(path)
    if any(normalized == prefix or normalized.startswith(f'{prefix}/') for prefix in SKIP_PREFIXES):
        return True
    parts = normalized.split('/')
    return any(part in SKIP_SEGMENTS for part in parts)


def _match_forbidden_token(text: str) -> Optional[str]:
    tokens = [token for token in re.split(r'[^a-z0-9]+', text.lower()) if token]
    for token in FORBIDDEN_TOKENS:
        if token in tokens:
            return token
    return None


def _find_forbidden_tokens(text: str) -> Tuple[str, ...]:
    tokens = {token for token in re.split(r'[^a-z0-9]+', text.lower()) if token}
    return tuple(token for token in FORBIDDEN_TOKENS if token in tokens)


def _match_forbidden_pattern(text: str) -> Optional[Tuple[str, str]]:
    for name, pattern in FORBIDDEN_PATTERNS:
        match = pattern.search(text)
        if match is not None:
            return name, match.group(0)
    return None


def _find_forbidden_patterns(text: str) -> Tuple[str, ...]:
    return tuple(name for name, pattern in FORBIDDEN_PATTERNS if pattern.search(text) is not None)


def _allowed_exception_tokens(
    path: str, *, allow_exceptions: bool = True
) -> Tuple[Tuple[str, ...], Tuple[str, ...]]:
    if not allow_exceptions:
        return (), ()
    entry = EXCEPTION_MAP.get(normalize_semantic_naming_path(path))
    if entry is None:
        return (), ()
    return entry.tokens, entry.patterns


def _iter_parent_directories(path: str) -> Tuple[str, ...]:
    normalized = normalize_semantic_naming_path(path)
    parent = Path(normalized).parent
    if str(parent) in {'', '.'}:
        return ()
    collected = []
    while str(parent) not in {'', '.'}:
        collected.append(parent.as_posix())
        parent = parent.parent
    return tuple(collected)


def _check_directory_name(path: str, *, allow_exceptions: bool = True) -> List[str]:
    issues: List[str] = []
    normalized = normalize_semantic_naming_path(path)
    name = Path(normalized).name.lower()
    allowed_tokens, allowed_patterns = _allowed_exception_tokens(
        normalized, allow_exceptions=allow_exceptions
    )

    token = _match_forbidden_token(name)
    if token is not None and token not in allowed_tokens:
        issues.append(f'{normalized}/: forbidden unstable token "{token}" in directory name')

    pattern_match = _match_forbidden_pattern(name)
    if pattern_match is not None:
        pattern_name, matched_text = pattern_match
        if pattern_name not in allowed_patterns:
            issues.append(
                f'{normalized}/: forbidden semantic shell "{matched_text}" in directory name ({pattern_name})'
            )
    return issues


def _check_markdown_filename(path: str, *, allow_exceptions: bool = True) -> List[str]:
    issues: List[str] = []
    normalized = normalize_semantic_naming_path(path)
    stem = Path(normalized).stem.lower()
    allowed_tokens, allowed_patterns = _allowed_exception_tokens(
        normalized, allow_exceptions=allow_exceptions
    )

    series_match = SERIES_PREFIX_RE.match(stem)
    if series_match is not None:
        prefix = series_match.group(1).lower()
        entry = REGISTERED_SERIES_PREFIXES.get(prefix)
        if entry is None:
            issues.append(f'{normalized}: unregistered series prefix "{prefix}" in file name')
        elif not any(
            normalized == root or normalized.startswith(f'{root}/') for root in entry.roots
        ):
            issues.append(
                '{}: series prefix "{}" is only allowed under {}'.format(
                    normalized,
                    prefix,
                    ', '.join(entry.roots),
                )
            )

    token = _match_forbidden_token(stem)
    if token is not None and token not in allowed_tokens:
        issues.append(f'{normalized}: forbidden unstable token "{token}" in file name')

    pattern_match = _match_forbidden_pattern(stem)
    if pattern_match is not None:
        name, matched_text = pattern_match
        if name not in allowed_patterns:
            issues.append(
                f'{normalized}: forbidden semantic shell "{matched_text}" via pattern "{name}"'
            )

    return issues


def _check_code_filename(path: str) -> List[str]:
    issues: List[str] = []
    normalized = normalize_semantic_naming_path(path)
    filename = Path(normalized).name
    pattern_match = _match_forbidden_pattern(filename.lower())
    if pattern_match is None:
        return issues
    name, matched_text = pattern_match
    issues.append(
        f'{normalized}: forbidden non-semantic shell "{matched_text}" in file name ({name})'
    )
    return issues


def _check_change_scope(change_scope: str, *, allow_exceptions: bool = True) -> List[str]:
    issues: List[str] = []
    normalized = normalize_semantic_naming_path(change_scope)
    slug = normalized.rsplit('/', 1)[-1].lower()
    allowed_tokens, allowed_patterns = _allowed_exception_tokens(
        normalized, allow_exceptions=allow_exceptions
    )

    token = _match_forbidden_token(slug)
    if token is not None and token not in allowed_tokens:
        issues.append(f'{normalized}/: forbidden unstable token "{token}" in change folder name')

    pattern_match = _match_forbidden_pattern(slug)
    if pattern_match is not None:
        name, matched_text = pattern_match
        if name not in allowed_patterns:
            issues.append(
                f'{normalized}/: forbidden semantic shell "{matched_text}" in change folder name ({name})'
            )
    return issues


def _exception_subject_text(path: str, *, root: Path) -> str:
    normalized = normalize_semantic_naming_path(path)
    candidate = root / normalized
    change_scope = _change_scope_from_path(normalized)
    if candidate.is_dir():
        return normalized.rsplit('/', 1)[-1].lower()
    if change_scope:
        return change_scope.rsplit('/', 1)[-1].lower()
    if candidate.suffix.lower() == '.md':
        return Path(normalized).stem.lower()
    return Path(normalized).name.lower()


def _declared_exception_coverage_issues(
    normalized: str,
    entry: object,
    *,
    token_hits: Set[str],
    pattern_hits: Set[str],
) -> List[str]:
    issues: List[str] = []
    for token in _exception_tokens(entry):
        if token not in token_hits:
            issues.append(
                f'Semantic naming exception declares token "{token}" not present in current name: {normalized}'
            )
    for pattern_name in _exception_patterns(entry):
        if pattern_name not in pattern_hits:
            issues.append(
                f'Semantic naming exception declares pattern "{pattern_name}" not present in current name: {normalized}'
            )
    return issues


def _missing_exception_coverage_issues(
    normalized: str,
    entry: object,
    *,
    token_hits: Set[str],
    pattern_hits: Set[str],
) -> List[str]:
    issues: List[str] = []
    for token in sorted(token_hits):
        if token not in _exception_tokens(entry):
            issues.append(
                f'Semantic naming exception is missing token "{token}" for current name: {normalized}'
            )
    for pattern_name in sorted(pattern_hits):
        if pattern_name not in _exception_patterns(entry):
            issues.append(
                f'Semantic naming exception is missing pattern "{pattern_name}" for current name: {normalized}'
            )
    return issues


def _exception_inventory_issues(root: Path, normalized: str, entry: object) -> List[str]:
    target = root / normalized
    if not target.exists():
        return [f'Semantic naming exception path not found: {normalized}']

    issues = [
        f'Semantic naming exception is incomplete for {normalized}: {issue}'
        for issue in collect_semantic_naming_issues(root, targets=(normalized,))
    ]
    change_slug = _exception_change_slug(entry)
    if not _active_change_path(root, change_slug).is_dir():
        issues.append(
            f'Semantic naming exception change slug not found under openspec/changes for {normalized}: {change_slug}'
        )

    raw_issues = collect_semantic_naming_issues(
        root,
        targets=(normalized,),
        allow_exceptions=False,
    )
    if not raw_issues:
        issues.append(f'Semantic naming exception is stale and no longer needed: {normalized}')
        return issues

    subject = _exception_subject_text(normalized, root=root)
    token_hits = set(_find_forbidden_tokens(subject))
    pattern_hits = set(_find_forbidden_patterns(subject))
    issues.extend(
        _declared_exception_coverage_issues(
            normalized,
            entry,
            token_hits=token_hits,
            pattern_hits=pattern_hits,
        )
    )
    issues.extend(
        _missing_exception_coverage_issues(
            normalized,
            entry,
            token_hits=token_hits,
            pattern_hits=pattern_hits,
        )
    )
    return issues


def _exception_tokens(entry: object) -> Tuple[str, ...]:
    value = getattr(entry, 'tokens', ())
    return tuple(str(item) for item in value) if isinstance(value, (list, tuple)) else ()


def _exception_patterns(entry: object) -> Tuple[str, ...]:
    value = getattr(entry, 'patterns', ())
    return tuple(str(item) for item in value) if isinstance(value, (list, tuple)) else ()


def _exception_change_slug(entry: object) -> str:
    return str(getattr(entry, 'change_slug', '') or '')


def _directory_target_issues(rel: str, *, allow_exceptions: bool) -> List[str]:
    normalized = normalize_semantic_naming_path(rel)
    issues: List[str] = []
    if _path_in_roots(normalized, SCAN_MARKDOWN_ROOTS) or _path_in_roots(
        normalized, SCAN_CODE_ROOTS
    ):
        issues.extend(_check_directory_name(normalized, allow_exceptions=allow_exceptions))
    change_scope = _change_scope_from_path(normalized)
    if change_scope:
        issues.extend(_check_change_scope(change_scope, allow_exceptions=allow_exceptions))
    return issues


def _file_parent_directory_issues(
    rel: str,
    *,
    allow_exceptions: bool,
    checked_directories: Set[str],
) -> List[str]:
    if not _path_in_roots(rel, SCAN_MARKDOWN_ROOTS) and not _path_in_roots(rel, SCAN_CODE_ROOTS):
        return []

    issues: List[str] = []
    for directory in _iter_parent_directories(rel):
        if directory in checked_directories or _should_skip_path(directory):
            continue
        checked_directories.add(directory)
        if _path_in_roots(directory, SCAN_MARKDOWN_ROOTS) or _path_in_roots(
            directory, SCAN_CODE_ROOTS
        ):
            issues.extend(_check_directory_name(directory, allow_exceptions=allow_exceptions))
    return issues


def _file_target_issues(path: Path, rel: str, *, allow_exceptions: bool) -> List[str]:
    if path.suffix.lower() == '.md' and _path_in_roots(rel, SCAN_MARKDOWN_ROOTS):
        return _check_markdown_filename(rel, allow_exceptions=allow_exceptions)
    if _path_in_roots(rel, SCAN_CODE_ROOTS):
        return _check_code_filename(rel)
    return []


def _change_scope_issues(
    rel: str,
    *,
    allow_exceptions: bool,
    checked_scopes: Set[str],
) -> List[str]:
    change_scope = _change_scope_from_path(rel)
    if not change_scope or change_scope in checked_scopes:
        return []
    checked_scopes.add(change_scope)
    return _check_change_scope(change_scope, allow_exceptions=allow_exceptions)


def _target_semantic_naming_issues(
    root: Path,
    rel: str,
    *,
    allow_exceptions: bool,
    checked_scopes: Set[str],
    checked_directories: Set[str],
) -> List[str]:
    path = root / rel
    if not path.exists() or _should_skip_path(rel):
        return []
    if path.is_dir():
        return _directory_target_issues(rel, allow_exceptions=allow_exceptions)

    issues = _file_parent_directory_issues(
        rel,
        allow_exceptions=allow_exceptions,
        checked_directories=checked_directories,
    )
    issues.extend(_file_target_issues(path, rel, allow_exceptions=allow_exceptions))
    issues.extend(
        _change_scope_issues(
            rel,
            allow_exceptions=allow_exceptions,
            checked_scopes=checked_scopes,
        )
    )
    return issues
