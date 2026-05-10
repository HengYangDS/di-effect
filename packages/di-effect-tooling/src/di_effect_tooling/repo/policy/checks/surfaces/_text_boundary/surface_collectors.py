"""Private canonical-surface collector assembly.

Responsibility: build AST rules for canonical-surface drift and retired-module usage.
Usage: imported by the public text-boundary collection surface only.
Boundary: internal pattern-rule composition only; no CLI or report emission.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from functools import lru_cache
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Set
from typing import Tuple

from typing_extensions import Protocol

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.python_ast.collectors import bind_governed_issue_collector
from di_effect_tooling.repo.python_ast.collectors import collect_governed_python_issues
from di_effect_tooling.repo.python_ast.collectors import collect_pattern_rule_issues
from di_effect_tooling.repo.python_ast.files import ParsedPythonModule
from di_effect_tooling.repo.python_ast.files import ParsedPythonModuleCache
from di_effect_tooling.repo.python_ast.patterns import ImportAttributeIssueSpec
from di_effect_tooling.repo.python_ast.patterns import PrivateCallWrapperIssueRule
from di_effect_tooling.repo.python_ast.patterns import bind_direct_or_attribute_helper_name_resolver
from di_effect_tooling.repo.python_ast.patterns import build_import_attribute_issue_rules
from di_effect_tooling.repo.python_ast.resolution.calls import attribute_chain
from di_effect_tooling.repo.python_ast.resolution.imports import (
    bind_imported_symbol_alias_map_resolver,
)
from di_effect_tooling.repo.python_ast.resolution.imports import (
    bind_projected_module_alias_resolver,
)

from .policy import load_text_boundary_usage_policy

# ============================================================================
# Protocols
# ============================================================================


class _ParsedPythonFilter(Protocol):
    """Protocol for one parsed-module eligibility predicate."""

    def __call__(self, module: ParsedPythonModule) -> bool: ...


class _SourceFilter(Protocol):
    """Protocol for one source-only eligibility predicate."""

    def __call__(self, source: str) -> bool: ...


# ============================================================================
# Public API
# ============================================================================


def collect_canonical_surface_issues(
    root: Path,
    *,
    module_cache: Optional[ParsedPythonModuleCache] = None,
) -> List[str]:
    """Collect canonical surface drift issues."""
    state = _load_module_state()
    allowed_helpers = set(state.canonical_private_writer_helpers)
    source_tokens = ('load_json_object', *state.canonical_private_writer_helpers)
    collector = bind_governed_issue_collector(
        collect_pattern_rule_issues,
        rel_roots=state.repo_python_scope_roots,
        rule_builder=lambda module: _canonical_surface_issue_rules(
            module,
            workflow_jsonio_aliases=_workflow_jsonio_module_aliases(module.tree),
            writer_module_aliases=_canonical_writer_module_alias_set(module.tree),
            writer_function_aliases=_canonical_writer_function_alias_map(
                module.tree,
                allowed_helpers=allowed_helpers,
            ),
            allowed_helpers=allowed_helpers,
        ),
        include_extensionless_roots=state.githook_python_scope_roots,
        source_contains_any=source_tokens,
    )
    return collector(root, module_cache=module_cache)


def collect_retired_module_surface_issues(
    root: Path,
    *,
    module_cache: Optional[ParsedPythonModuleCache] = None,
) -> List[str]:
    """Collect retired module import and call usage issues."""
    state = _load_module_state()
    retired_modules = frozenset(state.retired_modules)
    source_tokens = _retired_module_source_tokens(retired_modules)
    retired_module_alias_resolvers = {
        module_name: _bind_retired_module_projected_alias_resolver(module_name)
        for module_name in retired_modules
    }
    collector = bind_governed_issue_collector(
        _collect_retired_module_surface_issues_impl,
        rel_roots=state.repo_python_scope_roots + state.test_python_scope_roots,
        retired_modules=retired_modules,
        retired_module_alias_resolvers=retired_module_alias_resolvers,
        include_extensionless_roots=state.githook_python_scope_roots,
        source_contains_any=source_tokens,
    )
    return collector(root, module_cache=module_cache)


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _SurfaceCollectorsModuleState:
    """One immutable canonical-surface collector module-state snapshot."""

    repo_python_scope_roots: Tuple[Path, ...]
    githook_python_scope_roots: Tuple[Path, ...]
    test_python_scope_roots: Tuple[Path, ...]
    canonical_private_writer_helpers: Tuple[str, ...]
    retired_modules: Tuple[str, ...]


@lru_cache(maxsize=1)
def _load_module_state() -> _SurfaceCollectorsModuleState:
    policy = load_text_boundary_usage_policy()
    return _SurfaceCollectorsModuleState(
        repo_python_scope_roots=policy.repo_python_scan_roots,
        githook_python_scope_roots=policy.githook_python_scan_roots,
        test_python_scope_roots=policy.test_python_scan_roots,
        canonical_private_writer_helpers=policy.canonical_private_writer_helpers,
        retired_modules=policy.retired_modules,
    )


def _source_has_any(source: str, tokens: Tuple[str, ...]) -> bool:
    return any(token in source for token in tokens)


def _retired_module_source_tokens(retired_modules: Iterable[str]) -> Tuple[str, ...]:
    tokens: List[str] = []
    for module_name in retired_modules:
        parts = tuple(part for part in str(module_name or '').split('.') if part)
        if not parts:
            continue
        tokens.append('.'.join(parts))
        if len(parts) > 1:
            tokens.append('.'.join(parts[:-1]))
        for index in range(1, max(1, len(parts) - 1)):
            tokens.append('.'.join(parts[index:]))
    return tuple(dict.fromkeys(token for token in tokens if token))


def _private_writer_wrapper_issue_label(helper_name: str) -> str:
    return f'trivial private writer wrapper around canonical helper {helper_name}'


def _retired_module_import_issue_label(module_name: str) -> str:
    return f'retired loader helper module import via {module_name}'


def _retired_module_call_issue_label(module_name: str) -> str:
    return f'retired loader helper module call via {module_name}'


def _canonical_writer_module_alias_set(tree: ast.AST) -> Set[str]:
    aliases: Set[str] = set()
    for resolver in (
        _json_writer_module_aliases,
        _jsonl_writer_module_aliases,
        _toml_writer_module_aliases,
    ):
        aliases.update(resolver(tree))
    return aliases


def _canonical_writer_function_alias_map(
    tree: ast.AST,
    *,
    allowed_helpers: Set[str],
) -> Dict[str, str]:
    aliases: Dict[str, str] = {}
    for resolver in (
        _json_writer_function_aliases,
        _jsonl_writer_function_aliases,
        _toml_writer_function_aliases,
    ):
        aliases.update(
            resolver(
                tree,
                allowed_symbols=allowed_helpers,
            )
        )
    return aliases


def _canonical_surface_issue_rules(
    _module: ParsedPythonModule,
    *,
    workflow_jsonio_aliases: Set[str],
    writer_module_aliases: Set[str],
    writer_function_aliases: Dict[str, str],
    allowed_helpers: Set[str],
) -> object:
    return [
        *build_import_attribute_issue_rules(
            module=_WORKFLOW_JSONIO_MODULE,
            module_aliases=workflow_jsonio_aliases,
            specs=(
                ImportAttributeIssueSpec(
                    symbol='load_json_object',
                    import_issue_label=(
                        'fixed JSON mapping reader imports retired '
                        'workflow jsonio load_json_object helper'
                    ),
                    attribute_issue_label=(
                        'fixed JSON mapping reader uses retired '
                        'workflow jsonio load_json_object helper'
                    ),
                ),
            ),
        ),
        PrivateCallWrapperIssueRule(
            helper_name_resolver=bind_direct_or_attribute_helper_name_resolver(
                function_aliases=writer_function_aliases,
                module_aliases=writer_module_aliases,
                allowed_attribute_names=allowed_helpers,
            ),
            issue_label_builder=_private_writer_wrapper_issue_label,
        ),
    ]


def _retired_module_parts(module_name: str) -> Tuple[str, ...]:
    return tuple(part for part in module_name.split('.') if part)


def _bind_retired_module_projected_alias_resolver(
    module_name: str,
) -> Callable[[ast.AST], Set[str]]:
    parts = _retired_module_parts(module_name)
    import_projections = {
        '.'.join(parts[:index]): '.{}'.format('.'.join(parts[index:]))
        for index in range(1, len(parts))
    }
    from_import_projections = {
        ('.'.join(parts[:index]), parts[index]): '.{}'.format('.'.join(parts[index + 1 :]))
        for index in range(1, len(parts) - 1)
    }
    return bind_projected_module_alias_resolver(
        canonical_aliases=(module_name,),
        import_projections=import_projections,
        from_import_projections=from_import_projections,
    )


def _bound_retired_module(
    *,
    source_module: str,
    imported_name: str,
    retired_modules: Set[str],
) -> Optional[str]:
    if not source_module or not imported_name or imported_name == '*':
        return None
    candidate = f'{source_module}.{imported_name}'
    return candidate if candidate in retired_modules else None


def _collect_retired_module_surface_issues_impl(  # noqa: C901, PLR0913
    root: Path,
    *,
    rel_roots: Iterable[Path],
    retired_modules: Set[str],
    retired_module_alias_resolvers: Mapping[str, Callable[[ast.AST], Set[str]]],
    include_extensionless_roots: Iterable[Path] = (),
    allowed_paths: Iterable[Path] = (),
    module_cache: Optional[ParsedPythonModuleCache] = None,
    module_filter: Optional[_ParsedPythonFilter] = None,
    source_filter: Optional[_SourceFilter] = None,
    source_contains_any: Iterable[str] = (),
    source_contains_all: Iterable[str] = (),
) -> List[str]:
    def _collect_one(module: ParsedPythonModule) -> Iterable[str]:  # noqa: C901
        issues: List[str] = []
        projected_aliases_by_module = {
            module_name: resolver(module.tree)
            for module_name, resolver in retired_module_alias_resolvers.items()
        }
        for node in ast.walk(module.tree):
            if isinstance(node, ast.ImportFrom):
                source_module = str(node.module or '').strip()
                if source_module in retired_modules:
                    issues.append(
                        f'{module.rel_path_text}:{node.lineno}: {_retired_module_import_issue_label(source_module)}'
                    )
                    continue
                for alias in node.names:
                    bound_module = _bound_retired_module(
                        source_module=source_module,
                        imported_name=str(alias.name or '').strip(),
                        retired_modules=retired_modules,
                    )
                    if bound_module is None:
                        continue
                    issues.append(
                        f'{module.rel_path_text}:{node.lineno}: {_retired_module_import_issue_label(bound_module)}'
                    )
                continue
            if isinstance(node, ast.Import):
                for alias in node.names:
                    module_name = str(alias.name or '').strip()
                    if module_name not in retired_modules:
                        continue
                    issues.append(
                        f'{module.rel_path_text}:{node.lineno}: {_retired_module_import_issue_label(module_name)}'
                    )
                continue
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if not isinstance(func, ast.Attribute):
                continue
            base_name = attribute_chain(func.value)
            if not base_name:
                continue
            for module_name, module_aliases in projected_aliases_by_module.items():
                if base_name not in module_aliases:
                    continue
                issues.append(
                    f'{module.rel_path_text}:{node.lineno}: {_retired_module_call_issue_label(module_name)}'
                )
                break
        return issues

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


# ============================================================================
# Module State
# ============================================================================

_FORMATS_PACKAGE = 'di_effect_stdlib.config.loaders.formats'
_JSON_FORMAT_MODULE = f'{_FORMATS_PACKAGE}.json'
_JSONL_FORMAT_MODULE = f'{_FORMATS_PACKAGE}.jsonl'
_TOML_FORMAT_MODULE = f'{_FORMATS_PACKAGE}.toml'
_WORKFLOW_JSONIO_MODULE = 'di_effect_tooling.workflow.jsonio'
_WORKFLOW_PACKAGE = 'di_effect_tooling.workflow'
_workflow_jsonio_module_aliases = bind_projected_module_alias_resolver(
    canonical_aliases=(_WORKFLOW_JSONIO_MODULE,),
    import_projections={
        _WORKFLOW_JSONIO_MODULE: '',
        _WORKFLOW_PACKAGE: '.jsonio',
    },
    from_import_projections={
        (_WORKFLOW_PACKAGE, 'jsonio'): '',
    },
)
_json_writer_module_aliases = bind_projected_module_alias_resolver(
    canonical_aliases=(_JSON_FORMAT_MODULE,),
    import_projections={_JSON_FORMAT_MODULE: ''},
    from_import_projections={(_FORMATS_PACKAGE, 'json'): ''},
)
_jsonl_writer_module_aliases = bind_projected_module_alias_resolver(
    canonical_aliases=(_JSONL_FORMAT_MODULE,),
    import_projections={_JSONL_FORMAT_MODULE: ''},
    from_import_projections={(_FORMATS_PACKAGE, 'jsonl'): ''},
)
_toml_writer_module_aliases = bind_projected_module_alias_resolver(
    canonical_aliases=(_TOML_FORMAT_MODULE,),
    import_projections={_TOML_FORMAT_MODULE: ''},
    from_import_projections={(_FORMATS_PACKAGE, 'toml'): ''},
)
_json_writer_function_aliases = bind_imported_symbol_alias_map_resolver(module=_JSON_FORMAT_MODULE)
_jsonl_writer_function_aliases = bind_imported_symbol_alias_map_resolver(
    module=_JSONL_FORMAT_MODULE
)
_toml_writer_function_aliases = bind_imported_symbol_alias_map_resolver(module=_TOML_FORMAT_MODULE)
