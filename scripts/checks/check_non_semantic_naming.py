"""Block semantic naming drift and stale exception inventory."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Pattern
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_notice
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.check_reporting import emit_check_usage
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import resolve_diff_base
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.semantic_naming_policy import SEMANTIC_NAMING_EXCEPTIONS
from di_effect_tooling.repo.semantic_naming_policy import SEMANTIC_NAMING_FORBIDDEN_PATTERNS
from di_effect_tooling.repo.semantic_naming_policy import SEMANTIC_NAMING_FORBIDDEN_TOKENS
from di_effect_tooling.repo.semantic_naming_policy import SEMANTIC_NAMING_REGISTERED_SERIES_PREFIXES
from di_effect_tooling.repo.semantic_naming_policy import SEMANTIC_NAMING_SCAN_CHANGE_ROOTS
from di_effect_tooling.repo.semantic_naming_policy import SEMANTIC_NAMING_SCAN_CODE_ROOTS
from di_effect_tooling.repo.semantic_naming_policy import SEMANTIC_NAMING_SCAN_MARKDOWN_ROOTS
from di_effect_tooling.repo.semantic_naming_policy import SEMANTIC_NAMING_SERIES_PREFIX_PATTERN
from di_effect_tooling.repo.semantic_naming_policy import SEMANTIC_NAMING_SKIP_PREFIXES
from di_effect_tooling.repo.semantic_naming_policy import SEMANTIC_NAMING_SKIP_SEGMENTS

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_SCAN_ROOTS: Tuple[str, ...] = (
    *SEMANTIC_NAMING_SCAN_MARKDOWN_ROOTS,
    *SEMANTIC_NAMING_SCAN_CODE_ROOTS,
    *SEMANTIC_NAMING_SCAN_CHANGE_ROOTS,
)
FORBIDDEN_PATTERNS: Tuple[Tuple[str, Pattern[str]], ...] = tuple(
    (entry.name, re.compile(entry.regex, re.IGNORECASE))
    for entry in SEMANTIC_NAMING_FORBIDDEN_PATTERNS
)
SERIES_PREFIX_RE = re.compile(SEMANTIC_NAMING_SERIES_PREFIX_PATTERN, re.IGNORECASE)
REGISTERED_SERIES_PREFIXES = {
    entry.prefix: entry for entry in SEMANTIC_NAMING_REGISTERED_SERIES_PREFIXES
}
EXCEPTION_MAP = {entry.path: entry for entry in SEMANTIC_NAMING_EXCEPTIONS}

# ============================================================================
# Helpers
# ============================================================================


def _parse_args(argv: Optional[Sequence[str]] = None) -> Tuple[SimpleNamespace, int]:
    """Parse CLI arguments."""
    tokens = list(argv or [])
    args = SimpleNamespace(
        changed_only=False,
        base=None,
        head=None,
        paths=[],
    )
    if any(token in {'-h', '--help'} for token in tokens):
        emit_check_usage(
            'Semantic naming',
            usage=(
                'python -m scripts.checks.check_non_semantic_naming '
                '[--changed-only] [--base REF] [--head REF] [PATH ...]'
            ),
            description=(
                'Check governed file names, OpenSpec change slugs, and semantic naming exceptions.'
            ),
        )
        return args, 0

    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token == '--changed-only':
            args.changed_only = True
            index += 1
            continue
        if token in {'--base', '--head'}:
            if index + 1 >= len(tokens):
                emit_check_error(
                    'Semantic naming',
                    reason='missing value for option: {0}'.format(token),
                )
                return args, 2
            value = tokens[index + 1]
            if token == '--base':
                args.base = value
            else:
                args.head = value
            index += 2
            continue
        if token.startswith('-'):
            emit_check_error(
                'Semantic naming',
                reason='unsupported option: {0}'.format(token),
            )
            return args, 2
        args.paths.append(token)
        index += 1
    return args, 0


def _normalize_path(path: str) -> str:
    """Normalize one path to slash-separated repo-relative format."""
    rel = path.replace('\\', '/').strip()
    if rel.startswith('./'):
        return rel[2:]
    return rel


def _change_scope_from_path(path: str) -> str:
    """Return the canonical change directory for one repo-relative path.

    Args:
        path: Repo-relative path to inspect.

    Returns:
        str: Canonical change directory path, or an empty string outside change scope.
    """
    normalized = _normalize_path(path)
    parts = normalized.split('/')
    if len(parts) < 3 or parts[0] != 'openspec' or parts[1] != 'changes':
        return ''
    if parts[2] == 'archive':
        if len(parts) < 4:
            return ''
        return '/'.join(parts[:4])
    if parts[2] in {'README.md', 'template.md'}:
        return ''
    return '/'.join(parts[:3])


def _active_change_path(root: Path, change_slug: str) -> Path:
    """Return the active OpenSpec change directory for one change slug."""
    return root / 'openspec' / 'changes' / change_slug


def _path_in_roots(path: str, roots: Sequence[str]) -> bool:
    """Return whether one repo-relative path is under any configured root."""
    normalized = _normalize_path(path)
    return any(normalized == root or normalized.startswith(f'{root}/') for root in roots)


def _should_skip_path(path: str) -> bool:
    """Return whether one repo-relative path is outside semantic naming scope."""
    normalized = _normalize_path(path)
    if any(
        normalized == prefix or normalized.startswith(f'{prefix}/')
        for prefix in SEMANTIC_NAMING_SKIP_PREFIXES
    ):
        return True
    parts = normalized.split('/')
    return any(part in SEMANTIC_NAMING_SKIP_SEGMENTS for part in parts)


def _iter_default_files(root: Path) -> Sequence[str]:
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


def _resolve_targets(
    root: Path,
    *,
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
    paths: Sequence[str],
) -> Sequence[str]:
    """Resolve file targets for naming checks."""
    if paths:
        return sorted(
            {
                _normalize_path(path)
                for path in paths
                if path and (root / _normalize_path(path)).is_file()
            }
        )

    if changed_only:
        base_ref = resolve_diff_base(root, base)
        changed = git_changed_files(root, base_ref, head)
        if changed is None:
            emit_check_notice(
                'Semantic naming',
                notice='unable to resolve git diff; falling back to full scan',
            )
            return _iter_default_files(root)
        return sorted(
            {
                rel
                for rel in (_normalize_path(path) for path in changed)
                if rel and (root / rel).is_file()
            }
        )

    return _iter_default_files(root)


def _match_forbidden_token(text: str) -> Optional[str]:
    """Return first forbidden token found in one stem-like text."""
    tokens = [token for token in re.split(r'[^a-z0-9]+', text.lower()) if token]
    for token in SEMANTIC_NAMING_FORBIDDEN_TOKENS:
        if token in tokens:
            return token
    return None


def _find_forbidden_tokens(text: str) -> Tuple[str, ...]:
    """Return all forbidden tokens present in one stem-like text."""
    tokens = {token for token in re.split(r'[^a-z0-9]+', text.lower()) if token}
    return tuple(token for token in SEMANTIC_NAMING_FORBIDDEN_TOKENS if token in tokens)


def _match_forbidden_pattern(text: str) -> Optional[Tuple[str, str]]:
    """Return first forbidden pattern hit in one stem-like text."""
    for name, pattern in FORBIDDEN_PATTERNS:
        match = pattern.search(text)
        if match is not None:
            return name, match.group(0)
    return None


def _find_forbidden_patterns(text: str) -> Tuple[str, ...]:
    """Return all forbidden pattern names present in one stem-like text."""
    return tuple(name for name, pattern in FORBIDDEN_PATTERNS if pattern.search(text) is not None)


def _allowed_exception_tokens(
    path: str, *, allow_exceptions: bool = True
) -> Tuple[Tuple[str, ...], Tuple[str, ...]]:
    """Return allowed tokens and pattern names for one repo-relative path."""
    if not allow_exceptions:
        return (), ()
    entry = EXCEPTION_MAP.get(_normalize_path(path))
    if entry is None:
        return (), ()
    return entry.tokens, entry.patterns


def _iter_parent_directories(path: str) -> Tuple[str, ...]:
    """Return repo-relative parent directories for one path, nearest first."""
    normalized = _normalize_path(path)
    parent = Path(normalized).parent
    if str(parent) in {'', '.'}:
        return ()
    collected = []
    while str(parent) not in {'', '.'}:
        collected.append(parent.as_posix())
        parent = parent.parent
    return tuple(collected)


def _check_directory_name(path: str, *, allow_exceptions: bool = True) -> List[str]:
    """Return semantic naming issues for one governed directory path."""
    issues: List[str] = []
    normalized = _normalize_path(path)
    name = Path(normalized).name.lower()
    allowed_tokens, allowed_patterns = _allowed_exception_tokens(
        normalized, allow_exceptions=allow_exceptions
    )

    token = _match_forbidden_token(name)
    if token is not None and token not in allowed_tokens:
        issues.append(
            '{0}/: forbidden unstable token "{1}" in directory name'.format(
                normalized,
                token,
            )
        )

    pattern_match = _match_forbidden_pattern(name)
    if pattern_match is not None:
        pattern_name, matched_text = pattern_match
        if pattern_name not in allowed_patterns:
            issues.append(
                '{0}/: forbidden semantic shell "{1}" in directory name ({2})'.format(
                    normalized,
                    matched_text,
                    pattern_name,
                )
            )
    return issues


def _check_markdown_filename(path: str, *, allow_exceptions: bool = True) -> List[str]:
    """Return semantic naming issues for one governed Markdown file."""
    issues: List[str] = []
    normalized = _normalize_path(path)
    stem = Path(normalized).stem.lower()
    allowed_tokens, allowed_patterns = _allowed_exception_tokens(
        normalized, allow_exceptions=allow_exceptions
    )

    series_match = SERIES_PREFIX_RE.match(stem)
    if series_match is not None:
        prefix = series_match.group(1).lower()
        entry = REGISTERED_SERIES_PREFIXES.get(prefix)
        if entry is None:
            issues.append(
                '{0}: unregistered series prefix "{1}" in file name'.format(
                    normalized,
                    prefix,
                )
            )
        elif not any(
            normalized == root or normalized.startswith(f'{root}/') for root in entry.roots
        ):
            issues.append(
                '{0}: series prefix "{1}" is only allowed under {2}'.format(
                    normalized,
                    prefix,
                    ', '.join(entry.roots),
                )
            )

    token = _match_forbidden_token(stem)
    if token is not None and token not in allowed_tokens:
        issues.append(
            '{0}: forbidden unstable token "{1}" in file name'.format(
                normalized,
                token,
            )
        )

    pattern_match = _match_forbidden_pattern(stem)
    if pattern_match is not None:
        name, matched_text = pattern_match
        if name not in allowed_patterns:
            issues.append(
                '{0}: forbidden semantic shell "{1}" via pattern "{2}"'.format(
                    normalized,
                    matched_text,
                    name,
                )
            )

    return issues


def _check_code_filename(path: str) -> List[str]:
    """Return semantic naming issues for one code or automation file name."""
    issues: List[str] = []
    normalized = _normalize_path(path)
    filename = Path(normalized).name
    pattern_match = _match_forbidden_pattern(filename.lower())
    if pattern_match is None:
        return issues
    name, matched_text = pattern_match
    issues.append(
        '{0}: forbidden non-semantic shell "{1}" in file name ({2})'.format(
            normalized,
            matched_text,
            name,
        )
    )
    return issues


def _check_change_scope(change_scope: str, *, allow_exceptions: bool = True) -> List[str]:
    """Return semantic naming issues for one active change folder slug."""
    issues: List[str] = []
    normalized = _normalize_path(change_scope)
    slug = normalized.rsplit('/', 1)[-1].lower()
    allowed_tokens, allowed_patterns = _allowed_exception_tokens(
        normalized, allow_exceptions=allow_exceptions
    )

    token = _match_forbidden_token(slug)
    if token is not None and token not in allowed_tokens:
        issues.append(
            '{0}/: forbidden unstable token "{1}" in change folder name'.format(
                normalized,
                token,
            )
        )

    pattern_match = _match_forbidden_pattern(slug)
    if pattern_match is not None:
        name, matched_text = pattern_match
        if name not in allowed_patterns:
            issues.append(
                '{0}/: forbidden semantic shell "{1}" in change folder name ({2})'.format(
                    normalized,
                    matched_text,
                    name,
                )
            )
    return issues


def _exception_subject_text(path: str, *, root: Path) -> str:
    """Return the semantic subject text that one exception entry governs."""
    normalized = _normalize_path(path)
    candidate = root / normalized
    change_scope = _change_scope_from_path(normalized)
    if candidate.is_dir():
        return normalized.rsplit('/', 1)[-1].lower()
    if change_scope:
        return change_scope.rsplit('/', 1)[-1].lower()
    if candidate.suffix.lower() == '.md':
        return Path(normalized).stem.lower()
    return Path(normalized).name.lower()


def _validate_exception_inventory(root: Path) -> List[str]:
    """Return semantic naming policy drift errors for registered exceptions."""
    issues: List[str] = []
    for normalized, entry in sorted(EXCEPTION_MAP.items()):
        target = root / normalized
        if not target.exists():
            issues.append(f'Semantic naming exception path not found: {normalized}')
            continue

        active_issues = _collect_issues(root, targets=(normalized,))
        if active_issues:
            issues.extend(
                f'Semantic naming exception is incomplete for {normalized}: {issue}'
                for issue in active_issues
            )

        if not _active_change_path(root, entry.change_slug).is_dir():
            issues.append(
                'Semantic naming exception change slug not found under openspec/changes for {0}: {1}'.format(
                    normalized,
                    entry.change_slug,
                )
            )

        raw_issues = _collect_issues(root, targets=(normalized,), allow_exceptions=False)
        if not raw_issues:
            issues.append(f'Semantic naming exception is stale and no longer needed: {normalized}')
            continue

        subject = _exception_subject_text(normalized, root=root)
        token_hits = set(_find_forbidden_tokens(subject))
        pattern_hits = set(_find_forbidden_patterns(subject))

        for token in entry.tokens:
            if token not in token_hits:
                issues.append(
                    'Semantic naming exception declares token "{0}" not present in current name: {1}'.format(
                        token,
                        normalized,
                    )
                )
        for pattern_name in entry.patterns:
            if pattern_name not in pattern_hits:
                issues.append(
                    'Semantic naming exception declares pattern "{0}" not present in current name: {1}'.format(
                        pattern_name,
                        normalized,
                    )
                )
        for token in sorted(token_hits):
            if token not in entry.tokens:
                issues.append(
                    'Semantic naming exception is missing token "{0}" for current name: {1}'.format(
                        token,
                        normalized,
                    )
                )
        for pattern_name in sorted(pattern_hits):
            if pattern_name not in entry.patterns:
                issues.append(
                    'Semantic naming exception is missing pattern "{0}" for current name: {1}'.format(
                        pattern_name,
                        normalized,
                    )
                )
    return issues


def _collect_issues(
    root: Path, *, targets: Sequence[str], allow_exceptions: bool = True
) -> List[str]:
    """Collect semantic naming violations across governed surfaces."""
    issues: List[str] = []
    checked_scopes = set()
    checked_directories = set()
    for rel in sorted(set(targets)):
        path = root / rel
        if not path.exists():
            continue
        if _should_skip_path(rel):
            continue

        if path.is_dir():
            normalized = _normalize_path(rel)
            if _path_in_roots(normalized, SEMANTIC_NAMING_SCAN_MARKDOWN_ROOTS) or _path_in_roots(
                normalized, SEMANTIC_NAMING_SCAN_CODE_ROOTS
            ):
                issues.extend(_check_directory_name(normalized, allow_exceptions=allow_exceptions))
            change_scope = _change_scope_from_path(normalized)
            if change_scope:
                issues.extend(_check_change_scope(change_scope, allow_exceptions=allow_exceptions))
            continue

        if _path_in_roots(rel, SEMANTIC_NAMING_SCAN_MARKDOWN_ROOTS) or _path_in_roots(
            rel, SEMANTIC_NAMING_SCAN_CODE_ROOTS
        ):
            for directory in _iter_parent_directories(rel):
                if directory in checked_directories or _should_skip_path(directory):
                    continue
                checked_directories.add(directory)
                if _path_in_roots(directory, SEMANTIC_NAMING_SCAN_MARKDOWN_ROOTS) or _path_in_roots(
                    directory, SEMANTIC_NAMING_SCAN_CODE_ROOTS
                ):
                    issues.extend(
                        _check_directory_name(directory, allow_exceptions=allow_exceptions)
                    )

        if path.suffix.lower() == '.md' and _path_in_roots(
            rel, SEMANTIC_NAMING_SCAN_MARKDOWN_ROOTS
        ):
            issues.extend(_check_markdown_filename(rel, allow_exceptions=allow_exceptions))
        elif _path_in_roots(rel, SEMANTIC_NAMING_SCAN_CODE_ROOTS):
            issues.extend(_check_code_filename(rel))

        change_scope = _change_scope_from_path(rel)
        if not change_scope or change_scope in checked_scopes:
            continue
        checked_scopes.add(change_scope)
        issues.extend(_check_change_scope(change_scope, allow_exceptions=allow_exceptions))
    return issues


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    args, code = _parse_args(argv if argv is not None else sys.argv[1:])
    if code != 0:
        return code

    root = repo_root()
    issues = _validate_exception_inventory(root)
    targets = _resolve_targets(
        root,
        changed_only=bool(args.changed_only),
        base=args.base,
        head=args.head,
        paths=args.paths,
    )
    issues.extend(_collect_issues(root, targets=targets))
    if issues:
        emit_check_failure_report('Semantic naming', issues=issues)
        return 1

    emit_check_success('Semantic naming')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
