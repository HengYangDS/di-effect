"""Private TOML-boundary collector assembly.

Responsibility: collect TOML parser and file-write drift issues across text boundaries.
Usage: imported by the public text-boundary collection surface only.
Boundary: internal AST visitor logic only; no CLI or report emission.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from functools import lru_cache
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.python_ast.collectors import bind_governed_issue_collector
from di_effect_tooling.repo.python_ast.collectors import collect_boundary_parse_issues
from di_effect_tooling.repo.python_ast.collectors import collect_visitor_issues
from di_effect_tooling.repo.python_ast.collectors import iter_governed_python_paths
from di_effect_tooling.repo.python_ast.files import ParsedPythonModuleCache
from di_effect_tooling.repo.python_ast.resolution.calls import attribute_chain
from di_effect_tooling.repo.python_ast.resolution.calls import bind_call_argument_resolver
from di_effect_tooling.repo.python_ast.resolution.calls import bind_direct_call_matcher
from di_effect_tooling.repo.python_ast.resolution.imports import bind_imported_symbol_alias_resolver
from di_effect_tooling.repo.python_ast.resolution.imports import (
    bind_projected_module_alias_resolver,
)
from di_effect_tooling.repo.python_ast.resolution.sources import bind_recursive_source_matcher
from di_effect_tooling.repo.python_ast.taint.assignment import SingleScopeAssignmentTrackingVisitor
from di_effect_tooling.repo.python_ast.taint.targets import iter_target_names
from di_effect_tooling.repo.python_ast.toml_usage import collect_direct_toml_parser_usage_issues

from .policy import load_text_boundary_usage_policy

# ============================================================================
# Public API
# ============================================================================


def collect_direct_toml_parser_issues(
    root: Path,
    *,
    module_cache: Optional[ParsedPythonModuleCache] = None,
) -> List[str]:
    """Collect repo-wide direct TOML-parser usage issues outside the canonical layer."""
    state = _load_module_state()
    return collect_direct_toml_parser_usage_issues(
        root,
        target_paths=iter_governed_python_paths(
            root,
            state.repo_python_scope_roots,
            include_extensionless_roots=state.githook_python_scope_roots,
            module_cache=module_cache,
        ),
        allowed_paths=set(state.direct_toml_parser_allowed_paths),
        module_cache=module_cache,
        source_filter=lambda source: _source_has_any(
            source,
            ('tomllib', 'di_effect_compat.packaging.toml'),
        ),
    )


def collect_toml_file_write_issues(
    root: Path,
    *,
    module_cache: Optional[ParsedPythonModuleCache] = None,
) -> List[str]:
    """Collect direct TOML file write issues."""
    state = _load_module_state()
    collector = bind_governed_issue_collector(
        collect_visitor_issues,
        rel_roots=state.repo_python_scope_roots + state.test_python_scope_roots,
        visitor_builder=lambda module: _TomlFileWriteVisitor(
            rel_path=module.rel_path_text,
            source_lines=module.source.splitlines(),
            text_write_function_aliases=_text_write_function_aliases(module.tree),
            text_write_module_aliases=_text_io_module_aliases(module.tree),
            allow_markers=state.direct_toml_write_allow_markers,
        ),
        include_extensionless_roots=state.githook_python_scope_roots,
        source_filter=lambda source: _source_has_all(source, ('.toml', 'write_text')),
    )
    return collector(root, module_cache=module_cache)


def collect_test_toml_boundary_issues(
    root: Path,
    *,
    module_cache: Optional[ParsedPythonModuleCache] = None,
) -> List[str]:
    """Collect test-side TOML boundary parse issues."""
    state = _load_module_state()
    collector = bind_governed_issue_collector(
        collect_boundary_parse_issues,
        rel_roots=state.test_python_scope_roots,
        module_aliases_resolver=_toml_module_aliases,
        function_aliases_resolver=_toml_load_function_aliases,
        issue_label='test TOML boundary parse via tomllib.loads(...)',
        call_matcher=_loads_call_matcher,
        source_matcher=_build_test_boundary_source_expr_matcher(
            test_boundary_attribute_chains=state.test_boundary_attribute_chains,
        ),
        include_extensionless_roots=state.githook_python_scope_roots,
        source_filter=lambda source: (
            'loads' in source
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
class _TomlCollectorsModuleState:
    """One immutable TOML collector module-state snapshot."""

    repo_python_scope_roots: Tuple[Path, ...]
    githook_python_scope_roots: Tuple[Path, ...]
    test_python_scope_roots: Tuple[Path, ...]
    direct_toml_parser_allowed_paths: Tuple[Path, ...]
    direct_toml_write_allow_markers: Tuple[str, ...]
    test_boundary_attribute_chains: Tuple[str, ...]


@lru_cache(maxsize=1)
def _load_module_state() -> _TomlCollectorsModuleState:
    policy = load_text_boundary_usage_policy()
    return _TomlCollectorsModuleState(
        repo_python_scope_roots=policy.repo_python_scan_roots,
        githook_python_scope_roots=policy.githook_python_scan_roots,
        test_python_scope_roots=policy.test_python_scan_roots,
        direct_toml_parser_allowed_paths=policy.direct_toml_parser_allowed_paths,
        direct_toml_write_allow_markers=policy.direct_toml_write_allow_markers,
        test_boundary_attribute_chains=policy.test_boundary_attribute_chains,
    )


def _source_has_any(source: str, tokens: Tuple[str, ...]) -> bool:
    return any(token in source for token in tokens)


def _source_has_all(source: str, tokens: Tuple[str, ...]) -> bool:
    return all(token in source for token in tokens)


def _build_test_boundary_source_expr_matcher(
    *,
    test_boundary_attribute_chains: Tuple[str, ...],
) -> object:
    return bind_recursive_source_matcher(
        name_calls={'read_text'},
        direct_attribute_calls={'read_text', 'decode', 'getvalue'},
        recursive_attribute_calls={'splitlines'},
        attribute_chains=frozenset(test_boundary_attribute_chains),
    )


class _TomlFileWriteVisitor(SingleScopeAssignmentTrackingVisitor[Set[str]]):
    """Collect direct TOML file write drift issues."""

    def __init__(
        self,
        *,
        rel_path: str,
        source_lines: List[str],
        text_write_function_aliases: Set[str],
        text_write_module_aliases: Set[str],
        allow_markers: Tuple[str, ...],
    ) -> None:
        super().__init__(rel_path=rel_path, initial_scope=set(), copy_scope=set)
        self._source_lines = source_lines
        self._text_write_function_aliases = text_write_function_aliases
        self._text_write_module_aliases = text_write_module_aliases
        self._allow_markers = allow_markers

    def _mark_targets(self, targets: Iterable[ast.AST], value: ast.AST) -> None:
        """Mark assignment targets tainted by TOML path expressions."""
        if not _is_toml_path_expr(value, tainted_names=self.current_scope):
            return
        scope = self.current_scope
        for target in targets:
            scope.update(iter_target_names(target))

    def _is_allowed(self, lineno: int) -> bool:
        """Return whether one direct TOML write is explicitly allowed."""
        start = max(0, lineno - 3)
        window = '\n'.join(self._source_lines[start:lineno])
        return any(marker in window for marker in self._allow_markers)

    def visit_Call(self, node: ast.Call) -> None:
        """Record direct TOML write drift for this call node."""
        if self._is_allowed(node.lineno):
            self.generic_visit(node)
            return
        func = node.func
        if isinstance(func, ast.Attribute):
            attr_name = str(func.attr or '').strip()
            base_name = attribute_chain(func.value)
            if attr_name == 'write_text' and base_name in self._text_write_module_aliases:
                path_arg = _text_write_path_argument(node)
                if path_arg is not None and _is_toml_path_expr(
                    path_arg,
                    tainted_names=self.current_scope,
                ):
                    self._record_issue(
                        lineno=node.lineno,
                        issue_label=_TOML_TEXT_HELPER_WRITE_ISSUE,
                    )
            elif attr_name == 'write_text' and _is_toml_path_expr(
                func.value,
                tainted_names=self.current_scope,
            ):
                self._record_issue(
                    lineno=node.lineno,
                    issue_label=_TOML_WRITE_TEXT_ISSUE,
                )
        if (
            isinstance(func, ast.Name)
            and str(func.id or '').strip() in self._text_write_function_aliases
        ):
            path_arg = _text_write_path_argument(node)
            if path_arg is not None and _is_toml_path_expr(
                path_arg,
                tainted_names=self.current_scope,
            ):
                self._record_issue(
                    lineno=node.lineno,
                    issue_label=_TOML_TEXT_HELPER_WRITE_ISSUE,
                )
        self.generic_visit(node)


# ============================================================================
# Module State
# ============================================================================

_TEST_TOML_MODULE = 'tomllib'
_TEST_COMPAT_TOML_MODULE = 'di_effect_compat.packaging.toml'
_TEXT_IO_MODULE = 'di_effect_stdlib.io.text'
_TOML_WRITE_TEXT_ISSUE = 'direct TOML file write via path.write_text(...)'
_TOML_TEXT_HELPER_WRITE_ISSUE = 'direct TOML file write via write_text(...)'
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
_toml_module_aliases = bind_projected_module_alias_resolver(
    canonical_aliases=(_TEST_TOML_MODULE,),
    import_projections={
        _TEST_TOML_MODULE: '',
        _TEST_COMPAT_TOML_MODULE: '.tomllib',
    },
    from_import_projections={
        (_TEST_COMPAT_TOML_MODULE, 'tomllib'): '',
    },
)
_toml_load_function_aliases = bind_imported_symbol_alias_resolver(
    module=_TEST_TOML_MODULE,
    symbol='loads',
)
_loads_call_matcher = bind_direct_call_matcher(attribute_name='loads')
_text_write_path_argument = bind_call_argument_resolver(position=0, keyword='path')
_is_toml_path_expr = bind_recursive_source_matcher(
    descendant_string_literal_suffixes=('.toml',),
)
