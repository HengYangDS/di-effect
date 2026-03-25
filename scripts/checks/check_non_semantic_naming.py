"""Block non-semantic naming tokens in governed file names and change slugs."""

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

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.git.commands import resolve_diff_base
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_SCAN_ROOTS: Tuple[str, ...] = (
    'openspec/changes',
    'scripts',
)

FORBIDDEN_PATTERNS: Tuple[Pattern[str], ...] = (
    re.compile(r'\bplanning[0-9]{2}\b', re.IGNORECASE),
    re.compile(r'\bp[0-9]+-p[0-9]+\b', re.IGNORECASE),
    re.compile(r'\bp[0-9]+p[0-9]+\b', re.IGNORECASE),
)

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
        emit_line(
            'Usage: python -m scripts.checks.check_non_semantic_naming '
            '[--changed-only] [--base REF] [--head REF] [PATH ...]'
        )
        emit_line('Check governed file names and OpenSpec change slugs for non-semantic tokens.')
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
                emit_line(f'Missing value for option: {token}', file=sys.stderr)
                return args, 2
            value = tokens[index + 1]
            if token == '--base':
                args.base = value
            else:
                args.head = value
            index += 2
            continue
        if token.startswith('-'):
            emit_line(f'Unsupported option: {token}', file=sys.stderr)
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
            if '/__pycache__/' in f'/{rel}/':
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
            emit_line('Unable to resolve git diff for changed-only scope.', file=sys.stderr)
            return []
        return sorted(
            {
                rel
                for rel in (_normalize_path(path) for path in changed)
                if rel and (root / rel).is_file()
            }
        )

    return _iter_default_files(root)


def _match_forbidden_token(text: str) -> Optional[str]:
    """Return first forbidden token found in text."""
    for pattern in FORBIDDEN_PATTERNS:
        match = pattern.search(text)
        if match is not None:
            return match.group(0)
    return None


def _collect_issues(root: Path, *, targets: Sequence[str]) -> List[str]:
    """Collect non-semantic naming violations."""
    issues: List[str] = []
    checked_scopes = set()
    for rel in sorted(set(targets)):
        path = root / rel
        if not path.exists() or not path.is_file():
            continue

        token = _match_forbidden_token(path.name)
        if token is not None:
            issues.append('{0}: forbidden non-semantic token "{1}" in file name'.format(rel, token))

        change_scope = _change_scope_from_path(rel)
        if not change_scope or change_scope in checked_scopes:
            continue
        checked_scopes.add(change_scope)
        slug = change_scope.rsplit('/', 1)[-1]
        token = _match_forbidden_token(slug)
        if token is None:
            continue
        issues.append(
            '{0}/: forbidden non-semantic token "{1}" in change folder name'.format(
                change_scope,
                token,
            )
        )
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
    targets = _resolve_targets(
        root,
        changed_only=bool(args.changed_only),
        base=args.base,
        head=args.head,
        paths=args.paths,
    )
    issues = _collect_issues(root, targets=targets)
    if issues:
        emit_line('Non-semantic naming violations:')
        for issue in issues:
            emit_line(f'- {issue}')
        return 1

    emit_line('Non-semantic naming check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
