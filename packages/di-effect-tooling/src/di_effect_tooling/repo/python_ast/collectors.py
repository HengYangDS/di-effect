"""Shared Python AST collector orchestration helpers.

Responsibility: Coordinate governed Python scans and reusable boundary-parse visitors.
Usage: Import from proof checks that assemble AST issue collectors over repo roots.
Boundary: Orchestration only; rule predicates, issue labels, and policy stay local.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from functools import partial
from pathlib import Path
from typing import Callable
from typing import Iterable
from typing import Iterator
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from typing_extensions import Protocol

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.python_ast.files import ParsedPythonModule
from di_effect_tooling.repo.python_ast.files import ParsedPythonModuleCache
from di_effect_tooling.repo.python_ast.files import collect_python_ast_issues
from di_effect_tooling.repo.python_ast.files import iter_repo_python_paths
from di_effect_tooling.repo.python_ast.patterns import PatternIssueRule
from di_effect_tooling.repo.python_ast.patterns import collect_pattern_issues
from di_effect_tooling.repo.python_ast.taint.loop import SingleScopeLoopAssignmentTrackingVisitor
from di_effect_tooling.repo.python_ast.taint.targets import iter_target_names

# ============================================================================
# Protocols
# ============================================================================


class BoundaryCallMatcher(Protocol):
    """Protocol for one boundary parser call matcher."""

    def __call__(
        self,
        node: ast.AST,
        *,
        module_aliases: Set[str],
        function_aliases: Set[str],
    ) -> bool:
        """Return whether one call node resolves to the governed parser target."""
        ...


class BoundarySourceMatcher(Protocol):
    """Protocol for one boundary source matcher."""

    def __call__(self, node: ast.AST, *, tainted_names: Set[str]) -> bool:
        """Return whether one call node resolves to the governed parser target."""
        ...


# ============================================================================
# Public API
# ============================================================================


def bind_governed_issue_collector(
    collector: Callable[..., List[str]],
    *,
    rel_roots: Iterable[Path],
    include_extensionless_roots: Iterable[Path] = (),
    allowed_paths: Iterable[Path] = (),
    **bound_kwargs: object,
) -> Callable[..., List[str]]:
    """Return one root-only collector with governed-path scan arguments prebound."""
    return partial(
        collector,
        rel_roots=tuple(rel_roots),
        include_extensionless_roots=tuple(include_extensionless_roots),
        allowed_paths=tuple(allowed_paths),
        **bound_kwargs,
    )


def iter_governed_python_paths(
    root: Path,
    rel_roots: Iterable[Path],
    *,
    include_extensionless_roots: Iterable[Path] = (),
    allowed_paths: Iterable[Path] = (),
    module_cache: Optional[ParsedPythonModuleCache] = None,
) -> Iterator[Path]:
    """Yield governed Python target files after allowlist filtering."""
    allowed_rel_paths = set(allowed_paths)
    paths = (
        module_cache.repo_python_paths(
            rel_roots,
            include_extensionless_roots=include_extensionless_roots,
        )
        if module_cache is not None
        else iter_repo_python_paths(
            root,
            rel_roots,
            include_extensionless_roots=include_extensionless_roots,
        )
    )
    if not allowed_rel_paths:
        yield from paths
        return
    for path in paths:
        if path.relative_to(root) in allowed_rel_paths:
            continue
        yield path


def collect_governed_python_issues(
    root: Path,
    *,
    rel_roots: Iterable[Path],
    collector: '_ParsedPythonCollector',
    include_extensionless_roots: Iterable[Path] = (),
    allowed_paths: Iterable[Path] = (),
    module_cache: Optional[ParsedPythonModuleCache] = None,
    module_filter: Optional['_ParsedPythonFilter'] = None,
    source_filter: Optional['_SourceFilter'] = None,
    source_contains_any: Iterable[str] = (),
    source_contains_all: Iterable[str] = (),
) -> List[str]:
    """Collect issues from governed parsed Python modules."""

    def _collect_one(module: ParsedPythonModule) -> Iterable[str]:
        if module_filter is not None and not module_filter(module):
            return ()
        return collector(module)

    return collect_python_ast_issues(
        root,
        target_paths=_iter_source_filtered_python_paths(
            iter_governed_python_paths(
                root,
                rel_roots,
                include_extensionless_roots=include_extensionless_roots,
                allowed_paths=allowed_paths,
                module_cache=module_cache,
            ),
            module_cache=module_cache,
            source_filter=source_filter,
            source_contains_any=tuple(source_contains_any),
            source_contains_all=tuple(source_contains_all),
        ),
        collector=_collect_one,
        module_cache=module_cache,
    )


def collect_visitor_issues(
    root: Path,
    *,
    rel_roots: Iterable[Path],
    visitor_builder: '_VisitorBuilder',
    include_extensionless_roots: Iterable[Path] = (),
    allowed_paths: Iterable[Path] = (),
    module_cache: Optional[ParsedPythonModuleCache] = None,
    module_filter: Optional['_ParsedPythonFilter'] = None,
    source_filter: Optional['_SourceFilter'] = None,
    source_contains_any: Iterable[str] = (),
    source_contains_all: Iterable[str] = (),
) -> List[str]:
    """Collect issues by building one AST visitor per parsed module."""

    def _collect_one(module: ParsedPythonModule) -> Iterable[str]:
        visitor = visitor_builder(module)
        visitor.visit(module.tree)
        return visitor.issues

    return collect_governed_python_issues(
        root,
        rel_roots=rel_roots,
        collector=_collect_one,
        include_extensionless_roots=include_extensionless_roots,
        allowed_paths=allowed_paths,
        module_cache=module_cache,
        module_filter=module_filter,
        source_filter=source_filter,
        source_contains_any=source_contains_any,
        source_contains_all=source_contains_all,
    )


def collect_pattern_rule_issues(
    root: Path,
    *,
    rel_roots: Iterable[Path],
    rule_builder: '_PatternRuleBuilder',
    include_extensionless_roots: Iterable[Path] = (),
    allowed_paths: Iterable[Path] = (),
    module_cache: Optional[ParsedPythonModuleCache] = None,
    module_filter: Optional['_ParsedPythonFilter'] = None,
    source_filter: Optional['_SourceFilter'] = None,
    source_contains_any: Iterable[str] = (),
    source_contains_all: Iterable[str] = (),
) -> List[str]:
    """Collect issues by building one ordered pattern-rule sequence per parsed module."""

    def _collect_one(module: ParsedPythonModule) -> Iterable[str]:
        return collect_pattern_issues(
            module.tree,
            module.rel_path_text,
            rules=rule_builder(module),
        )

    return collect_governed_python_issues(
        root,
        rel_roots=rel_roots,
        collector=_collect_one,
        include_extensionless_roots=include_extensionless_roots,
        allowed_paths=allowed_paths,
        module_cache=module_cache,
        module_filter=module_filter,
        source_filter=source_filter,
        source_contains_any=source_contains_any,
        source_contains_all=source_contains_all,
    )


def collect_boundary_parse_issues(  # noqa: PLR0913
    root: Path,
    *,
    rel_roots: Iterable[Path],
    module_aliases_resolver: '_ModuleAliasResolver',
    function_aliases_resolver: '_FunctionAliasResolver',
    issue_label: str,
    call_matcher: BoundaryCallMatcher,
    source_matcher: BoundarySourceMatcher,
    include_extensionless_roots: Iterable[Path] = (),
    allowed_paths: Iterable[Path] = (),
    module_cache: Optional[ParsedPythonModuleCache] = None,
    module_filter: Optional['_ParsedPythonFilter'] = None,
    source_filter: Optional['_SourceFilter'] = None,
    source_contains_any: Iterable[str] = (),
    source_contains_all: Iterable[str] = (),
) -> List[str]:
    """Collect boundary parsing drift issues for one parser family."""

    def _build_visitor(module: ParsedPythonModule) -> '_IssueVisitor':
        return _BoundaryParseVisitor(
            rel_path=module.rel_path_text,
            module_aliases=module_aliases_resolver(module.tree),
            function_aliases=function_aliases_resolver(module.tree),
            issue_label=issue_label,
            call_matcher=call_matcher,
            source_matcher=source_matcher,
        )

    return collect_visitor_issues(
        root,
        rel_roots=rel_roots,
        visitor_builder=_build_visitor,
        include_extensionless_roots=include_extensionless_roots,
        allowed_paths=allowed_paths,
        module_cache=module_cache,
        module_filter=module_filter,
        source_filter=source_filter,
        source_contains_any=source_contains_any,
        source_contains_all=source_contains_all,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_source_filtered_python_paths(
    paths: Iterable[Path],
    *,
    module_cache: Optional[ParsedPythonModuleCache],
    source_filter: Optional['_SourceFilter'],
    source_contains_any: Tuple[str, ...] = (),
    source_contains_all: Tuple[str, ...] = (),
) -> Iterator[Path]:
    if source_filter is None and not source_contains_any and not source_contains_all:
        yield from paths
        return
    for path in paths:
        try:
            if module_cache is not None:
                source = module_cache.source(path)
                if source_contains_all and not _source_has_all(source, source_contains_all):
                    continue
                if source_contains_any and not _source_has_any(source, source_contains_any):
                    continue
            else:
                source = read_text(
                    path,
                    encoding='utf-8',
                )
                if source_contains_all and not _source_has_all(source, source_contains_all):
                    continue
                if source_contains_any and not _source_has_any(source, source_contains_any):
                    continue
        except (OSError, UnicodeError):
            yield path
            continue
        if source_filter is None or source_filter(source or ''):
            yield path


def _source_has_any(source: str, tokens: Tuple[str, ...]) -> bool:
    return any(token in source for token in tokens)


def _source_has_all(source: str, tokens: Tuple[str, ...]) -> bool:
    return all(token in source for token in tokens)


class _ParsedPythonCollector(Protocol):
    """Protocol for one parsed-module issue collector."""

    def __call__(self, module: ParsedPythonModule) -> Iterable[str]: ...


class _ParsedPythonFilter(Protocol):
    """Protocol for one parsed-module eligibility predicate."""

    def __call__(self, module: ParsedPythonModule) -> bool: ...


class _SourceFilter(Protocol):
    """Protocol for one source-only eligibility predicate."""

    def __call__(self, source: str) -> bool: ...


class _ModuleAliasResolver(Protocol):
    """Protocol for one module-alias resolver."""

    def __call__(self, tree: ast.AST) -> Set[str]: ...


class _FunctionAliasResolver(Protocol):
    """Protocol for one function-alias resolver."""

    def __call__(self, tree: ast.AST) -> Set[str]: ...


class _IssueVisitor(Protocol):
    """Protocol for one issue-collecting AST visitor."""

    issues: List[str]

    def visit(self, node: ast.AST) -> None: ...


class _VisitorBuilder(Protocol):
    """Protocol for one parsed-module visitor builder."""

    def __call__(self, module: ParsedPythonModule) -> _IssueVisitor: ...


class _PatternRuleBuilder(Protocol):
    """Protocol for one parsed-module pattern-rule builder."""

    def __call__(self, module: ParsedPythonModule) -> Iterable[PatternIssueRule]: ...


class _BoundaryParseVisitor(SingleScopeLoopAssignmentTrackingVisitor[Set[str]]):
    """Collect direct parser usage over one configured boundary family."""

    def __init__(
        self,
        *,
        rel_path: str,
        module_aliases: Set[str],
        function_aliases: Set[str],
        issue_label: str,
        call_matcher: BoundaryCallMatcher,
        source_matcher: BoundarySourceMatcher,
    ) -> None:
        super().__init__(rel_path=rel_path, initial_scope=set(), copy_scope=set)
        self._module_aliases = module_aliases
        self._function_aliases = function_aliases
        self._issue_label = issue_label
        self._call_matcher = call_matcher
        self._source_matcher = source_matcher

    def _mark_targets(self, targets: Iterable[ast.AST], value: ast.AST) -> None:
        """Mark simple assignment targets when value comes from a boundary source."""
        if not self._source_matcher(value, tainted_names=self.current_scope):
            return
        scope = self.current_scope
        for target in targets:
            for name in iter_target_names(target):
                scope.add(name)

    def visit_Call(self, node: ast.Call) -> None:
        if (
            self._call_matcher(
                node,
                module_aliases=self._module_aliases,
                function_aliases=self._function_aliases,
            )
            and node.args
            and self._source_matcher(node.args[0], tainted_names=self.current_scope)
        ):
            self._record_issue(
                lineno=node.lineno,
                issue_label=self._issue_label,
            )
        self.generic_visit(node)
