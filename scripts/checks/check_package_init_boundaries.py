#!/usr/bin/env python
"""Reject forwarding-style package ``__init__`` surfaces in package sources."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_notice
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.check_reporting import emit_check_usage
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.package_init_boundary_analysis import (
    MODULE_GETATTR_MESSAGE as _MODULE_GETATTR_MESSAGE,
)
from di_effect_tooling.repo.package_init_boundary_analysis import (
    NONEMPTY_ALL_MESSAGE as _NONEMPTY_ALL_MESSAGE,
)
from di_effect_tooling.repo.package_init_boundary_analysis import (
    PUBLIC_DEFINITION_MESSAGE as _PUBLIC_DEFINITION_MESSAGE,
)
from di_effect_tooling.repo.package_init_boundary_analysis import (
    SAME_PACKAGE_IMPORT_MESSAGE as _SAME_PACKAGE_IMPORT_MESSAGE,
)
from di_effect_tooling.repo.package_init_boundary_analysis import is_package_init_boundary_exempt
from di_effect_tooling.repo.package_init_boundary_analysis import scan_package_init_path
from di_effect_tooling.repo.packages import package_src_paths
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

MODULE_GETATTR_MESSAGE = _MODULE_GETATTR_MESSAGE
NONEMPTY_ALL_MESSAGE = _NONEMPTY_ALL_MESSAGE
PUBLIC_DEFINITION_MESSAGE = _PUBLIC_DEFINITION_MESSAGE
SAME_PACKAGE_IMPORT_MESSAGE = _SAME_PACKAGE_IMPORT_MESSAGE

# ============================================================================
# Helpers
# ============================================================================


def _parse_args(argv: Optional[Sequence[str]]) -> Tuple[SimpleNamespace, int]:
    """Parse CLI args."""
    tokens = list(argv or ())
    args = SimpleNamespace(
        changed_only=False,
        base=None,
        head=None,
        paths=[],
        help_requested=False,
    )
    if any(token in {'-h', '--help'} for token in tokens):
        emit_check_usage(
            'Package init boundary',
            usage=(
                'python -m scripts.checks.check_package_init_boundaries '
                '[--changed-only] [--base REF] [--head REF] [PATH ...]'
            ),
            description='Reject forwarding-style package __init__ surfaces in package sources.',
        )
        args.help_requested = True
        return args, 0

    unsupported: List[str] = []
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
                    'Package init boundary',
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
            unsupported.append(token)
            index += 1
            continue
        args.paths.append(token)
        index += 1

    if unsupported:
        emit_check_error(
            'Package init boundary',
            reason='unsupported option(s): {0}'.format(' '.join(sorted(set(unsupported)))),
        )
        return args, 2
    return args, 0


def _src_roots(root: Path) -> Tuple[Path, ...]:
    """Return package source roots."""
    return tuple(path.resolve() for path in package_src_paths(root))


def _path_under_root(path: Path, root: Path) -> bool:
    """Return whether path is under root."""
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return True


def _path_under_any_root(path: Path, roots: Sequence[Path]) -> bool:
    """Return whether path is under any package source root."""
    return any(_path_under_root(path, root) for root in roots)


def _rel_path(path: Path, root: Path) -> str:
    """Return one repo-relative POSIX path."""
    return path.resolve().relative_to(root.resolve()).as_posix()


def _is_exempt(rel_path: str) -> bool:
    """Return whether one path matches the policy exemption list."""
    return is_package_init_boundary_exempt(rel_path)


def _iter_all_targets(root: Path, src_roots: Sequence[Path]) -> List[Path]:
    """Return all tracked package ``__init__`` targets."""
    targets = []
    seen = set()
    for src_root in src_roots:
        for path in sorted(src_root.rglob('__init__.py')):
            rel_path = _rel_path(path, root)
            if rel_path in seen or _is_exempt(rel_path):
                continue
            seen.add(rel_path)
            targets.append(path.resolve())
    return targets


def _iter_explicit_targets(
    root: Path,
    src_roots: Sequence[Path],
    raw_paths: Sequence[str],
) -> List[Path]:
    """Return explicit package ``__init__`` targets."""
    targets = []
    seen = set()
    for raw_path in raw_paths:
        candidate = Path(raw_path)
        path = candidate if candidate.is_absolute() else (root / candidate)
        nested_paths = sorted(path.rglob('__init__.py')) if path.is_dir() else [path]
        for nested in nested_paths:
            if not nested.is_file() or nested.name != '__init__.py':
                continue
            if not _path_under_any_root(nested, src_roots):
                continue
            rel_path = _rel_path(nested, root)
            if rel_path in seen or _is_exempt(rel_path):
                continue
            seen.add(rel_path)
            targets.append(nested.resolve())
    return targets


def _resolve_targets(
    root: Path,
    src_roots: Sequence[Path],
    *,
    paths: Optional[Sequence[str]],
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
) -> List[Path]:
    """Resolve package ``__init__`` targets from explicit paths or git diff."""
    if paths:
        return _iter_explicit_targets(root, src_roots, paths)
    if not changed_only:
        return _iter_all_targets(root, src_roots)
    changed_files = git_changed_files(root, base, head)
    if changed_files is None:
        emit_check_notice(
            'Package init boundary',
            notice='unable to resolve git diff; falling back to full scan',
        )
        return _iter_all_targets(root, src_roots)
    return _iter_explicit_targets(root, src_roots, changed_files)


def _package_root_name(path: Path, src_roots: Sequence[Path]) -> str:
    """Return the top-level package name for one package ``__init__`` path."""
    resolved = path.resolve()
    for src_root in src_roots:
        try:
            relative = resolved.relative_to(src_root)
        except ValueError:
            continue
        if relative.parts:
            return relative.parts[0]
    message = 'path is not under a package src root: {0}'.format(path)
    raise ValueError(message)


def _scan_file(path: Path, *, package_root_name: str) -> List[Tuple[int, str]]:
    """Return package-init boundary issues for one file."""
    return scan_package_init_path(path, package_root_name=package_root_name)


def _collect_issues(
    root: Path,
    paths: Optional[Sequence[str]] = None,
    *,
    changed_only: bool = False,
    base: Optional[str] = None,
    head: Optional[str] = None,
) -> List[str]:
    """Collect package-init boundary issues."""
    src_roots = _src_roots(root)
    issues = []
    for path in _resolve_targets(
        root,
        src_roots,
        paths=paths,
        changed_only=changed_only,
        base=base,
        head=head,
    ):
        rel_path = _rel_path(path, root)
        package_root_name = _package_root_name(path, src_roots)
        for line_no, message in _scan_file(path, package_root_name=package_root_name):
            issues.append('{0}:{1}: {2}'.format(rel_path, line_no, message))
    return issues


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    args, code = _parse_args(argv if argv is not None else sys.argv[1:])
    if code != 0 or args.help_requested:
        return code
    issues = _collect_issues(
        repo_root(),
        args.paths or None,
        changed_only=bool(args.changed_only),
        base=args.base,
        head=args.head,
    )
    if issues:
        emit_check_failure_report(
            'Package init boundary',
            issues=issues,
            hint='use concrete module imports; keep package __init__.py files boundary-only',
        )
        return 1
    emit_check_success('Package init boundary')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
