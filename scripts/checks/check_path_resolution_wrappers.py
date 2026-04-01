"""Fail on redundant path-resolution passthrough wrappers in scripts."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple
from typing import Union

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.path_resolution_wrappers_policy import (
    PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPERS,
)
from di_effect_tooling.repo.path_resolution_wrappers_policy import (
    PATH_RESOLUTION_WRAPPER_EXCLUDE_PATHS,
)
from di_effect_tooling.repo.path_resolution_wrappers_policy import (
    PATH_RESOLUTION_WRAPPER_FAIL_ON_STALE_ALLOWLIST,
)
from di_effect_tooling.repo.path_resolution_wrappers_policy import (
    PATH_RESOLUTION_WRAPPER_RESOLVER_NAMES,
)
from di_effect_tooling.repo.path_resolution_wrappers_policy import (
    PATH_RESOLUTION_WRAPPER_SCAN_ROOTS,
)
from di_effect_tooling.repo.path_resolution_wrappers_policy import (
    PATH_RESOLUTION_WRAPPER_SCAN_SUFFIXES,
)
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

_ = bootstrap_script(Path(__file__))

SCAN_ROOTS = PATH_RESOLUTION_WRAPPER_SCAN_ROOTS
SCAN_SUFFIXES = PATH_RESOLUTION_WRAPPER_SCAN_SUFFIXES
EXCLUDE_PATHS = frozenset(PATH_RESOLUTION_WRAPPER_EXCLUDE_PATHS)
RESOLVER_NAMES = frozenset(PATH_RESOLUTION_WRAPPER_RESOLVER_NAMES)
ALLOWED_WRAPPERS = frozenset(PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPERS)
FAIL_ON_STALE_ALLOWLIST = PATH_RESOLUTION_WRAPPER_FAIL_ON_STALE_ALLOWLIST

# ============================================================================
# Helpers
# ============================================================================


def _normalize_rel(root: Path, path: Path) -> str:
    """Return normalized repo-relative path string."""
    try:
        rel = path.relative_to(root)
    except ValueError:
        return ''
    return rel.as_posix()


def _iter_scan_paths(root: Path) -> List[Path]:
    """Collect scan target files from configured roots."""
    found: Dict[str, Path] = {}
    for rel_root in SCAN_ROOTS:
        base = root / rel_root
        if not base.exists():
            continue
        for path in iter_repo_paths_by_suffix(base, suffixes=SCAN_SUFFIXES):
            rel = _normalize_rel(root, path)
            if not rel or rel in EXCLUDE_PATHS:
                continue
            found.setdefault(rel, path)
    return [found[key] for key in sorted(found)]


def _may_need_wrapper_scan(text: str) -> bool:
    """Return whether source text can contain one governed resolver call."""
    return any(name in text for name in RESOLVER_NAMES)


def _function_body_without_docstring(
    node: Union[ast.FunctionDef, ast.AsyncFunctionDef],
) -> List[ast.stmt]:
    """Return function body excluding leading docstring expression."""
    body = list(node.body)
    if not body:
        return body
    first = body[0]
    if (
        isinstance(first, ast.Expr)
        and isinstance(first.value, ast.Constant)
        and isinstance(first.value.value, str)
    ):
        return body[1:]
    return body


def _resolver_name(func: ast.AST) -> str:
    """Return normalized function name token for call target."""
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return ''


def _parameter_names(
    node: Union[ast.FunctionDef, ast.AsyncFunctionDef],
) -> Optional[Set[str]]:
    """Return parameter names when wrapper signature is simple enough to analyze."""
    args = node.args
    if args.vararg is not None or args.kwarg is not None:
        return None
    names = []
    names.extend(arg.arg for arg in getattr(args, 'posonlyargs', []))
    names.extend(arg.arg for arg in args.args)
    names.extend(arg.arg for arg in args.kwonlyargs)
    return set(names)


def _is_passthrough_call(call: ast.Call, params: Set[str]) -> bool:
    """Return whether call forwards only direct parameter name references."""
    if not call.args and not call.keywords:
        return False
    for value in call.args:
        if not isinstance(value, ast.Name) or value.id not in params:
            return False
    for kw in call.keywords:
        if kw.arg is None:
            return False
        if not isinstance(kw.value, ast.Name) or kw.value.id not in params:
            return False
    return True


def _collect_wrappers(root: Path) -> Tuple[Set[str], List[str]]:
    """Collect redundant wrapper identifiers and parse errors."""
    wrappers: Set[str] = set()
    issues: List[str] = []
    for path in _iter_scan_paths(root):
        rel = _normalize_rel(root, path)
        text = read_text(path, encoding='utf-8', errors='ignore')
        if not _may_need_wrapper_scan(text):
            continue
        if text.startswith('\ufeff'):
            text = text.lstrip('\ufeff')
        try:
            tree = ast.parse(text)
        except SyntaxError as exc:
            issues.append(
                'parse_error:{0}:{1}:{2}'.format(
                    rel,
                    int(exc.lineno or 1),
                    str(exc.msg or 'syntax error'),
                )
            )
            continue
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            body = _function_body_without_docstring(node)
            if len(body) != 1:
                continue
            stmt = body[0]
            if not isinstance(stmt, ast.Return) or not isinstance(stmt.value, ast.Call):
                continue
            call = stmt.value
            if _resolver_name(call.func) not in RESOLVER_NAMES:
                continue
            params = _parameter_names(node)
            if not params:
                continue
            if not _is_passthrough_call(call, params):
                continue
            wrappers.add('{0}:{1}'.format(rel, node.name))
    return wrappers, issues


def _collect_issues(root: Path) -> List[str]:
    """Collect wrapper regression violations."""
    wrappers, issues = _collect_wrappers(root)
    for wrapper in sorted(wrappers):
        if wrapper in ALLOWED_WRAPPERS:
            continue
        issues.append('redundant_path_wrapper:{0}'.format(wrapper))
    if FAIL_ON_STALE_ALLOWLIST:
        for wrapper in sorted(ALLOWED_WRAPPERS):
            if wrapper in wrappers:
                continue
            issues.append('stale_allowlist_wrapper:{0}'.format(wrapper))
    return issues


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    _ = argv
    root = repo_root()
    issues = _collect_issues(root)
    if issues:
        emit_check_failure_report(
            'Path-resolution wrappers',
            issues=issues,
            hint='call canonical resolver helpers directly and prune stale allowlist wrappers',
        )
        return 1
    emit_check_success('Path-resolution wrappers')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
