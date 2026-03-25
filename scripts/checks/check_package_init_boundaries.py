#!/usr/bin/env python
"""Reject forwarding-style package ``__init__`` surfaces in package sources."""

# ============================================================================
# Imports
# ============================================================================

import ast
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.package_init_boundaries_policy import (
    PACKAGE_INIT_BOUNDARIES_EXEMPT_PATHS,
)
from di_effect_tooling.repo.package_init_boundaries_policy import (
    PACKAGE_INIT_BOUNDARIES_FORBID_MODULE_GETATTR,
)
from di_effect_tooling.repo.package_init_boundaries_policy import (
    PACKAGE_INIT_BOUNDARIES_FORBID_NONEMPTY_ALL,
)
from di_effect_tooling.repo.package_init_boundaries_policy import (
    PACKAGE_INIT_BOUNDARIES_FORBID_PUBLIC_DEFINITIONS,
)
from di_effect_tooling.repo.package_init_boundaries_policy import (
    PACKAGE_INIT_BOUNDARIES_FORBID_SAME_PACKAGE_IMPORTS,
)
from di_effect_tooling.repo.packages import package_src_paths
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

SAME_PACKAGE_IMPORT_MESSAGE = (
    'package __init__ must not import modules from the same package root; '
    'import concrete modules at call sites instead'
)
PUBLIC_DEFINITION_MESSAGE = (
    'package __init__ must not define public functions or classes; '
    'keep package boundaries declaration-only'
)
MODULE_GETATTR_MESSAGE = (
    'package __init__ must not define module-level __getattr__; '
    'use concrete submodule imports instead'
)
NONEMPTY_ALL_MESSAGE = (
    'package __init__ must not define non-empty __all__; '
    'package boundaries must not re-export symbols'
)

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
        emit_line(
            'Usage: python -m scripts.checks.check_package_init_boundaries '
            '[--changed-only] [--base REF] [--head REF] [PATH ...]'
        )
        emit_line('Reject forwarding-style package __init__ surfaces in package sources.')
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
            unsupported.append(token)
            index += 1
            continue
        args.paths.append(token)
        index += 1

    if unsupported:
        emit_line(f'Unsupported option(s): {" ".join(sorted(set(unsupported)))}', file=sys.stderr)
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
    candidate = Path(rel_path)
    return any(
        candidate.match(pattern) or rel_path == pattern
        for pattern in PACKAGE_INIT_BOUNDARIES_EXEMPT_PATHS
    )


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
        emit_line('Changed-only scope unavailable; scanning all package __init__.py files.')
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


def _all_assignments(tree: ast.Module) -> Iterable[Tuple[int, ast.AST]]:
    """Yield ``__all__`` assignments at module scope."""
    for node in tree.body:
        if isinstance(node, ast.Assign):
            if any(
                isinstance(target, ast.Name) and target.id == '__all__' for target in node.targets
            ):
                yield int(getattr(node, 'lineno', 1)), node.value
        elif isinstance(node, ast.AnnAssign):
            target = node.target
            if isinstance(target, ast.Name) and target.id == '__all__' and node.value is not None:
                yield int(getattr(node, 'lineno', 1)), node.value


def _is_nonempty_all(value_node: ast.AST) -> bool:
    """Return whether one ``__all__`` value is non-empty or dynamic."""
    try:
        value = ast.literal_eval(value_node)
    except Exception:  # noqa: BLE001
        return True
    if isinstance(value, (list, tuple, set, frozenset)):
        return bool(value)
    return bool(value)


def _same_package_import_lines(tree: ast.AST, package_root_name: str) -> List[int]:
    """Return line numbers of same-package imports."""
    lines = []
    prefix = package_root_name + '.'
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.level > 0:
                lines.append(int(getattr(node, 'lineno', 1)))
                continue
            module = str(node.module or '').strip()
            if module == package_root_name or module.startswith(prefix):
                lines.append(int(getattr(node, 'lineno', 1)))
        elif isinstance(node, ast.Import):
            if any(
                alias.name == package_root_name or alias.name.startswith(prefix)
                for alias in node.names
            ):
                lines.append(int(getattr(node, 'lineno', 1)))
    return sorted(set(lines))


def _scan_file(path: Path, *, package_root_name: str) -> List[Tuple[int, str]]:
    """Return package-init boundary issues for one file."""
    try:
        text = path.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        text = path.read_text(encoding='utf-8', errors='ignore')
    tree = ast.parse(text, filename=str(path))
    issues: List[Tuple[int, str]] = []

    if PACKAGE_INIT_BOUNDARIES_FORBID_SAME_PACKAGE_IMPORTS:
        for line_no in _same_package_import_lines(tree, package_root_name):
            issues.append((line_no, SAME_PACKAGE_IMPORT_MESSAGE))

    if PACKAGE_INIT_BOUNDARIES_FORBID_PUBLIC_DEFINITIONS:
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            if node.name == '__getattr__':
                continue
            if node.name.startswith('_'):
                continue
            issues.append((int(getattr(node, 'lineno', 1)), PUBLIC_DEFINITION_MESSAGE))

    if PACKAGE_INIT_BOUNDARIES_FORBID_MODULE_GETATTR:
        for node in tree.body:
            if (
                isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and node.name == '__getattr__'
            ):
                issues.append((int(getattr(node, 'lineno', 1)), MODULE_GETATTR_MESSAGE))

    if PACKAGE_INIT_BOUNDARIES_FORBID_NONEMPTY_ALL:
        for line_no, value_node in _all_assignments(tree):
            if _is_nonempty_all(value_node):
                issues.append((line_no, NONEMPTY_ALL_MESSAGE))

    return sorted(set(issues))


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
        emit_line('Package init boundary violations detected:')
        for issue in issues:
            emit_line('- {0}'.format(issue))
        emit_line('Use concrete module imports; keep package __init__.py files boundary-only.')
        return 1
    emit_line('Package init boundary check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
