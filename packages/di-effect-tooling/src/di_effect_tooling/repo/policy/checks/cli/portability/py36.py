"""Check Python 3.6 compatibility for repository Python files."""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
import sys
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple
from typing import cast

from typing_extensions import Protocol

import di_effect_tooling.repo.python_portability.py36_cache as py36_cache
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_check
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import base_ref_option
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import changed_only_option
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import head_ref_option
from di_effect_tooling.cli.runtime_support.contracts.targets import TARGETS_FILE_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.git.commands.changes import resolve_diff_base
from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_SCAN_ROOTS
from di_effect_tooling.repo.layout.githooks import is_extensionless_githook_entrypoint_path
from di_effect_tooling.repo.paths.packages import package_src_paths
from di_effect_tooling.repo.python.target_files import apply_scoped_target_paths
from di_effect_tooling.repo.python_ast.files import iter_repo_python_paths
from di_effect_tooling.repo.python_portability.py36 import PY36_COMPAT_ALLOWED_FUNCTION_CALL_PATHS
from di_effect_tooling.repo.python_portability.py36 import PY36_COMPAT_DEFAULT_BASE
from di_effect_tooling.repo.python_portability.py36 import (
    PY36_COMPAT_DISALLOWED_ANNOTATION_GENERICS,
)
from di_effect_tooling.repo.python_portability.py36 import PY36_COMPAT_DISALLOWED_ANNOTATION_TARGETS
from di_effect_tooling.repo.python_portability.py36 import PY36_COMPAT_DISALLOWED_FUNCTION_CALLS
from di_effect_tooling.repo.python_portability.py36 import (
    PY36_COMPAT_DISALLOWED_FUNCTION_KEYWORD_CALLS,
)
from di_effect_tooling.repo.python_portability.py36 import PY36_COMPAT_DISALLOWED_METHOD_CALLS
from di_effect_tooling.repo.python_portability.py36 import (
    PY36_COMPAT_DISALLOWED_METHOD_KEYWORD_CALLS,
)
from di_effect_tooling.repo.python_portability.py36 import PY36_COMPAT_EXCLUDE_GLOBS
from di_effect_tooling.repo.python_portability.py36 import PY36_COMPAT_EXTRA_ROOTS
from di_effect_tooling.repo.python_portability.py36 import PY36_COMPAT_TYPING_BACKPORT_POLICY
from di_effect_tooling.repo.runtime.paths.globs import matches_any_path_glob
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Check Python 3.6 compatibility.', add_completion=False)

PATHS_ARGUMENT = typer.Argument(
    None,
    help='Python files or directories to scan.',
)

CHANGED_ONLY_OPTION = changed_only_option(
    'Scan only changed Python files under py36-compatible roots.'
)

BASE_OPTION = base_ref_option('Base git ref for --changed-only (defaults to resolved upstream).')

HEAD_OPTION = head_ref_option(
    'Head git ref for --changed-only (defaults to working tree when omitted).'
)

CACHE_ENV = py36_cache.CACHE_ENV

CACHE_PATH_ENV = py36_cache.CACHE_PATH_ENV

CACHE_VERSION = py36_cache.CACHE_VERSION

CACHE_KEY = py36_cache.CACHE_KEY

DEFAULT_CACHE_PATH = py36_cache.DEFAULT_CACHE_PATH


