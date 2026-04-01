"""Fail on redundant wrappers around canonical compatibility authorities."""

# ruff: noqa: E402

# ============================================================================
# Imports
# ============================================================================

import ast
import sys
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple
from typing import Union

# Bootstrap repo package paths before importing repo modules so new local modules are visible even
# when an older di_effect_tooling wheel is installed in the environment.
REPO_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT_VALUE = str(REPO_ROOT)
if REPO_ROOT_VALUE not in sys.path:
    sys.path.insert(0, REPO_ROOT_VALUE)

from repo_path_bootstrap import bootstrap_repo_paths

BOOTSTRAP_REPO_PATHS = bootstrap_repo_paths(REPO_ROOT)

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.compat_capability_authority_policy import COMPAT_CAPABILITY_AUTHORITIES
from di_effect_tooling.repo.compat_capability_authority_policy import (
    COMPAT_CAPABILITY_AUTHORITY_ALLOWED_WRAPPER_FUNCTIONS,
)
from di_effect_tooling.repo.compat_capability_authority_policy import (
    COMPAT_CAPABILITY_AUTHORITY_EXCLUDE_PATHS,
)
from di_effect_tooling.repo.compat_capability_authority_policy import (
    COMPAT_CAPABILITY_AUTHORITY_FAIL_ON_STALE_ALLOWLIST,
)
from di_effect_tooling.repo.compat_capability_authority_policy import (
    COMPAT_CAPABILITY_AUTHORITY_SCAN_ROOTS,
)
from di_effect_tooling.repo.compat_capability_authority_policy import (
    COMPAT_CAPABILITY_AUTHORITY_SCAN_SUFFIXES,
)
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

CHECK_TITLE = 'Compat capability authority'
SCAN_ROOTS = COMPAT_CAPABILITY_AUTHORITY_SCAN_ROOTS
SCAN_SUFFIXES = COMPAT_CAPABILITY_AUTHORITY_SCAN_SUFFIXES
EXCLUDE_PATHS = frozenset(COMPAT_CAPABILITY_AUTHORITY_EXCLUDE_PATHS)
OWNER_PATHS = frozenset(
    path for authority in COMPAT_CAPABILITY_AUTHORITIES for path in authority.owner_paths
)
CANONICAL_TARGETS = {
    '{0}.{1}'.format(authority.canonical_module, symbol): authority.name
    for authority in COMPAT_CAPABILITY_AUTHORITIES
    for symbol in authority.canonical_symbols
}
ALLOWED_WRAPPER_FUNCTIONS = frozenset(COMPAT_CAPABILITY_AUTHORITY_ALLOWED_WRAPPER_FUNCTIONS)
FAIL_ON_STALE_ALLOWLIST = COMPAT_CAPABILITY_AUTHORITY_FAIL_ON_STALE_ALLOWLIST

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
            if not rel or rel in EXCLUDE_PATHS or rel in OWNER_PATHS:
                continue
            found.setdefault(rel, path)
    return [found[key] for key in sorted(found)]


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


def _import_aliases(node: Union[ast.Import, ast.ImportFrom]) -> Dict[str, str]:
    """Return alias bindings introduced by one import statement."""
    aliases: Dict[str, str] = {}
    if isinstance(node, ast.Import):
        for alias in node.names:
            module = str(alias.name or '').strip()
            if not module:
                continue
            local_name = str(alias.asname or '').strip()
            if local_name:
                aliases[local_name] = module
                continue
            root_name = module.split('.', 1)[0]
            aliases[root_name] = root_name
        return aliases

    if node.level and node.level > 0:
        return aliases
    module = str(node.module or '').strip()
    if not module:
        return aliases
    for alias in node.names:
        symbol = str(alias.name or '').strip()
        if not symbol or symbol == '*':
            continue
        local_name = str(alias.asname or symbol).strip()
        if not local_name:
            continue
        aliases[local_name] = '{0}.{1}'.format(module, symbol)
    return aliases


def _module_aliases(tree: ast.AST) -> Dict[str, str]:
    """Return module-level import aliases for one parsed module."""
    aliases: Dict[str, str] = {}
    for node in getattr(tree, 'body', ()):
        if not isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        aliases.update(_import_aliases(node))
    return aliases


def _resolve_dotted_name(node: ast.AST, aliases: Dict[str, str]) -> str:
    """Resolve a Name or Attribute node to a dotted target string."""
    if isinstance(node, ast.Name):
        return aliases.get(node.id, node.id)
    if isinstance(node, ast.Attribute):
        parent = _resolve_dotted_name(node.value, aliases)
        if not parent:
            return ''
        return '{0}.{1}'.format(parent, node.attr)
    return ''


def _extract_call(stmt: ast.Return) -> Optional[ast.Call]:
    """Return a call expression from a return statement when present."""
    value = stmt.value
    if isinstance(value, ast.Call):
        return value
    if isinstance(value, ast.Await) and isinstance(value.value, ast.Call):
        return value.value
    return None


def _module_function_names(tree: ast.AST) -> Set[str]:
    """Return module-level function names for one parsed module."""
    names: Set[str] = set()
    for node in getattr(tree, 'body', ()):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        names.add(node.name)
    return names


