"""Private text-boundary collector assembly.

Responsibility: collect direct text IO, line-read, and lossy decode drift issues.
Usage: imported by the public text-boundary collection surface only.
Boundary: internal AST visitor logic only; no CLI or report emission.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
from functools import lru_cache
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.python_ast.collectors import bind_governed_issue_collector
from di_effect_tooling.repo.python_ast.collectors import collect_visitor_issues
from di_effect_tooling.repo.python_ast.files import ParsedPythonModuleCache
from di_effect_tooling.repo.python_ast.resolution.calls import attribute_chain
from di_effect_tooling.repo.python_ast.resolution.calls import bind_direct_call_matcher
from di_effect_tooling.repo.python_ast.resolution.calls import call_keyword_names
from di_effect_tooling.repo.python_ast.resolution.calls import (
    resolve_direct_or_attribute_call_issue_label,
)
from di_effect_tooling.repo.python_ast.resolution.imports import bind_imported_symbol_alias_resolver
from di_effect_tooling.repo.python_ast.resolution.imports import (
    bind_projected_module_alias_resolver,
)
from di_effect_tooling.repo.python_ast.taint.assignment import SingleScopeAssignmentTrackingVisitor
from di_effect_tooling.repo.python_ast.taint.issues import IssueCollectingVisitor
from di_effect_tooling.repo.python_ast.taint.loop import SingleScopeLoopAssignmentTrackingVisitor
from di_effect_tooling.repo.python_ast.taint.targets import iter_target_names

from .policy import load_text_boundary_usage_policy

# ============================================================================
# Public API
# ============================================================================


def collect_repo_text_line_read_issues(
    root: Path,
    *,
    module_cache: Optional[ParsedPythonModuleCache] = None,
) -> List[str]:
    """Collect repo-side direct line-read issues."""
    state = _load_module_state()
    collector = bind_governed_issue_collector(
        collect_visitor_issues,
        rel_roots=state.repo_python_scope_roots,
        visitor_builder=lambda module: _TextLineReadVisitor(
            rel_path=module.rel_path_text,
            function_aliases=_text_read_function_aliases(module.tree),
            module_aliases=_text_io_module_aliases(module.tree),
        ),
        include_extensionless_roots=state.githook_python_scope_roots,
        allowed_paths=set(state.direct_line_read_allowed_paths),
        source_contains_all=('read_text', 'splitlines'),
    )
    return collector(root, module_cache=module_cache)


def collect_repo_direct_text_io_issues(
    root: Path,
    *,
    module_cache: Optional[ParsedPythonModuleCache] = None,
) -> List[str]:
    """Collect repo-side direct text IO issues."""
    state = _load_module_state()
    collector = bind_governed_issue_collector(
        collect_visitor_issues,
        rel_roots=state.repo_python_scope_roots,
        visitor_builder=lambda module: _DirectTextIoVisitor(
            rel_path=module.rel_path_text,
            text_io_module_aliases=_text_io_module_aliases(module.tree),
            loader_function_aliases=_text_module_loader_function_aliases(module.tree),
            loader_module_aliases=_hook_repo_loading_aliases(module.tree),
        ),
        include_extensionless_roots=state.githook_python_scope_roots,
        allowed_paths=set(state.direct_text_io_allowed_paths),
        source_contains_any=('read_text', 'write_text'),
    )
    return collector(root, module_cache=module_cache)


def collect_repo_direct_text_handle_open_issues(
    root: Path,
    *,
    module_cache: Optional[ParsedPythonModuleCache] = None,
) -> List[str]:
    """Collect repo-side direct text handle open issues."""
    state = _load_module_state()
    ignored_bases = set(state.text_handle_open_ignored_bases)
    text_keywords = set(state.text_handle_open_text_keywords)
    collector = bind_governed_issue_collector(
        collect_visitor_issues,
        rel_roots=state.repo_python_scope_roots,
        visitor_builder=lambda module: _CallIssueLabelVisitor(
            rel_path=module.rel_path_text,
            issue_label_resolver=lambda node: _direct_text_handle_open_issue_label(
                node,
                ignored_bases=ignored_bases,
                text_keywords=text_keywords,
            ),
        ),
        include_extensionless_roots=state.githook_python_scope_roots,
        allowed_paths=set(state.direct_text_handle_allowed_paths),
        source_contains_all=('open',),
        source_filter=_source_has_direct_open_call,
    )
    return collector(root, module_cache=module_cache)


def collect_repo_lossy_external_text_issues(
    root: Path,
    *,
    module_cache: Optional[ParsedPythonModuleCache] = None,
) -> List[str]:
    """Collect repo-side lossy external text issues."""
    state = _load_module_state()
    collector = bind_governed_issue_collector(
        collect_visitor_issues,
        rel_roots=state.repo_python_scope_roots,
        visitor_builder=lambda module: _CallIssueLabelVisitor(
            rel_path=module.rel_path_text,
            issue_label_resolver=_lossy_external_text_issue_label,
        ),
        include_extensionless_roots=state.githook_python_scope_roots,
        source_contains_all=('replace',),
    )
    return collector(root, module_cache=module_cache)


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _TextCollectorsModuleState:
    """One immutable text collector module-state snapshot."""

    repo_python_scope_roots: Tuple[Path, ...]
    githook_python_scope_roots: Tuple[Path, ...]
    direct_line_read_allowed_paths: Tuple[Path, ...]
    direct_text_io_allowed_paths: Tuple[Path, ...]
    direct_text_handle_allowed_paths: Tuple[Path, ...]
    text_handle_open_text_keywords: Tuple[str, ...]
    text_handle_open_ignored_bases: Tuple[str, ...]


@lru_cache(maxsize=1)
def _load_module_state() -> _TextCollectorsModuleState:
    policy = load_text_boundary_usage_policy()
    return _TextCollectorsModuleState(
        repo_python_scope_roots=policy.repo_python_scan_roots,
        githook_python_scope_roots=policy.githook_python_scan_roots,
        direct_line_read_allowed_paths=policy.direct_line_read_allowed_paths,
        direct_text_io_allowed_paths=policy.direct_text_io_allowed_paths,
        direct_text_handle_allowed_paths=policy.direct_text_handle_allowed_paths,
        text_handle_open_text_keywords=policy.text_handle_open_text_keywords,
        text_handle_open_ignored_bases=policy.text_handle_open_ignored_bases,
    )


def _source_has_any(source: str, tokens: Tuple[str, ...]) -> bool:
    return any(token in source for token in tokens)


def _source_has_all(source: str, tokens: Tuple[str, ...]) -> bool:
    return all(token in source for token in tokens)


def _source_has_direct_open_call(source: str) -> bool:
    return _DIRECT_TEXT_OPEN_CALL_RE.search(source) is not None


def _call_mode_value(node: ast.Call) -> Optional[str]:
    func = node.func
    position = 1
    if isinstance(func, ast.Attribute) and str(func.attr or '').strip() == 'open':
        position = 0
    if len(node.args) > position:
        positional_arg = node.args[position]
        if isinstance(positional_arg, ast.Constant):
            value = positional_arg.value
            if isinstance(value, str):
                return str(value)
    for keyword in node.keywords:
        if str(keyword.arg or '').strip() != 'mode':
            continue
        if not isinstance(keyword.value, ast.Constant):
            continue
        value = keyword.value.value
        if isinstance(value, str):
            return str(value)
    return None


def _is_text_handle_open_signature(
    node: ast.Call,
    *,
    text_keywords: Set[str],
) -> bool:
    keyword_names = call_keyword_names(node)
    if keyword_names & text_keywords:
        return True
    mode = _call_mode_value(node)
    if mode is not None:
        return 'b' not in mode and '|' not in mode
    if len(node.args) > 1 or 'mode' in keyword_names:
        return False
    return not ({'fileobj', 'opener'} & keyword_names)


def _direct_text_handle_open_issue_label(
    node: ast.AST,
    *,
    ignored_bases: Set[str],
    text_keywords: Set[str],
) -> Optional[str]:
    if not isinstance(node, ast.Call):
        return None
    func = node.func
    if isinstance(func, ast.Name):
        if str(func.id or '').strip() != 'open':
            return None
        return (
            _DIRECT_TEXT_HANDLE_OPEN_ISSUE
            if _is_text_handle_open_signature(node, text_keywords=text_keywords)
            else None
        )
    if not isinstance(func, ast.Attribute):
        return None
    if str(func.attr or '').strip() != 'open':
        return None
    if attribute_chain(func.value) in ignored_bases:
        return None
    if not _is_text_handle_open_signature(node, text_keywords=text_keywords):
        return None
    return _DIRECT_TEXT_HANDLE_PATH_OPEN_ISSUE


def _is_direct_line_read_call(
    node: ast.AST,
    *,
    function_aliases: Set[str],
    module_aliases: Set[str],
) -> Optional[str]:
    if not isinstance(node, ast.Call):
        return None
    if not isinstance(node.func, ast.Attribute):
        return None
    if str(node.func.attr or '').strip() != 'splitlines':
        return None
    inner = node.func.value
    return resolve_direct_or_attribute_call_issue_label(
        inner,
        function_aliases=function_aliases,
        module_aliases=module_aliases,
        attribute_name='read_text',
        alias_issue_label=_TEXT_LINE_READ_ISSUE,
        fallback_attribute_issue_label=_PATH_LINE_READ_ISSUE,
    )


def _tainted_line_read_issue_label_for_source_expr(
    node: ast.AST,
    *,
    function_aliases: Set[str],
    module_aliases: Set[str],
    tainted_names: Dict[str, str],
) -> Optional[str]:
    if isinstance(node, ast.Name):
        return tainted_names.get(str(node.id or '').strip())
    if isinstance(node, ast.Subscript):
        return _tainted_line_read_issue_label_for_source_expr(
            node.value,
            function_aliases=function_aliases,
            module_aliases=module_aliases,
            tainted_names=tainted_names,
        )
    return resolve_direct_or_attribute_call_issue_label(
        node,
        function_aliases=function_aliases,
        module_aliases=module_aliases,
        attribute_name='read_text',
        alias_issue_label=_TEXT_LINE_READ_TAINT_ISSUE,
        fallback_attribute_issue_label=_PATH_LINE_READ_TAINT_ISSUE,
    )


class _TextLineReadVisitor(SingleScopeLoopAssignmentTrackingVisitor[Dict[str, str]]):
    """Collect file-backed text splitlines drift issues, including taint chains."""

    def __init__(
        self,
        *,
        rel_path: str,
        function_aliases: Set[str],
        module_aliases: Set[str],
    ) -> None:
        super().__init__(rel_path=rel_path, initial_scope={}, copy_scope=dict)
        self._function_aliases = function_aliases
        self._module_aliases = module_aliases

    def _mark_targets(self, targets: Iterable[ast.AST], value: ast.AST) -> None:
        """Mark assignment targets tainted by file-backed text reads."""
        issue_label = _tainted_line_read_issue_label_for_source_expr(
            value,
            function_aliases=self._function_aliases,
            module_aliases=self._module_aliases,
            tainted_names=self.current_scope,
        )
        if issue_label is None:
            return
        scope = self.current_scope
        for target in targets:
            for name in iter_target_names(target):
                scope[name] = issue_label

    def visit_Call(self, node: ast.Call) -> None:
        direct_issue_label = _is_direct_line_read_call(
            node,
            function_aliases=self._function_aliases,
            module_aliases=self._module_aliases,
        )
        if direct_issue_label is not None:
            self._record_issue(
                lineno=node.lineno,
                issue_label=direct_issue_label,
            )
            self.generic_visit(node)
            return
        if (
            isinstance(node.func, ast.Attribute)
            and str(node.func.attr or '').strip() == 'splitlines'
        ):
            issue_label = _tainted_line_read_issue_label_for_source_expr(
                node.func.value,
                function_aliases=self._function_aliases,
                module_aliases=self._module_aliases,
                tainted_names=self.current_scope,
            )
            if issue_label is not None:
                self._record_issue(
                    lineno=node.lineno,
                    issue_label=issue_label,
                )
        self.generic_visit(node)


class _DirectTextIoVisitor(SingleScopeAssignmentTrackingVisitor[Set[str]]):
    """Collect direct text IO drift issues outside the canonical helper layer."""

    def __init__(
        self,
        *,
        rel_path: str,
        text_io_module_aliases: Set[str],
        loader_function_aliases: Set[str],
        loader_module_aliases: Set[str],
    ) -> None:
        super().__init__(rel_path=rel_path, initial_scope=set(), copy_scope=set)
        self._text_io_module_aliases = text_io_module_aliases
        self._loader_function_aliases = loader_function_aliases
        self._loader_module_aliases = loader_module_aliases

    def _mark_targets(self, targets: Iterable[ast.AST], value: ast.AST) -> None:
        """Mark names that resolve to the hook-side stdlib text module."""
        if not _text_module_loader_call_matcher(
            value,
            function_aliases=self._loader_function_aliases,
            module_aliases=self._loader_module_aliases,
        ):
            return
        scope = self.current_scope
        for target in targets:
            scope.update(iter_target_names(target))

    def _is_canonical_text_module_expr(self, node: ast.AST) -> bool:
        """Return whether one expression resolves to the canonical text IO module."""
        if _text_module_loader_call_matcher(
            node,
            function_aliases=self._loader_function_aliases,
            module_aliases=self._loader_module_aliases,
        ):
            return True
        base_name = attribute_chain(node)
        if not base_name:
            return False
        return base_name in self._text_io_module_aliases or base_name in self.current_scope

    def visit_Call(self, node: ast.Call) -> None:
        func = node.func
        if isinstance(func, ast.Attribute) and not self._is_canonical_text_module_expr(func.value):
            attr_name = str(func.attr or '').strip()
            if attr_name == 'read_text':
                self._record_issue(
                    lineno=node.lineno,
                    issue_label=_DIRECT_TEXT_READ_ISSUE,
                )
            elif attr_name == 'write_text':
                self._record_issue(
                    lineno=node.lineno,
                    issue_label=_DIRECT_TEXT_WRITE_ISSUE,
                )
        self.generic_visit(node)


class _CallIssueLabelVisitor(IssueCollectingVisitor):
    """Collect call issues from one local call-to-label resolver."""

    def __init__(
        self,
        *,
        rel_path: str,
        issue_label_resolver: Callable[[ast.AST], Optional[str]],
    ) -> None:
        super().__init__(rel_path=rel_path)
        self._issue_label_resolver = issue_label_resolver

    def visit_Call(self, node: ast.Call) -> None:
        issue_label = self._issue_label_resolver(node)
        if issue_label is not None:
            self._record_issue(
                lineno=node.lineno,
                issue_label=issue_label,
            )
        self.generic_visit(node)


def _call_uses_lossy_errors(node: ast.Call) -> bool:
    for keyword in node.keywords:
        if str(keyword.arg or '').strip() != 'errors':
            continue
        if isinstance(keyword.value, ast.Constant) and keyword.value.value == 'replace':
            return True
    return False


def _decode_call_uses_lossy_errors(node: ast.Call) -> bool:
    if not isinstance(node.func, ast.Attribute):
        return False
    if str(node.func.attr or '').strip() != 'decode':
        return False
    if len(node.args) > 1:
        value = node.args[1]
        if isinstance(value, ast.Constant) and value.value == 'replace':
            return True
    return _call_uses_lossy_errors(node)


def _lossy_external_text_issue_label(node: ast.AST) -> Optional[str]:
    if not isinstance(node, ast.Call):
        return None
    if _decode_call_uses_lossy_errors(node):
        return _LOSSY_BYTES_DECODE_ISSUE
    if _call_uses_lossy_errors(node):
        return _LOSSY_TEXT_ERRORS_ISSUE
    return None


# ============================================================================
# Module State
# ============================================================================

_TEXT_IO_MODULE = 'di_effect_stdlib.io.text'
_HOOK_REPO_LOADING_MODULE = '_hook.repo.loading'
_HOOK_REPO_LOADING_PACKAGE = '_hook.repo'
_HOOK_STDLIB_TEXT_MODULE_LOADER = 'load_stdlib_text_module'
_DIRECT_TEXT_READ_ISSUE = 'direct text file read via path.read_text(...)'
_DIRECT_TEXT_WRITE_ISSUE = 'direct text file write via path.write_text(...)'
_DIRECT_TEXT_HANDLE_OPEN_ISSUE = 'direct text file handle open via open(...)'
_DIRECT_TEXT_HANDLE_PATH_OPEN_ISSUE = 'direct text file handle open via path.open(...)'
_TEXT_LINE_READ_ISSUE = 'direct line read via read_text(...).splitlines()'
_PATH_LINE_READ_ISSUE = 'direct line read via path.read_text(...).splitlines()'
_TEXT_LINE_READ_TAINT_ISSUE = 'line read via variable sourced from read_text(...)'
_PATH_LINE_READ_TAINT_ISSUE = 'line read via variable sourced from path.read_text(...)'
_LOSSY_TEXT_ERRORS_ISSUE = 'direct text-boundary call with errors="replace"'
_LOSSY_BYTES_DECODE_ISSUE = 'direct bytes decode via value.decode(..., errors="replace")'
_DIRECT_TEXT_OPEN_CALL_RE = re.compile(r'(?<![A-Za-z0-9_])open\s*\(|\.\s*open\s*\(')
_text_read_function_aliases = bind_imported_symbol_alias_resolver(
    module=_TEXT_IO_MODULE,
    symbol='read_text',
)
_text_io_module_aliases = bind_projected_module_alias_resolver(
    canonical_aliases=(_TEXT_IO_MODULE,),
    import_projections={
        _TEXT_IO_MODULE: '',
        'di_effect_stdlib.io': '.text',
    },
    from_import_projections={
        ('di_effect_stdlib.io', 'text'): '',
    },
)
_hook_repo_loading_aliases = bind_projected_module_alias_resolver(
    canonical_aliases=(_HOOK_REPO_LOADING_MODULE,),
    import_projections={_HOOK_REPO_LOADING_MODULE: ''},
    from_import_projections={
        (_HOOK_REPO_LOADING_PACKAGE, 'loading'): '',
    },
)
_text_module_loader_function_aliases = bind_imported_symbol_alias_resolver(
    module=_HOOK_REPO_LOADING_MODULE,
    symbol=_HOOK_STDLIB_TEXT_MODULE_LOADER,
)
_text_module_loader_call_matcher = bind_direct_call_matcher(
    attribute_name=_HOOK_STDLIB_TEXT_MODULE_LOADER,
)
