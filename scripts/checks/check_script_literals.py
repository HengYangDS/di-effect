"""Fail if hard-coded script literals appear in repo files."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_notice
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.script_literals_policy import SCRIPT_LITERALS_ALLOWED_PATHS
from di_effect_tooling.repo.script_literals_policy import SCRIPT_LITERALS_KEY_PATTERNS
from di_effect_tooling.repo.script_literals_policy import SCRIPT_LITERALS_PATH_PATTERNS
from di_effect_tooling.repo.script_literals_policy import SCRIPT_LITERALS_SCAN_SUFFIXES

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

SCAN_SUFFIXES = SCRIPT_LITERALS_SCAN_SUFFIXES
SCAN_SUFFIX_SET = frozenset(suffix.lower() for suffix in SCAN_SUFFIXES)
ALLOWED_PATHS = frozenset(SCRIPT_LITERALS_ALLOWED_PATHS)
PATTERNS = SCRIPT_LITERALS_KEY_PATTERNS + SCRIPT_LITERALS_PATH_PATTERNS

# ============================================================================
# Helpers
# ============================================================================


def _iter_scan_paths(root: Path) -> Iterable[Path]:
    """Iterate scan paths."""
    return iter_repo_paths_by_suffix(root, suffixes=SCAN_SUFFIXES)


def _parse_args(argv: Sequence[str]) -> SimpleNamespace:
    """Parse CLI args."""
    args = SimpleNamespace(changed_only=False, base=None, head=None, paths=[])
    index = 0
    tokens = [token for token in argv if token]
    while index < len(tokens):
        token = tokens[index]
        if token == '--changed-only':
            args.changed_only = True
            index += 1
            continue
        if token in {'--base', '--head'}:
            if index + 1 >= len(tokens):
                raise SystemExit(f'Missing value for option: {token}')
            value = tokens[index + 1]
            if token == '--base':
                args.base = value
            else:
                args.head = value
            index += 2
            continue
        if token.startswith('-'):
            raise SystemExit(f'Unsupported argument: {token}')
        args.paths.append(token)
        index += 1
    return args


def _resolve_input_path(root: Path, raw: str) -> Optional[Path]:
    """Resolve one user-provided path to an absolute path."""
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = root / candidate
    try:
        return candidate.resolve()
    except OSError:
        return None


def _is_scan_suffix(path: Path) -> bool:
    """Return whether path suffix is in scan scope."""
    return path.suffix.lower() in SCAN_SUFFIX_SET


def _resolve_scan_paths(root: Path, args: SimpleNamespace) -> List[Path]:
    """Resolve scan paths from explicit args, changed-only scope, or full scan."""
    if args.paths:
        candidates = [_resolve_input_path(root, raw) for raw in args.paths]
    elif args.changed_only:
        changed = git_changed_files(
            root,
            args.base,
            args.head,
            include_untracked=False,
        )
        if changed is None:
            emit_check_notice(
                'Script literals',
                notice='unable to resolve git changed files; falling back to full scan',
            )
            candidates = list(_iter_scan_paths(root))
        else:
            candidates = [_resolve_input_path(root, rel) for rel in changed]
    else:
        candidates = list(_iter_scan_paths(root))

    resolved: List[Path] = []
    seen = set()
    for candidate in candidates:
        if candidate is None:
            continue
        if candidate in seen:
            continue
        seen.add(candidate)
        if not candidate.is_file():
            continue
        if not _is_scan_suffix(candidate):
            continue
        resolved.append(candidate)
    return resolved


def _is_allowed(path: Path, root: Path) -> bool:
    """Return whether allowed."""
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return False
    return rel in ALLOWED_PATHS


def _collect_path_issues(path: Path, root: Path) -> List[str]:
    """Collect path issues."""
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return []
    if rel in ALLOWED_PATHS:
        return []
    try:
        lines = read_text(path, encoding='utf-8-sig', errors='replace').splitlines()
    except OSError:
        return []
    issues: List[str] = []
    for idx, line in enumerate(lines, 1):
        for label, pattern in PATTERNS:
            if pattern.search(line):
                issues.append(f"{rel}:{idx} contains hard-coded '{label}'")
    return issues


# ============================================================================
# Main
# ============================================================================


def main(argv: Sequence[str] = ()) -> int:
    """CLI entrypoint."""
    args = _parse_args(list(argv) if argv else list(sys.argv[1:]))
    root = repo_root()
    offenders: List[str] = []
    for path in _resolve_scan_paths(root, args):
        if _is_allowed(path, root):
            continue
        offenders.extend(_collect_path_issues(path, root))

    if offenders:
        emit_check_failure_report(
            'Script literals',
            issues=offenders,
            hint='use resource.uri (res://) and resource pack entries instead of literal paths',
        )
        return 1

    emit_check_success('Script literals')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