@app.command()
def run(
    ctx: typer.Context,
    paths: List[Path] = PATHS_ARGUMENT,
    changed_only: bool = CHANGED_ONLY_OPTION,
    base: Optional[str] = BASE_OPTION,
    head: Optional[str] = HEAD_OPTION,
    targets_file: Optional[Path] = TARGETS_FILE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Check Python 3.6 compatibility for selected files."""
    return run_local_prepared_command(
        locals(),
        post_prepare=apply_scoped_target_paths,
        runner=_run_py36_compat_check,
    )


# ============================================================================
# Public API
# ============================================================================


def compute_py36_compat_fingerprint(
    root: Path,
    *,
    paths: Optional[Sequence[Path]] = None,
    changed_only: bool = False,
    base: Optional[str] = None,
    head: Optional[str] = None,
) -> Optional[str]:
    """Compute the full-scope Python 3.6 compatibility cache fingerprint."""
    return py36_cache.compute_py36_compat_fingerprint(
        root,
        paths=paths,
        changed_only=changed_only,
        base=base,
        head=head,
    )


# ============================================================================
# Private Helpers
# ============================================================================


class _Py36CompatArgs(Protocol):
    paths: List[Path]
    changed_only: bool
    base: Optional[str]
    head: Optional[str]


class _AnnotationCompatScanVisitor(ast.NodeVisitor):
    def __init__(self) -> None:
        """Initialize an empty annotation compatibility scan."""
        self.has_future_annotations = False
        self.module_aliases: Dict[str, str] = {}
        self.imported_names: Dict[str, str] = {}
        self.local_protocol_generics: Set[str] = set()
        self.annotations: List[ast.AST] = []
        self.runtime_generic_expressions: List[ast.AST] = []
        self.runtime_calls: List[ast.Call] = []
        self.typing_backport_violations: List[Tuple[int, str]] = []
        self.module_annotated_assignments: List[Tuple[int, str]] = []
        self.global_names: Set[str] = set()
        self._function_depth = 0

    def visit_Import(self, node: ast.Import) -> None:
        _record_module_import_aliases(node, self.module_aliases)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if _records_future_annotations_import(node):
            self.has_future_annotations = True
            return
        self._record_typing_backport_import_violations(node)
        _record_imported_name_aliases(node, self.imported_names)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        self.annotations.append(node.annotation)
        if self._function_depth == 0 and isinstance(node.target, ast.Name):
            self.module_annotated_assignments.append((_node_line(node), node.target.id))
        self.generic_visit(node)

    def visit_Assign(self, node: ast.Assign) -> None:
        if isinstance(node.value, ast.Subscript):
            self.runtime_generic_expressions.append(node.value)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        self.runtime_calls.append(node)
        if isinstance(node.func, ast.Subscript):
            self.runtime_generic_expressions.append(node.func)
        if _is_typing_cast_call(node, self.module_aliases, self.imported_names) and node.args:
            first_arg = node.args[0]
            if isinstance(first_arg, ast.Subscript):
                self.runtime_generic_expressions.append(first_arg)
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._record_function_annotations(node)
        self._visit_function_body(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._record_function_annotations(node)
        self._visit_function_body(node)

    def visit_Global(self, node: ast.Global) -> None:
        self.global_names.update(node.names)
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        if _class_extends_protocol(node, self.module_aliases, self.imported_names):
            self.local_protocol_generics.add(node.name)
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if (
            node.attr in _DISALLOWED_TYPING_BACKPORT_SYMBOLS
            and _qualified_annotation_target(node, self.module_aliases, self.imported_names)
            == f'typing.{node.attr}'
        ):
            self.typing_backport_violations.append((_node_line(node), f'typing.{node.attr}'))
        self.generic_visit(node)

    def _record_function_annotations(self, node: ast.AST) -> None:
        returns = getattr(node, 'returns', None)
        if returns is not None:
            self.annotations.append(returns)
        args = getattr(node, 'args', None)
        if args is None:
            return
        arg_nodes = list(args.args) + list(args.kwonlyargs)
        if hasattr(args, 'posonlyargs'):
            arg_nodes.extend(args.posonlyargs)
        if args.vararg is not None:
            arg_nodes.append(args.vararg)
        if args.kwarg is not None:
            arg_nodes.append(args.kwarg)
        for arg in arg_nodes:
            if arg.annotation is not None:
                self.annotations.append(arg.annotation)

    def _visit_function_body(self, node: ast.AST) -> None:
        self._function_depth += 1
        try:
            self.generic_visit(node)
        finally:
            self._function_depth -= 1

    def _record_typing_backport_import_violations(self, node: ast.ImportFrom) -> None:
        if node.level and node.level > 0:
            return
        if node.module != 'typing':
            return
        for alias in node.names:
            if alias.name == '*':
                self.typing_backport_violations.append((_node_line(node), 'typing.*'))
                continue
            if alias.name in _DISALLOWED_TYPING_BACKPORT_SYMBOLS:
                self.typing_backport_violations.append((_node_line(node), f'typing.{alias.name}'))


def _record_module_import_aliases(node: ast.Import, module_aliases: Dict[str, str]) -> None:
    for alias in node.names:
        alias_name = alias.asname or alias.name
        module_aliases[alias_name] = alias.name


def _records_future_annotations_import(node: ast.ImportFrom) -> bool:
    if node.module != '__future__':
        return False
    return any(alias.name == 'annotations' for alias in node.names)


def _record_imported_name_aliases(node: ast.ImportFrom, imported_names: Dict[str, str]) -> None:
    if node.level and node.level > 0:
        return
    if not node.module:
        return
    for alias in node.names:
        if alias.name == '*':
            continue
        alias_name = alias.asname or alias.name
        imported_names[alias_name] = f'{node.module}.{alias.name}'


def _qualified_annotation_target(
    node: ast.AST,
    module_aliases: Dict[str, str],
    imported_names: Dict[str, str],
) -> Optional[str]:
    if isinstance(node, ast.Name):
        return imported_names.get(node.id)
    if not isinstance(node, ast.Attribute):
        return None
    value = node.value
    if not isinstance(value, ast.Name):
        return None
    module_name = module_aliases.get(value.id)
    if module_name is None:
        return None
    return f'{module_name}.{node.attr}'


def _class_extends_protocol(
    node: ast.ClassDef,
    module_aliases: Dict[str, str],
    imported_names: Dict[str, str],
) -> bool:
    for base in node.bases:
        target_node = base.value if isinstance(base, ast.Subscript) else base
        target = _qualified_annotation_target(target_node, module_aliases, imported_names)
        if target in ('typing.Protocol', 'typing_extensions.Protocol'):
            return True
    return False


def _is_typing_cast_call(
    node: ast.Call,
    module_aliases: Dict[str, str],
    imported_names: Dict[str, str],
) -> bool:
    target = _qualified_annotation_target(node.func, module_aliases, imported_names)
    return target == 'typing.cast'


def _annotation_compat_issue(scan: _AnnotationCompatScanVisitor) -> Optional[str]:
    if scan.has_future_annotations:
        return 'from __future__ import annotations requires Python 3.7+'
    if (
        not _DISALLOWED_ANNOTATION_GENERIC_TARGETS
        and not _DISALLOWED_ANNOTATION_TARGETS
        and not _PEP585_BUILTIN_GENERICS
    ):
        return None
    for annotation in scan.annotations:
        issue = _annotation_node_compat_issue(
            annotation,
            module_aliases=scan.module_aliases,
            imported_names=scan.imported_names,
            local_protocol_generics=scan.local_protocol_generics,
            usage_label='runtime annotations',
        )
        if issue is not None:
            return issue
    for expression in scan.runtime_generic_expressions:
        issue = _annotation_node_compat_issue(
            expression,
            module_aliases=scan.module_aliases,
            imported_names=scan.imported_names,
            local_protocol_generics=scan.local_protocol_generics,
            inspect_string_annotations=False,
            usage_label='runtime expressions',
        )
        if issue is not None:
            return issue
    return None


def _runtime_call_compat_issue(scan: _AnnotationCompatScanVisitor, path: Path) -> Optional[str]:
    for call in scan.runtime_calls:
        issue = _function_keyword_call_compat_issue(
            call,
            scan.module_aliases,
            scan.imported_names,
            path=path,
        )
        if issue is not None:
            return issue
        issue = _method_call_compat_issue(call)
        if issue is not None:
            return issue
    return None


def _typing_backport_compat_issue(scan: _AnnotationCompatScanVisitor) -> Optional[str]:
    if not scan.typing_backport_violations:
        return None
    line, target = scan.typing_backport_violations[0]
    return (
        f'{target} must be imported from {_TYPING_BACKPORT_CANONICAL_MODULE} '
        f'for Python 3.6-compatible runtime (line {line})'
    )


def _global_annotation_compat_issue(scan: _AnnotationCompatScanVisitor) -> Optional[str]:
    if not scan.global_names:
        return None
    for line, name in scan.module_annotated_assignments:
        if name in scan.global_names:
            return (
                f'module variable annotation for global name {name!r} is unavailable '
                f'on Python 3.7 and earlier (line {line})'
            )
    return None


def _function_keyword_call_compat_issue(
    call: ast.Call,
    module_aliases: Dict[str, str],
    imported_names: Dict[str, str],
    *,
    path: Path,
) -> Optional[str]:
    target = _qualified_annotation_target(call.func, module_aliases, imported_names)
    if target is None:
        return None
    message = _DISALLOWED_FUNCTION_CALL_MESSAGES.get(target)
    if message is not None:
        if _function_call_allowed_on_path(target, path):
            return None
        return f'{message} (line {_node_line(call)})'
    for rule, message in _DISALLOWED_FUNCTION_KEYWORD_CALL_MESSAGES.items():
        function_name, keyword = rule
        if target == function_name and _call_has_keyword(call, keyword):
            if _function_call_allowed_on_path(target, path):
                return None
            return f'{message} (line {_node_line(call)})'
    return None


def _function_call_allowed_on_path(target: str, path: Path) -> bool:
    allowed_paths = _ALLOWED_FUNCTION_CALL_PATHS.get(target)
    if not allowed_paths:
        return False
    candidates = {_policy_path(path), path.as_posix().replace('\\', '/')}
    return bool(candidates.intersection(allowed_paths))


def _policy_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(repo_root().resolve()).as_posix()
    except ValueError:
        return path.as_posix().replace('\\', '/')


def _method_call_compat_issue(call: ast.Call) -> Optional[str]:
    if not isinstance(call.func, ast.Attribute):
        return None
    method_name = call.func.attr
    message = _DISALLOWED_METHOD_CALL_MESSAGES.get(method_name)
    if message is not None:
        return f'{message} (line {_node_line(call)})'
    for rule, message in _DISALLOWED_METHOD_KEYWORD_CALL_MESSAGES.items():
        rule_method_name, keyword = rule
        if method_name == rule_method_name and _call_has_keyword(call, keyword):
            return f'{message} (line {_node_line(call)})'
    return None


def _call_has_keyword(call: ast.Call, keyword: str) -> bool:
    return any(item.arg == keyword for item in call.keywords)


def _node_line(node: ast.AST) -> int:
    return int(getattr(node, 'lineno', 1))


def _collect_annotation_compat_scan(tree: ast.AST) -> _AnnotationCompatScanVisitor:
    scan = _AnnotationCompatScanVisitor()
    scan.visit(tree)
    return scan


def _annotation_node_compat_issue(
    annotation: ast.AST,
    *,
    module_aliases: Dict[str, str],
    imported_names: Dict[str, str],
    local_protocol_generics: Set[str],
    inspect_string_annotations: bool = True,
    usage_label: str = 'runtime annotations',
    line_override: Optional[int] = None,
) -> Optional[str]:
    for token in ast.walk(annotation):
        if inspect_string_annotations:
            string_issue = _string_annotation_compat_issue(
                token,
                module_aliases=module_aliases,
                imported_names=imported_names,
                local_protocol_generics=local_protocol_generics,
            )
            if string_issue is not None:
                return string_issue
        if isinstance(token, ast.BinOp) and isinstance(token.op, ast.BitOr):
            line = _annotation_line(token, annotation, line_override=line_override)
            return f'PEP 604 union annotations (X | Y) require Python 3.10+ (line {line})'
        target = _qualified_annotation_target(token, module_aliases, imported_names)
        if not isinstance(token, ast.Subscript):
            if target in _DISALLOWED_ANNOTATION_TARGETS:
                line = _annotation_line(token, annotation, line_override=line_override)
                return f'{target} is unavailable on Python 3.6 {usage_label} (line {line})'
            continue
        line = _annotation_line(token, annotation, line_override=line_override)
        if isinstance(token.value, ast.Name) and token.value.id in _PEP585_BUILTIN_GENERICS:
            return (
                f'PEP 585 built-in generic annotation {token.value.id}[...] '
                f'requires Python 3.9+ (line {line})'
            )
        if isinstance(token.value, ast.Name) and token.value.id in local_protocol_generics:
            return (
                f'local Protocol annotation {token.value.id}[...] is unavailable on '
                f'Python 3.6 {usage_label} (line {line})'
            )
        value_target = _qualified_annotation_target(token.value, module_aliases, imported_names)
        if value_target in _DISALLOWED_ANNOTATION_GENERIC_TARGETS:
            return f'{value_target}[...] is unavailable on Python 3.6 {usage_label} (line {line})'
    return None


def _string_annotation_compat_issue(
    token: ast.AST,
    *,
    module_aliases: Dict[str, str],
    imported_names: Dict[str, str],
    local_protocol_generics: Set[str],
) -> Optional[str]:
    text = _annotation_string_literal(token)
    if text is None or '[' not in text:
        return None
    try:
        parsed = ast.parse(text, filename='<annotation>', mode='eval')
    except SyntaxError:
        return None
    line = int(getattr(token, 'lineno', 1))
    return _annotation_node_compat_issue(
        parsed.body,
        module_aliases=module_aliases,
        imported_names=imported_names,
        local_protocol_generics=local_protocol_generics,
        inspect_string_annotations=False,
        line_override=line,
    )


def _annotation_string_literal(node: ast.AST) -> Optional[str]:
    if hasattr(node, 'value'):
        value = node.value
        return value if isinstance(value, str) else None
    legacy_value = getattr(node, 's', None)
    return legacy_value if isinstance(legacy_value, str) else None


def _annotation_line(token: ast.AST, annotation: ast.AST, *, line_override: Optional[int]) -> int:
    if line_override is not None:
        return line_override
    return int(getattr(token, 'lineno', getattr(annotation, 'lineno', 1)))


def _check_syntax_py36(path: Path) -> Optional[str]:
    try:
        text = read_text(path, encoding='utf-8')
    except UnicodeDecodeError:
        text = read_text(path, encoding='utf-8', errors='ignore')
    needs_annotation_scan = _source_needs_annotation_compat_scan(text)

    try:
        tree = _parse_py36_tree(text, filename=str(path))
    except SyntaxError as exc:
        return str(exc)

    scan = _collect_annotation_compat_scan(tree)
    issue = _global_annotation_compat_issue(scan)
    if issue is not None:
        return issue
    if needs_annotation_scan:
        issue = _annotation_compat_issue(scan)
        if issue is not None:
            return issue
    issue = _typing_backport_compat_issue(scan)
    if issue is not None:
        return issue
    return _runtime_call_compat_issue(scan, path)


def _source_needs_annotation_compat_scan(source: str) -> bool:
    if '__future__' in source and 'annotations' in source:
        return True
    if '|' in source:
        return True
    if _DISALLOWED_ANNOTATION_GENERIC_SOURCE_RE.search(source) is not None:
        return True
    if '[' not in source:
        return False
    if 'Protocol' in source:
        return True
    return _PEP585_BUILTIN_GENERIC_SOURCE_RE.search(source) is not None


def _parse_py36_tree(text: str, *, filename: str) -> ast.AST:
    if sys.version_info >= (3, 8):
        return ast.parse(text, filename=filename, feature_version=6)
    return ast.parse(text, filename=filename)


def _rule_tuple_mapping(pairs: Iterable[Tuple[str, Tuple[str, ...]]]) -> Dict[str, Set[str]]:
    return {key: set(values) for key, values in pairs}


def _keyword_rule_pair_mapping(pairs: Iterable[Tuple[str, str]]) -> Dict[Tuple[str, str], str]:
    values: Dict[Tuple[str, str], str] = {}
    for key, message in pairs:
        name, separator, keyword = key.partition(':')
        if not separator or not name or not keyword:
            continue
        values[(name, keyword)] = message
    return values


def _collect_targets(root: Path) -> List[Path]:
    targets: List[Path] = []
    seen = set()
    for path in package_src_paths(root):
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        targets.append(path)
    for extra in PY36_COMPAT_EXTRA_ROOTS:
        path = root / extra
        if not path.exists():
            continue
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        targets.append(path)
    return targets


def _normalize_changed_paths(changed: Iterable[str]) -> List[str]:
    normalized: List[str] = []
    seen = set()
    for item in changed:
        token = item.replace('\\', '/').strip()
        if token.startswith('./'):
            token = token[2:]
        if not token or token in seen:
            continue
        seen.add(token)
        normalized.append(token)
    return normalized


def _is_excluded(rel_path: str) -> bool:
    return matches_any_path_glob(rel_path, PY36_COMPAT_EXCLUDE_GLOBS)


def _path_under_roots(path: Path, roots: List[Path]) -> bool:
    for root in roots:
        try:
            path.relative_to(root.resolve())
            return True
        except ValueError:
            continue
    return False


def _resolve_changed_paths(
    root: Path,
    *,
    base: Optional[str],
    head: Optional[str],
) -> Optional[List[str]]:
    clean_base = (base or '').strip() or None
    clean_head = (head or '').strip() or None
    if clean_base is None and clean_head is None:
        return git_changed_files(root, base=None, head=None)
    if _POLICY_DIFF_BASE_FALLBACK is None:
        resolved_base = resolve_diff_base(root, clean_base, use_upstream=True)
    else:
        resolved_base = resolve_diff_base(
            root,
            clean_base,
            use_upstream=True,
            fallback=_POLICY_DIFF_BASE_FALLBACK,
        )
    return git_changed_files(root, base=resolved_base, head=clean_head)


def _iter_full_python_files(root: Path, targets: List[Path]) -> List[Path]:
    candidates = []
    seen = set()
    relative_dir_roots = []
    for target in targets:
        if target.is_dir():
            relative_dir_roots.append(target.resolve().relative_to(root.resolve()))
            continue
        rel = _format_violation_path(target.resolve(), root)
        if _is_excluded(rel):
            continue
        resolved = target.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        candidates.append(target)
    for path in iter_repo_python_paths(
        root,
        relative_dir_roots,
        include_extensionless_roots=GITHOOK_EXTENSIONLESS_SCAN_ROOTS,
    ):
        rel = _format_violation_path(path.resolve(), root)
        if _is_excluded(rel):
            continue
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        candidates.append(path)
    return candidates


def _iter_explicit_python_files(root: Path, paths: List[Path]) -> List[Path]:
    candidates = []
    seen = set()
    relative_dir_roots = []
    for raw in paths:
        _collect_explicit_python_path(root, raw, seen, candidates, relative_dir_roots)
    for path in iter_repo_python_paths(
        root,
        relative_dir_roots,
        include_extensionless_roots=GITHOOK_EXTENSIONLESS_SCAN_ROOTS,
    ):
        _append_python_candidate(root, path, seen, candidates)
    return candidates


def _collect_explicit_python_path(
    root: Path,
    raw: Path,
    seen: set,
    candidates: List[Path],
    relative_dir_roots: List[Path],
) -> None:
    resolved = raw.resolve()
    if not resolved.exists():
        return
    if resolved.is_dir():
        _append_relative_dir_root(root, resolved, relative_dir_roots)
        return
    _append_python_candidate(root, resolved, seen, candidates)


def _append_relative_dir_root(root: Path, resolved: Path, relative_dir_roots: List[Path]) -> None:
    try:
        relative_dir_roots.append(resolved.relative_to(root.resolve()))
    except ValueError:
        return


def _append_python_candidate(root: Path, path: Path, seen: set, candidates: List[Path]) -> None:
    resolved = path.resolve()
    rel = _format_violation_path(resolved, root)
    if _is_excluded(rel):
        return
    if not (resolved.suffix == '.py' or is_extensionless_githook_entrypoint_path(rel)):
        return
    if resolved in seen:
        return
    seen.add(resolved)
    candidates.append(path)


def _iter_python_files(
    root: Path,
    paths: Optional[List[Path]] = None,
    *,
    changed_only: bool = False,
    base: Optional[str] = None,
    head: Optional[str] = None,
) -> List[Path]:
    if paths:
        return _iter_explicit_python_files(root, paths)

    targets = _collect_targets(root)
    if changed_only:
        changed = _resolve_changed_paths(root, base=base, head=head)
        if changed is None:
            return []
        allowed_roots = [path.resolve() for path in targets]
        selected: List[Path] = []
        seen_selected = set()
        for rel in _normalize_changed_paths(changed):
            if not (rel.endswith('.py') or is_extensionless_githook_entrypoint_path(rel)):
                continue
            if _is_excluded(rel):
                continue
            path = (root / rel).resolve()
            if not path.is_file():
                continue
            if not _path_under_roots(path, allowed_roots):
                continue
            if path in seen_selected:
                continue
            seen_selected.add(path)
            selected.append(path)
        return selected

    return _iter_full_python_files(root, targets)


def _format_violation_path(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def _run_py36_compat_check(args: object) -> int:
    root = repo_root()
    parsed_args = cast(_Py36CompatArgs, args)
    if parsed_args.paths and parsed_args.changed_only:
        emit_check_error(
            'Python 3.6 compatibility',
            reason='--changed-only cannot be combined with explicit paths',
        )
        return 2

    def _run_check(_cache_state: object) -> int:
        candidates = _iter_python_files(
            root,
            parsed_args.paths,
            changed_only=bool(parsed_args.changed_only),
            base=parsed_args.base,
            head=parsed_args.head,
        )
        if not candidates:
            emit_check_skip('Python 3.6 compatibility', reason='no Python files to check')
            return 0

        violations: List[Tuple[Path, str]] = []
        for path in candidates:
            message = _check_syntax_py36(path)
            if message:
                violations.append((path, message))

        return emit_issue_check_outcome(
            'Python 3.6 compatibility',
            issues=[
                f'{_format_violation_path(path, root)}: {message}' for path, message in violations
            ],
            hint='use Python 3.6-compatible syntax and typing-based annotations in governed paths',
        )

    return run_fingerprint_check(
        title='Python 3.6 compatibility',
        root=root,
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        cache_version=CACHE_VERSION,
        cache_key=CACHE_KEY,
        fingerprint_provider=lambda: compute_py36_compat_fingerprint(
            root,
            paths=parsed_args.paths,
            changed_only=bool(parsed_args.changed_only),
            base=parsed_args.base,
            head=parsed_args.head,
        ),
        run_check=_run_check,
    )


# ============================================================================
# Module State
# ============================================================================

_PEP585_BUILTIN_GENERICS = {
    'list',
    'dict',
    'set',
    'tuple',
    'frozenset',
    'type',
}
_DISALLOWED_ANNOTATION_TARGETS = set(PY36_COMPAT_DISALLOWED_ANNOTATION_TARGETS)
_DISALLOWED_ANNOTATION_GENERIC_TARGETS = set(PY36_COMPAT_DISALLOWED_ANNOTATION_GENERICS)
_DISALLOWED_FUNCTION_CALL_MESSAGES = dict(PY36_COMPAT_DISALLOWED_FUNCTION_CALLS)
_ALLOWED_FUNCTION_CALL_PATHS = _rule_tuple_mapping(PY36_COMPAT_ALLOWED_FUNCTION_CALL_PATHS)
_DISALLOWED_FUNCTION_KEYWORD_CALL_MESSAGES = _keyword_rule_pair_mapping(
    PY36_COMPAT_DISALLOWED_FUNCTION_KEYWORD_CALLS
)
_DISALLOWED_METHOD_CALL_MESSAGES = dict(PY36_COMPAT_DISALLOWED_METHOD_CALLS)
_DISALLOWED_METHOD_KEYWORD_CALL_MESSAGES = _keyword_rule_pair_mapping(
    PY36_COMPAT_DISALLOWED_METHOD_KEYWORD_CALLS
)
_DISALLOWED_TYPING_BACKPORT_SYMBOLS = set(
    PY36_COMPAT_TYPING_BACKPORT_POLICY.disallowed_stdlib_symbols
)
_TYPING_BACKPORT_CANONICAL_MODULE = str(PY36_COMPAT_TYPING_BACKPORT_POLICY.canonical_module)
_PEP585_BUILTIN_GENERIC_SOURCE_RE = re.compile(
    r'\b(?:' + '|'.join(sorted(_PEP585_BUILTIN_GENERICS)) + r')\s*\['
)
_DISALLOWED_ANNOTATION_GENERIC_SOURCE_RE = re.compile(
    r'\b(?:'
    + '|'.join(
        sorted(
            re.escape(target.rsplit('.', 1)[-1])
            for target in _DISALLOWED_ANNOTATION_GENERIC_TARGETS
        )
    )
    + r')\b'
)
_POLICY_DIFF_BASE_FALLBACK = (PY36_COMPAT_DEFAULT_BASE,) if PY36_COMPAT_DEFAULT_BASE else None

# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