def _forward_signature(
    node: Union[ast.FunctionDef, ast.AsyncFunctionDef],
) -> Tuple[Tuple[str, ...], int, Tuple[str, ...], str, str]:
    """Return the function parameter forwarding model."""
    args = node.args
    posonly = tuple(arg.arg for arg in getattr(args, 'posonlyargs', ()))
    pos_or_kw = tuple(arg.arg for arg in args.args)
    kwonly = tuple(arg.arg for arg in args.kwonlyargs)
    vararg = args.vararg.arg if args.vararg is not None else ''
    kwarg = args.kwarg.arg if args.kwarg is not None else ''
    return posonly + pos_or_kw, len(posonly), kwonly, vararg, kwarg


def _is_passthrough_call(
    node: Union[ast.FunctionDef, ast.AsyncFunctionDef],
    call: ast.Call,
) -> bool:
    """Return whether call forwards every parameter unchanged."""
    positional, posonly_count, kwonly, vararg, kwarg = _forward_signature(node)
    positional_set = set(positional)
    kwonly_set = set(kwonly)
    used: Set[str] = set()
    positional_index = 0
    saw_vararg = False
    saw_kwarg = False

    for value in call.args:
        if isinstance(value, ast.Starred):
            if not vararg or saw_vararg or positional_index != len(positional):
                return False
            if not isinstance(value.value, ast.Name) or value.value.id != vararg:
                return False
            used.add(vararg)
            saw_vararg = True
            continue
        if positional_index >= len(positional):
            return False
        expected = positional[positional_index]
        if not isinstance(value, ast.Name) or value.id != expected:
            return False
        used.add(expected)
        positional_index += 1

    for kw in call.keywords:
        if kw.arg is None:
            if not kwarg or saw_kwarg:
                return False
            if not isinstance(kw.value, ast.Name) or kw.value.id != kwarg:
                return False
            used.add(kwarg)
            saw_kwarg = True
            continue
        if kw.arg in used:
            return False
        if kw.arg in positional[:posonly_count]:
            return False
        if kw.arg not in positional_set and kw.arg not in kwonly_set:
            return False
        if not isinstance(kw.value, ast.Name) or kw.value.id != kw.arg:
            return False
        used.add(kw.arg)

    expected = set(positional) | kwonly_set
    if vararg:
        expected.add(vararg)
    if kwarg:
        expected.add(kwarg)
    return used == expected


def _function_passthrough_target(
    node: Union[ast.FunctionDef, ast.AsyncFunctionDef],
    *,
    module_aliases: Dict[str, str],
    module_function_names: Set[str],
) -> str:
    """Return passthrough target for a redundant wrapper function, else empty string."""
    body = _function_body_without_docstring(node)
    if not body or not isinstance(body[-1], ast.Return):
        return ''
    aliases = dict(module_aliases)
    for stmt in body[:-1]:
        if not isinstance(stmt, (ast.Import, ast.ImportFrom)):
            return ''
        aliases.update(_import_aliases(stmt))
    call = _extract_call(body[-1])
    if call is None:
        return ''
    if not _is_passthrough_call(node, call):
        return ''
    if isinstance(call.func, ast.Name) and call.func.id in module_function_names:
        return call.func.id
    return _resolve_dotted_name(call.func, aliases)


def _resolve_wrapper_target(
    name: str,
    passthrough_targets: Dict[str, str],
    *,
    resolving: Optional[Set[str]] = None,
) -> str:
    """Resolve a wrapper chain to its canonical target when possible."""
    target = passthrough_targets.get(name, '')
    if not target:
        return ''
    if target in CANONICAL_TARGETS:
        return target
    if target not in passthrough_targets:
        return ''
    active = set() if resolving is None else set(resolving)
    if name in active:
        return ''
    active.add(name)
    return _resolve_wrapper_target(target, passthrough_targets, resolving=active)


def _collect_wrappers(root: Path) -> Tuple[Dict[str, str], List[str]]:
    """Collect redundant wrapper identifiers and parse errors."""
    wrappers: Dict[str, str] = {}
    issues: List[str] = []
    for path in _iter_scan_paths(root):
        rel = _normalize_rel(root, path)
        text = read_text(path, encoding='utf-8', errors='ignore')
        if text.startswith('\ufeff'):
            text = text.lstrip('\ufeff')
        try:
            tree = ast.parse(text, filename=rel)
        except SyntaxError as exc:
            issues.append(
                'parse_error:{0}:{1}:{2}'.format(
                    rel,
                    int(exc.lineno or 1),
                    str(exc.msg or 'syntax error'),
                )
            )
            continue
        aliases = _module_aliases(tree)
        function_names = _module_function_names(tree)
        passthrough_targets: Dict[str, str] = {}
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            target = _function_passthrough_target(
                node,
                module_aliases=aliases,
                module_function_names=function_names,
            )
            if target:
                passthrough_targets[node.name] = target
        for name in sorted(passthrough_targets):
            target = _resolve_wrapper_target(name, passthrough_targets)
            if not target:
                continue
            wrappers['{0}:{1}'.format(rel, name)] = target
    return wrappers, issues


def _collect_issues(root: Path) -> List[str]:
    """Collect compat capability authority violations."""
    wrappers, issues = _collect_wrappers(root)
    for wrapper, target in sorted(wrappers.items()):
        if wrapper in ALLOWED_WRAPPER_FUNCTIONS:
            continue
        issues.append('redundant_capability_wrapper:{0}->{1}'.format(wrapper, target))
    if FAIL_ON_STALE_ALLOWLIST:
        for wrapper in sorted(ALLOWED_WRAPPER_FUNCTIONS):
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
            CHECK_TITLE,
            issues=issues,
            hint='call canonical compat or approved shim authorities directly and prune '
            'wrapper allowlists',
        )
        return 1
    emit_check_success(CHECK_TITLE)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
