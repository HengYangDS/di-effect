"""Python portability authority CLI.

Responsibility: detect redundant wrappers and retired local aliasing around canonical Python portability
authorities.
Usage: invoke via `di-effect repo check portability capability-authority`.
Boundary: CLI surface only; authority detection and policy loading stay package-owned.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

import di_effect_tooling.repo.python_portability.capability_authority_cache as capability_authority_cache
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.result.cache import FingerprintIssueCheckCache
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.repo.paths.strings import relative_posix_path_or_empty
from di_effect_tooling.repo.python_ast._passthrough import function_passthrough_target
from di_effect_tooling.repo.python_ast._passthrough import module_function_names
from di_effect_tooling.repo.python_ast._passthrough import module_import_aliases
from di_effect_tooling.repo.python_portability.capability_authority_policy import (
    PYTHON_PORTABILITY_AUTHORITIES,
)
from di_effect_tooling.repo.python_portability.capability_authority_policy import (
    PYTHON_PORTABILITY_AUTHORITY_CANONICAL_SOURCE_PATHS,
)
from di_effect_tooling.repo.python_portability.capability_authority_policy import (
    PYTHON_PORTABILITY_AUTHORITY_EXCLUDE_PATHS,
)
from di_effect_tooling.repo.python_portability.capability_authority_policy import (
    PYTHON_PORTABILITY_AUTHORITY_SCAN_ROOTS,
)
from di_effect_tooling.repo.python_portability.capability_authority_policy import (
    PYTHON_PORTABILITY_AUTHORITY_SCAN_SUFFIXES,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Python portability authority'
DEFAULT_COMMAND = build_command_plane_tool_text('repo.check.portability.capability-authority')
SCAN_ROOTS = PYTHON_PORTABILITY_AUTHORITY_SCAN_ROOTS
SCAN_SUFFIXES = PYTHON_PORTABILITY_AUTHORITY_SCAN_SUFFIXES
EXCLUDE_PATHS = frozenset(PYTHON_PORTABILITY_AUTHORITY_EXCLUDE_PATHS)
OWNER_PATHS = frozenset(PYTHON_PORTABILITY_AUTHORITY_CANONICAL_SOURCE_PATHS)
CANONICAL_TARGETS = {
    f'{authority.canonical_module}.{symbol}': authority.name
    for authority in PYTHON_PORTABILITY_AUTHORITIES
    for symbol in authority.canonical_symbols
}
_RETIRED_ALIAS_MODULE_PREFIXES = ('di_effect_compat.runtime.map_backend',)
_RETIRED_ALIAS_TOKENS = ('pmap',)

# ============================================================================
# Private Helpers
# ============================================================================


def _iter_scan_paths(root: Path) -> List[Path]:
    found: Dict[str, Path] = {}
    for rel_root in SCAN_ROOTS:
        base = root / rel_root
        if not base.exists():
            continue
        for path in iter_repo_paths_by_suffix(base, suffixes=SCAN_SUFFIXES):
            rel = relative_posix_path_or_empty(root, path)
            if not rel or rel in EXCLUDE_PATHS or rel in OWNER_PATHS:
                continue
            found.setdefault(rel, path)
    return [found[key] for key in sorted(found)]


def _contains_retired_alias_token(name: str) -> bool:
    lowered = str(name).strip().lower()
    return any(token in lowered for token in _RETIRED_ALIAS_TOKENS)


def _matches_retired_alias_target(target: str) -> bool:
    return any(
        target == prefix or target.startswith(f'{prefix}.')
        for prefix in _RETIRED_ALIAS_MODULE_PREFIXES
    )


def _authority_source_tokens() -> Tuple[str, ...]:
    tokens: List[str] = []
    tokens.extend(_RETIRED_ALIAS_MODULE_PREFIXES)
    tokens.extend(_RETIRED_ALIAS_TOKENS)
    for target in CANONICAL_TARGETS:
        token = str(target or '').strip()
        if not token:
            continue
        tokens.append(token)
        module, separator, _symbol = token.rpartition('.')
        if separator and module:
            tokens.append(module)
    return tuple(dict.fromkeys(item for item in tokens if item))


def _source_has_any_token(source: str, tokens: Iterable[str]) -> bool:
    return any(token in source for token in tokens)


def _retired_alias_issue(rel: str, line_no: int, local_name: str, target: str) -> str:
    return f'retired_capability_alias:{rel}:{line_no}:{local_name}->{target}'


def _retired_alias_issues(tree: ast.AST, *, rel: str) -> List[str]:  # noqa: C901
    issues: List[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                local_name = str(alias.asname or '').strip()
                target = str(alias.name or '').strip()
                if not local_name or not target:
                    continue
                if not _contains_retired_alias_token(local_name):
                    continue
                if not _matches_retired_alias_target(target):
                    continue
                issues.append(_retired_alias_issue(rel, int(node.lineno or 1), local_name, target))
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.level and node.level > 0:
            continue
        module = str(node.module or '').strip()
        if not module:
            continue
        for alias in node.names:
            if alias.name == '*':
                continue
            local_name = str(alias.asname or '').strip()
            if not local_name or not _contains_retired_alias_token(local_name):
                continue
            target = '{}.{}'.format(module, str(alias.name or '').strip())
            if not _matches_retired_alias_target(target):
                continue
            issues.append(_retired_alias_issue(rel, int(node.lineno or 1), local_name, target))
    return issues


def _resolve_wrapper_target(
    name: str,
    passthrough_targets: Dict[str, str],
    *,
    resolving: Optional[Set[str]] = None,
) -> str:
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


def _parse_authority_candidate(
    root: Path,
    path: Path,
    *,
    source_tokens: Tuple[str, ...],
) -> Tuple[str, Optional[ast.Module], List[str]]:
    rel = relative_posix_path_or_empty(root, path)
    try:
        text = read_text(path, encoding='utf-8')
    except FileNotFoundError:
        return rel, None, []
    if not _source_has_any_token(text, source_tokens):
        return rel, None, []
    try:
        return rel, ast.parse(text, filename=rel), []
    except SyntaxError as exc:
        return (
            rel,
            None,
            [
                'parse_error:{}:{}:{}'.format(
                    rel,
                    int(exc.lineno or 1),
                    str(exc.msg or 'syntax error'),
                )
            ],
        )


def _collect_wrappers(root: Path) -> Tuple[Dict[str, str], List[str]]:
    wrappers: Dict[str, str] = {}
    issues: List[str] = []
    source_tokens = _authority_source_tokens()
    for path in _iter_scan_paths(root):
        if not path.is_file():
            continue
        rel, tree, parse_issues = _parse_authority_candidate(
            root,
            path,
            source_tokens=source_tokens,
        )
        issues.extend(parse_issues)
        if tree is None:
            continue
        issues.extend(_retired_alias_issues(tree, rel=rel))
        aliases = module_import_aliases(tree, include_relative=False)
        function_names = module_function_names(tree)
        passthrough_targets: Dict[str, str] = {}
        for node in tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            target = function_passthrough_target(
                node,
                module_aliases=aliases,
                module_functions=function_names,
                allow_local_imports=True,
            )
            if target:
                passthrough_targets[node.name] = target
        for name in sorted(passthrough_targets):
            target = _resolve_wrapper_target(name, passthrough_targets)
            if not target:
                continue
            wrappers[f'{rel}:{name}'] = target
    return wrappers, issues


def _collect_issues(root: Path) -> List[str]:
    wrappers, issues = _collect_wrappers(root)
    for wrapper, target in sorted(wrappers.items()):
        issues.append(f'redundant_capability_wrapper:{wrapper}->{target}')
    return issues


def _cache_extra(root: Path) -> Optional[Dict[str, object]]:
    repo_state = capability_authority_cache.compute_python_portability_authority_repo_state(root)
    if repo_state is None:
        return None
    return {'repo_state': repo_state}


# ============================================================================
# Module State
# ============================================================================

CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=_collect_issues,
    hint=(
        'call canonical Python portability authorities by their real names; forwarding wrappers and retired local alias names are forbidden'
    ),
    usage=DEFAULT_COMMAND,
    description=(
        'Detect forwarding wrappers and retired local alias names around canonical Python portability authorities.'
    ),
    cache=FingerprintIssueCheckCache(
        cache_env=capability_authority_cache.CACHE_ENV,
        cache_path_env=capability_authority_cache.CACHE_PATH_ENV,
        default_path=capability_authority_cache.DEFAULT_CACHE_PATH,
        version=capability_authority_cache.CACHE_VERSION,
        key=capability_authority_cache.CACHE_KEY,
        fingerprint_provider=(
            capability_authority_cache.compute_python_portability_authority_fingerprint
        ),
        save_extra_provider=_cache_extra,
    ),
)


main = issue_check_main(lambda: CLI_CHECK)
