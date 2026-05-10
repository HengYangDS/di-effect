"""Private JSON-boundary collector assembly.

Responsibility: collect JSON parse and file-write drift issues across text boundaries.
Usage: imported by the public text-boundary collection surface only.
Boundary: internal AST visitor logic only; no CLI or report emission.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from functools import lru_cache
from pathlib import Path
from typing import Callable
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.python_ast.collectors import bind_governed_issue_collector
from di_effect_tooling.repo.python_ast.collectors import collect_boundary_parse_issues
from di_effect_tooling.repo.python_ast.collectors import collect_visitor_issues
from di_effect_tooling.repo.python_ast.files import ParsedPythonModuleCache
from di_effect_tooling.repo.python_ast.resolution.calls import attribute_chain
from di_effect_tooling.repo.python_ast.resolution.calls import bind_call_argument_resolver
from di_effect_tooling.repo.python_ast.resolution.calls import bind_direct_call_matcher
from di_effect_tooling.repo.python_ast.resolution.imports import bind_imported_symbol_alias_resolver
from di_effect_tooling.repo.python_ast.resolution.imports import (
    bind_projected_module_alias_resolver,
)
from di_effect_tooling.repo.python_ast.resolution.sources import bind_recursive_source_matcher
from di_effect_tooling.repo.python_ast.taint.dual_scope import DualScopeAssignmentTrackingVisitor
from di_effect_tooling.repo.python_ast.taint.targets import iter_target_names
from di_effect_tooling.repo.python_ast.taint.targets import iter_with_optional_target_names

from .policy import load_text_boundary_usage_policy

# ============================================================================
# Public API
# ============================================================================


def collect_repo_json_file_boundary_issues(
    root: Path,
    *,
    module_cache: Optional[ParsedPythonModuleCache] = None,
) -> List[str]:
    """Collect repo-side JSON boundary parse issues."""
    state = _load_module_state()
    collector = bind_governed_issue_collector(
        collect_boundary_parse_issues,
        rel_roots=state.repo_python_scope_roots,
        module_aliases_resolver=_json_module_aliases,
        function_aliases_resolver=_json_load_function_aliases,
        issue_label='direct JSON file parse via json.loads(...)',
        call_matcher=_loads_call_matcher,
        source_matcher=_is_file_read_boundary_source_expr,
        include_extensionless_roots=state.githook_python_scope_roots,
        source_contains_all=('loads', 'read_text'),
    )
    return collector(root, module_cache=module_cache)


def collect_repo_json_file_write_issues(
    root: Path,
    *,
    module_cache: Optional[ParsedPythonModuleCache] = None,
) -> List[str]:
    """Collect repo-side direct JSON file write issues."""
    state = _load_module_state()
    collector = bind_governed_issue_collector(
        collect_visitor_issues,
        rel_roots=state.json_file_write_scope_roots,
        visitor_builder=lambda module: _JsonFileWriteVisitor(
            rel_path=module.rel_path_text,
            module_aliases=_json_module_aliases(module.tree),
            dump_function_aliases=_json_dump_function_aliases(module.tree),
            dumps_function_aliases=_json_dumps_function_aliases(module.tree),
            text_write_function_aliases=_text_write_function_aliases(module.tree),
            text_write_module_aliases=_text_io_module_aliases(module.tree),
        ),
        include_extensionless_roots=state.githook_python_scope_roots,
        source_contains_any=('dump', 'dumps'),
        source_filter=_json_file_write_source_filter,
    )
    return collector(root, module_cache=module_cache)


def collect_test_json_boundary_issues(
    root: Path,
    *,
    module_cache: Optional[ParsedPythonModuleCache] = None,
) -> List[str]:
    """Collect test-side JSON boundary parse issues."""
    state = _load_module_state()
    collector = bind_governed_issue_collector(
        collect_boundary_parse_issues,
        rel_roots=state.test_python_scope_roots,
        module_aliases_resolver=_json_module_aliases,
        function_aliases_resolver=_json_load_function_aliases,
        issue_label='test JSON boundary parse via json.loads(...)',
        call_matcher=_loads_call_matcher,
        source_matcher=_build_test_boundary_source_expr_matcher(
            test_boundary_attribute_chains=state.test_boundary_attribute_chains,
        ),
        include_extensionless_roots=state.githook_python_scope_roots,
        source_contains_any=('loads', 'json'),
        source_filter=lambda source: (
            _source_has_any(source, ('loads', 'json'))
            and _source_has_any(
                source,
                ('read_text', 'decode', 'getvalue', 'splitlines', 'captured.', 'result.output'),
            )
        ),
    )
    return collector(root, module_cache=module_cache)


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _JsonCollectorsModuleState:
    """One immutable JSON collector module-state snapshot."""

    repo_python_scope_roots: Tuple[Path, ...]
    githook_python_scope_roots: Tuple[Path, ...]
    test_python_scope_roots: Tuple[Path, ...]
    json_file_write_scope_roots: Tuple[Path, ...]
    test_boundary_attribute_chains: Tuple[str, ...]


@lru_cache(maxsize=1)
def _load_module_state() -> _JsonCollectorsModuleState:
    policy = load_text_boundary_usage_policy()
    return _JsonCollectorsModuleState(
        repo_python_scope_roots=policy.repo_python_scan_roots,
        githook_python_scope_roots=policy.githook_python_scan_roots,
        test_python_scope_roots=policy.test_python_scan_roots,
        json_file_write_scope_roots=policy.json_file_write_scan_roots,
        test_boundary_attribute_chains=policy.test_boundary_attribute_chains,
    )


def _source_has_any(source: str, tokens: Tuple[str, ...]) -> bool:
    return any(token in source for token in tokens)


def _source_has_all(source: str, tokens: Tuple[str, ...]) -> bool:
    return all(token in source for token in tokens)


def _json_file_write_source_filter(source: str) -> bool:
    return _source_has_any(source, ('dump', 'dumps')) and _source_has_any(
        source,
        ('write_text', '.write', 'open', 'fdopen'),
    )


def _build_test_boundary_source_expr_matcher(
    *,
    test_boundary_attribute_chains: Tuple[str, ...],
) -> Callable[..., bool]:
    return bind_recursive_source_matcher(
        name_calls={'read_text'},
        direct_attribute_calls={'read_text', 'decode', 'getvalue'},
        recursive_attribute_calls={'splitlines'},
        attribute_chains=frozenset(test_boundary_attribute_chains),
    )


def _bind_json_serialized_expr_matcher(
    *,
    module_aliases: Set[str],
    function_aliases: Set[str],
) -> Callable[..., bool]:
    return bind_recursive_source_matcher(
        recursive_binop_add=True,
        call_matcher=lambda node: _dumps_call_matcher(
            node,
            module_aliases=module_aliases,
            function_aliases=function_aliases,
        ),
    )


def _is_file_open_call(node: ast.AST) -> bool:
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Name):
        return str(func.id or '').strip() in {'open', 'fdopen'}
    if isinstance(func, ast.Attribute):
        return str(func.attr or '').strip() in {'open', 'fdopen'}
    return False


class _JsonFileWriteVisitor(DualScopeAssignmentTrackingVisitor[Set[str], Set[str]]):
    """Collect repo-side direct JSON file write drift issues."""

    def __init__(
        self,
        *,
        rel_path: str,
        module_aliases: Set[str],
        dump_function_aliases: Set[str],
        dumps_function_aliases: Set[str],
        text_write_function_aliases: Set[str],
        text_write_module_aliases: Set[str],
    ) -> None:
        super().__init__(
            rel_path=rel_path,
            primary_initial_scope=set(),
            primary_copy_scope=set,
            secondary_initial_scope=set(),
            secondary_copy_scope=set,
        )
        self._module_aliases = module_aliases
        self._dump_function_aliases = dump_function_aliases
        self._dumps_function_aliases = dumps_function_aliases
        self._text_write_function_aliases = text_write_function_aliases
        self._text_write_module_aliases = text_write_module_aliases
        self._serialized_expr_matcher = _bind_json_serialized_expr_matcher(
            module_aliases=module_aliases,
            function_aliases=dumps_function_aliases,
        )

    def _mark_targets(self, targets: Iterable[ast.AST], value: ast.AST) -> None:
        """Mark assignment targets tainted by serialized text or file handles."""
        serialized_scope = self.current_primary_scope
        if self._serialized_expr_matcher(
            value,
            tainted_names=serialized_scope,
        ):
            for target in targets:
                for name in iter_target_names(target):
                    serialized_scope.add(name)
        if not _is_file_open_call(value):
            return
        handle_scope = self.current_secondary_scope
        for target in targets:
            for name in iter_target_names(target):
                handle_scope.add(name)

    def _visit_with_scope(self, node: ast.AST) -> None:
        """Visit one ``with`` body with file-handle bindings added to the child scope."""
        extra_handles = set(
            iter_with_optional_target_names(
                node,
                context_matcher=_is_file_open_call,
            )
        )
        self._visit_with_pushed_scopes(
            node,
            secondary_mutate=lambda handles: handles.update(extra_handles),
        )

    def visit_With(self, node: ast.With) -> None:
        self._visit_with_scope(node)

    def visit_AsyncWith(self, node: ast.AsyncWith) -> None:
        self._visit_with_scope(node)

    def visit_Call(self, node: ast.Call) -> None:
        func = node.func
        if isinstance(func, ast.Attribute):
            attr_name = str(func.attr or '').strip()
            base_name = attribute_chain(func.value)
            if attr_name == 'write_text':
                content_arg = (
                    _text_write_content_argument(node)
                    if base_name in self._text_write_module_aliases
                    else None
                )
                if content_arg is not None and self._serialized_expr_matcher(
                    content_arg,
                    tainted_names=self.current_primary_scope,
                ):
                    self._record_issue(
                        lineno=node.lineno,
                        issue_label=_JSON_TEXT_HELPER_WRITE_ISSUE,
                    )
                elif node.args and self._serialized_expr_matcher(
                    node.args[0],
                    tainted_names=self.current_primary_scope,
                ):
                    self._record_issue(
                        lineno=node.lineno,
                        issue_label=_JSON_WRITE_TEXT_ISSUE,
                    )
            if (
                attr_name == 'write'
                and node.args
                and base_name in self.current_secondary_scope
                and self._serialized_expr_matcher(
                    node.args[0],
                    tainted_names=self.current_primary_scope,
                )
            ):
                self._record_issue(
                    lineno=node.lineno,
                    issue_label=_JSON_HANDLE_WRITE_ISSUE,
                )
        if (
            isinstance(func, ast.Name)
            and str(func.id or '').strip() in self._text_write_function_aliases
        ):
            content_arg = _text_write_content_argument(node)
            if content_arg is not None and self._serialized_expr_matcher(
                content_arg,
                tainted_names=self.current_primary_scope,
            ):
                self._record_issue(
                    lineno=node.lineno,
                    issue_label=_JSON_TEXT_HELPER_WRITE_ISSUE,
                )
        if _dump_call_matcher(
            node,
            module_aliases=self._module_aliases,
            function_aliases=self._dump_function_aliases,
        ):
            target = _json_dump_target_argument(node)
            if (
                isinstance(target, ast.Name)
                and str(target.id or '').strip() in self.current_secondary_scope
            ):
                self._record_issue(
                    lineno=node.lineno,
                    issue_label=_JSON_DUMP_ISSUE,
                )
        self.generic_visit(node)


# ============================================================================
# Module State
# ============================================================================

_TEST_JSON_MODULE = 'json'
_TEXT_IO_MODULE = 'di_effect_stdlib.io.text'
_JSON_WRITE_TEXT_ISSUE = 'direct JSON file write via path.write_text(json.dumps(...))'
_JSON_TEXT_HELPER_WRITE_ISSUE = 'direct JSON file write via write_text(json.dumps(...))'
_JSON_HANDLE_WRITE_ISSUE = 'direct JSON file write via handle.write(json.dumps(...))'
_JSON_DUMP_ISSUE = 'direct JSON file write via json.dump(...)'
_json_module_aliases = bind_projected_module_alias_resolver(
    canonical_aliases=(_TEST_JSON_MODULE,),
    import_projections={_TEST_JSON_MODULE: ''},
)
_json_load_function_aliases = bind_imported_symbol_alias_resolver(
    module=_TEST_JSON_MODULE,
    symbol='loads',
)
_json_dump_function_aliases = bind_imported_symbol_alias_resolver(
    module=_TEST_JSON_MODULE,
    symbol='dump',
)
_json_dumps_function_aliases = bind_imported_symbol_alias_resolver(
    module=_TEST_JSON_MODULE,
    symbol='dumps',
)
_text_write_function_aliases = bind_imported_symbol_alias_resolver(
    module=_TEXT_IO_MODULE,
    symbol='write_text',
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
_loads_call_matcher = bind_direct_call_matcher(attribute_name='loads')
_dump_call_matcher = bind_direct_call_matcher(attribute_name='dump')
_dumps_call_matcher = bind_direct_call_matcher(attribute_name='dumps')
_json_dump_target_argument = bind_call_argument_resolver(position=1, keyword='fp')
_text_write_content_argument = bind_call_argument_resolver(position=1, keyword='content')
_is_file_read_boundary_source_expr = bind_recursive_source_matcher(
    name_calls={'read_text'},
    direct_attribute_calls={'read_text'},
    recursive_attribute_calls={'splitlines'},
)
