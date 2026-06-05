"""Pyan runtime for architecture graph generation.

Responsibility: collect Python sources for pyan and persist generated call-graph artifacts.
Usage: call `build_call_graph_artifact(...)` from package CLI modules.
Boundary: local filesystem plus optional pyan import only; terminal output belongs in CLI modules.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
import logging
from collections.abc import Callable
from collections.abc import Iterable
from collections.abc import Iterator
from collections.abc import Mapping
from collections.abc import MutableMapping
from collections.abc import Sequence
from contextlib import contextmanager
from fnmatch import fnmatch
from pathlib import Path
from typing import Any
from typing import Protocol
from typing import cast

from typing_extensions import TypedDict

from di_effect_stdlib.io.path_scan import DEFAULT_SKIP_PARTS
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path

# ============================================================================
# Definition Support
# ============================================================================


class _CallGraphArtifact(TypedDict):
    output: Path
    file_count: int


# ============================================================================
# Public API
# ============================================================================


def collect_python_files(
    paths: Iterable[Path],
    *,
    exclude_patterns: Sequence[str],
) -> list[Path]:
    """Collect Python files for pyan analysis."""
    files: list[Path] = []
    for path in paths:
        if path.is_file() and path.suffix == '.py':
            if _should_skip_parts(path) or _matches_exclude(
                path,
                exclude_patterns=exclude_patterns,
            ):
                continue
            files.append(path)
            continue
        if not path.is_dir():
            continue
        if _should_skip_parts(path):
            continue
        for child in iter_repo_paths_by_suffix(path, suffixes=['.py']):
            if _matches_exclude(child, exclude_patterns=exclude_patterns):
                continue
            files.append(child)
    return sorted(set(files))


def build_call_graph_artifact(
    *,
    targets: Sequence[Path],
    output: Path,
    output_format: str,
    uses: bool,
    defines: bool,
    grouped: bool,
    colored: bool,
    annotated: bool,
    exclude: Sequence[str],
) -> _CallGraphArtifact:
    """Build the pyan call-graph artifact and return its metadata."""
    pyan = _load_pyan()
    if pyan is None:
        raise RuntimeError('pyan is not available. Install pyan3 first.')

    files = collect_python_files(
        (Path(path).resolve() for path in targets),
        exclude_patterns=exclude,
    )
    if not files:
        raise RuntimeError('No Python files found for pyan targets.')

    with _quiet_pyan_logging():
        graph = pyan.create_callgraph(
            filenames=[str(path) for path in files],
            format=output_format,
            draw_uses=uses,
            draw_defines=defines,
            colored=colored,
            grouped=grouped,
            nested_groups=grouped,
            annotated=annotated,
        )
    output_path = write_text_path(output, graph, encoding='utf-8')
    return {
        'output': output_path,
        'file_count': len(files),
    }


# ============================================================================
# Private Helpers
# ============================================================================


class _PyanNode(Protocol):
    def get_name(self) -> str:
        """Return the current namespace name."""
        ...


class _PyanScope(Protocol):
    type: str
    defs: MutableMapping[str, object]


class _PyanAnalyzer(Protocol):
    name_stack: list[str]
    scopes: MutableMapping[str, _PyanScope]
    scope_stack: list[object]
    context_stack: list[str]

    def get_node_of_current_namespace(self) -> _PyanNode:
        """Return the node for the current namespace."""
        ...


class _PyanInnerScope(Protocol):
    analyzer: _PyanAnalyzer
    scopename: str
    inner_ns: str
    inner_scope_node: _PyanNode
    _skip_inner_scope: bool


class _PyanInnerScopeExecutor(Protocol):
    __enter__: Callable[[_PyanInnerScope], object]
    __exit__: Callable[[_PyanInnerScope, object, object, object], object]
    _di_effect_patched: bool


class _PyanAnutils(Protocol):
    ExecuteInInnerScope: _PyanInnerScopeExecutor


class _PyanModule(Protocol):
    anutils: _PyanAnutils

    def create_callgraph(
        self,
        **kwargs: object,
    ) -> str:
        """Create a pyan call graph."""
        ...


def _should_skip_parts(path: Path) -> bool:
    return any(part.lower() in DEFAULT_SKIP_PARTS for part in path.parts)


def _matches_exclude(path: Path, *, exclude_patterns: Sequence[str]) -> bool:
    if not exclude_patterns:
        return False
    posix_path = path.as_posix()
    return any(fnmatch(posix_path, pattern) for pattern in exclude_patterns)


@contextmanager
def _quiet_pyan_logging() -> Iterator[None]:
    loggers = [logging.getLogger(name) for name in _PYAN_LOGGER_NAMES]
    previous_levels = [logger.level for logger in loggers]
    try:
        for logger in loggers:
            logger.setLevel(max(logger.getEffectiveLevel(), logging.WARNING))
        yield
    finally:
        for logger, level in zip(loggers, previous_levels, strict=False):
            logger.setLevel(level)


def _load_pyan() -> _PyanModule | None:
    try:
        pyan = importlib.import_module('pyan')
    except ImportError:
        return None
    pyan_module = cast(_PyanModule, pyan)
    _patch_pyan_inner_scopes(pyan_module)
    _patch_pyan_pep695_scopes()
    return pyan_module


def _patch_pyan_inner_scopes(pyan_module: _PyanModule) -> None:
    executor = pyan_module.anutils.ExecuteInInnerScope
    if getattr(executor, '_di_effect_patched', False):
        return

    original_exit = cast(Callable[..., object], executor.__exit__)

    def safe_enter(self: _PyanInnerScope) -> object:
        analyzer = self.analyzer
        scopename = self.scopename
        analyzer.name_stack.append(scopename)
        inner_ns = analyzer.get_node_of_current_namespace().get_name()
        if inner_ns not in analyzer.scopes:
            analyzer.name_stack.pop()
            fallback_node = analyzer.get_node_of_current_namespace()
            self.inner_ns = fallback_node.get_name()
            self.inner_scope_node = fallback_node
            self._skip_inner_scope = True
            return self
        self._skip_inner_scope = False
        self.inner_ns = inner_ns
        analyzer.scope_stack.append(analyzer.scopes[inner_ns])
        analyzer.context_stack.append(scopename)
        return self

    def safe_exit(
        self: _PyanInnerScope, errtype: object, errvalue: object, traceback: object
    ) -> bool:
        if getattr(self, '_skip_inner_scope', False):
            return False
        return bool(original_exit(self, errtype, errvalue, traceback))

    executor.__enter__ = safe_enter
    executor.__exit__ = safe_exit
    executor._di_effect_patched = True


def _patch_pyan_pep695_scopes() -> None:
    analyzer_module: Any = importlib.import_module('pyan.analyzer')
    visitor: Any = analyzer_module.CallGraphVisitor
    if getattr(visitor, '_di_effect_pep695_patched', False):
        return

    original_analyze_scopes: Callable[..., object] = visitor.analyze_scopes

    def safe_analyze_scopes(self: _PyanAnalyzer, code: object, filename: object) -> object:
        result = original_analyze_scopes(self, code, filename)
        _alias_pep695_type_parameter_scopes(self.scopes)
        return result

    visitor.analyze_scopes = safe_analyze_scopes
    visitor._di_effect_pep695_patched = True


def _alias_pep695_type_parameter_scopes(scopes: MutableMapping[str, _PyanScope]) -> None:
    for name, scope in tuple(scopes.items()):
        alias = _pep695_type_parameter_scope_alias(name, scopes)
        if alias == name:
            continue
        existing = scopes.get(alias)
        if existing is None:
            scopes[alias] = scope
            continue
        _merge_scope_defs(existing, scope)


def _pep695_type_parameter_scope_alias(
    name: str,
    scopes: Mapping[str, _PyanScope],
) -> str:
    parts = str(name or '').split('.')
    alias_parts = list(parts)
    changed = True
    while changed:
        changed = False
        for index in range(1, len(alias_parts)):
            if alias_parts[index] != alias_parts[index - 1]:
                continue
            prefix = '.'.join(alias_parts[:index])
            if getattr(scopes.get(prefix), 'type', '') != 'type parameter':
                continue
            alias_parts = [*alias_parts[:index], *alias_parts[index + 1 :]]
            changed = True
            break
    return '.'.join(alias_parts)


def _merge_scope_defs(target: _PyanScope, source: _PyanScope) -> None:
    for name, value in source.defs.items():
        target.defs.setdefault(name, value)


# ============================================================================
# Module State
# ============================================================================

_PYAN_LOGGER_NAMES = ('pyan', 'pyan.analyzer', 'pyan.visgraph', 'pyan.writers')
