"""Path-resolution wrapper issue collection helpers.

Responsibility: collect redundant path-resolution wrapper violations from governed script surfaces.
Usage: import from package-owned CLI surfaces or focused runtime tests.
Boundary: repository issue collection only; no script bootstrap or terminal emission.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple
from typing import Union

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.paths.strings import relative_posix_path_or_empty
from di_effect_tooling.repo.policy.checks.allowlist_state import collect_existing_allowlist_entries
from di_effect_tooling.repo.policy.checks.allowlist_state import collect_stale_allowlist_issues

from ._resolution_wrappers.policy import PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPERS
from ._resolution_wrappers.policy import PATH_RESOLUTION_WRAPPER_EXCLUDE_PATHS
from ._resolution_wrappers.policy import PATH_RESOLUTION_WRAPPER_FAIL_ON_STALE_ALLOWLIST
from ._resolution_wrappers.policy import PATH_RESOLUTION_WRAPPER_RESOLVER_NAMES
from ._resolution_wrappers.policy import PATH_RESOLUTION_WRAPPER_SCAN_ROOTS
from ._resolution_wrappers.policy import PATH_RESOLUTION_WRAPPER_SCAN_SUFFIXES

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Path-resolution wrappers'
CHECK_HINT = 'call canonical resolver helpers directly and prune stale allowlist wrappers'
SCOPE_ROOTS = PATH_RESOLUTION_WRAPPER_SCAN_ROOTS
SUPPORTED_SUFFIXES = PATH_RESOLUTION_WRAPPER_SCAN_SUFFIXES
EXCLUDE_PATHS = frozenset(PATH_RESOLUTION_WRAPPER_EXCLUDE_PATHS)
RESOLVER_NAMES = frozenset(PATH_RESOLUTION_WRAPPER_RESOLVER_NAMES)
ALLOWED_WRAPPERS = frozenset(PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPERS)
FAIL_ON_STALE_ALLOWLIST = PATH_RESOLUTION_WRAPPER_FAIL_ON_STALE_ALLOWLIST

# ============================================================================
# Public API
# ============================================================================


def collect_path_resolution_wrapper_issues(root: Path) -> List[str]:
    """Collect redundant path-resolution wrapper issues."""
    existing_allowed_wrappers, issues = collect_existing_allowlist_entries(
        root,
        ALLOWED_WRAPPERS,
        resolve_entry_path=_wrapper_path,
        missing_issue=_render_missing_allowlist_wrapper_issue,
    )
    wrappers, wrapper_issues = _collect_wrappers(root)
    issues.extend(wrapper_issues)
    for wrapper in sorted(wrappers):
        if wrapper in existing_allowed_wrappers:
            continue
        issues.append(f'redundant_path_wrapper:{wrapper}')
    issues.extend(
        collect_stale_allowlist_issues(
            existing_allowed_wrappers,
            wrappers,
            fail_on_stale_allowlist=FAIL_ON_STALE_ALLOWLIST,
            resolve_entry_path=_wrapper_path,
            stale_issue=_render_stale_allowlist_wrapper_issue,
        )
    )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _wrapper_path(wrapper: str) -> str:
    return wrapper.split(':', 1)[0].strip()


def _render_missing_allowlist_wrapper_issue(wrapper: str) -> str:
    return f'missing_allowlist_wrapper_path:{wrapper}'


def _render_stale_allowlist_wrapper_issue(wrapper: str) -> str:
    return f'stale_allowlist_wrapper:{wrapper}'


def _collect_scope_paths(root: Path) -> List[Path]:
    found: Dict[str, Path] = {}
    for rel_root in SCOPE_ROOTS:
        base = root / rel_root
        if not base.exists():
            continue
        for path in iter_repo_paths_by_suffix(base, suffixes=SUPPORTED_SUFFIXES):
            rel = relative_posix_path_or_empty(root, path)
            if not rel or rel in EXCLUDE_PATHS:
                continue
            found.setdefault(rel, path)
    return [found[key] for key in sorted(found)]


def _may_contain_resolver_reference(text: str) -> bool:
    return any(name in text for name in RESOLVER_NAMES)


def _function_body_without_docstring(
    node: Union[ast.FunctionDef, ast.AsyncFunctionDef],
) -> List[ast.stmt]:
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
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return ''


def _parameter_names(
    node: Union[ast.FunctionDef, ast.AsyncFunctionDef],
) -> Optional[Set[str]]:
    args = node.args
    if args.vararg is not None or args.kwarg is not None:
        return None
    names = []
    names.extend(arg.arg for arg in getattr(args, 'posonlyargs', []))
    names.extend(arg.arg for arg in args.args)
    names.extend(arg.arg for arg in args.kwonlyargs)
    return set(names)


def _is_passthrough_call(call: ast.Call, params: Set[str]) -> bool:
    if not call.args and not call.keywords:
        return False
    for value in call.args:
        if not isinstance(value, ast.Name) or value.id not in params:
            return False
    for keyword in call.keywords:
        if keyword.arg is None:
            return False
        if not isinstance(keyword.value, ast.Name) or keyword.value.id not in params:
            return False
    return True


def _collect_wrappers(root: Path) -> Tuple[Set[str], List[str]]:
    wrappers: Set[str] = set()
    issues: List[str] = []
    for path in _collect_scope_paths(root):
        rel = relative_posix_path_or_empty(root, path)
        text = read_text(path, encoding='utf-8')
        if not _may_contain_resolver_reference(text):
            continue
        tree, parse_issue = _parse_wrapper_module(text, rel)
        if parse_issue is not None:
            issues.append(parse_issue)
            continue
        if tree is None:
            continue
        for node in tree.body:
            identifier = _resolve_wrapper_identifier(rel, node)
            if identifier is not None:
                wrappers.add(identifier)
    return wrappers, issues


def _parse_wrapper_module(text: str, rel: str) -> Tuple[Optional[ast.Module], Optional[str]]:
    try:
        return ast.parse(text), None
    except SyntaxError as exc:
        return None, 'parse_error:{}:{}:{}'.format(
            rel,
            int(exc.lineno or 1),
            str(exc.msg or 'syntax error'),
        )


def _resolve_wrapper_identifier(
    rel: str,
    node: ast.AST,
) -> Optional[str]:
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return None
    body = _function_body_without_docstring(node)
    if len(body) != 1:
        return None
    stmt = body[0]
    if not isinstance(stmt, ast.Return) or not isinstance(stmt.value, ast.Call):
        return None
    call = stmt.value
    if _resolver_name(call.func) not in RESOLVER_NAMES:
        return None
    params = _parameter_names(node)
    if not params or not _is_passthrough_call(call, params):
        return None
    return f'{rel}:{node.name}'
