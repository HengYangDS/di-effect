"""Shared allowlist-runtime adoption issue collection helpers.

Responsibility: force path-keyed allowlist policy surfaces to reuse the shared allowlist runtime.
Usage: import from package-owned CLI surfaces or focused contract tests.
Boundary: repository issue collection only; no CLI bootstrap or terminal emission.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Dict
from typing import FrozenSet
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Shared allowlist runtime adoption'
CHECK_HINT = (
    'path-keyed allowlist policy surfaces must import '
    'di_effect_tooling.repo.policy.checks.allowlist_state and reuse '
    'collect_existing_allowlist_entries(...) plus collect_stale_allowlist_issues(...)'
)
SOURCE_ROOTS = ('packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks',)
SOURCE_SUFFIXES = ('.py',)
ALLOWLIST_ISSUE_MARKERS = (
    'stale_allowlist_',
    'missing_allowlist_',
    'allowlisted path not found',
    'allowlisted deprecated import path',
    'native fnmatch allowlist entry',
)
ALLOWLIST_RUNTIME_MODULE = 'di_effect_tooling.repo.policy.checks.allowlist_state'
IGNORED_SOURCE_PATHS: FrozenSet[str] = frozenset(
    {
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/allowlist_state.py',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/migration/allowlist.py',
    }
)
REQUIRED_RUNTIME_CALLS = (
    'collect_existing_allowlist_entries',
    'collect_stale_allowlist_issues',
)

# ============================================================================
# Public API
# ============================================================================


def collect_allowlist_runtime_adoption_issues(root: Path) -> List[str]:
    """Collect shared allowlist-runtime adoption issues for governed policy surfaces."""
    issues: List[str] = []
    for rel_path, text in _iter_candidate_sources(root):
        issues.extend(_collect_source_issues(rel_path, text))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_candidate_sources(root: Path) -> Tuple[Tuple[str, str], ...]:
    found: Dict[str, str] = {}
    for rel_root in SOURCE_ROOTS:
        base = root / rel_root
        if not base.is_dir():
            continue
        for path in iter_repo_paths_by_suffix(base, suffixes=SOURCE_SUFFIXES):
            rel_path = path.relative_to(root).as_posix()
            if rel_path in IGNORED_SOURCE_PATHS:
                continue
            text = read_text(path, encoding='utf-8')
            if any(marker in text for marker in ALLOWLIST_ISSUE_MARKERS):
                found.setdefault(rel_path, text)
    return tuple((rel_path, found[rel_path]) for rel_path in sorted(found))


def _collect_source_issues(rel_path: str, text: str) -> List[str]:
    tree, parse_issue = _parse_source(text, rel_path)
    if parse_issue is not None:
        return [parse_issue]
    if tree is None:
        return [f'{rel_path}: unable to inspect shared allowlist runtime adoption']
    issues: List[str] = []
    if not _has_runtime_import(tree):
        issues.append(
            f'path-keyed allowlist surface missing shared allowlist runtime import: {rel_path}'
        )
    called_symbols = _collect_called_symbols(tree)
    for symbol in REQUIRED_RUNTIME_CALLS:
        if symbol in called_symbols:
            continue
        issues.append(
            f'path-keyed allowlist surface missing shared allowlist runtime call {symbol}(...): {rel_path}'
        )
    return issues


def _parse_source(text: str, rel_path: str) -> Tuple[Optional[ast.AST], Optional[str]]:
    try:
        return ast.parse(text, filename=rel_path), None
    except SyntaxError as exc:
        return (
            None,
            '{}:{} could not be parsed while checking shared allowlist runtime adoption: {}'.format(
                rel_path,
                int(exc.lineno or 1),
                str(exc.msg or 'syntax error'),
            ),
        )


def _has_runtime_import(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module == ALLOWLIST_RUNTIME_MODULE:
                return True
            continue
        if not isinstance(node, ast.Import):
            continue
        if any(alias.name == ALLOWLIST_RUNTIME_MODULE for alias in node.names):
            return True
    return False


def _collect_called_symbols(tree: ast.AST) -> FrozenSet[str]:
    found: Set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        target = _call_target(node.func)
        for symbol in REQUIRED_RUNTIME_CALLS:
            if target == symbol or target.endswith('.' + symbol):
                found.add(symbol)
    return frozenset(found)


def _call_target(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        parent = _call_target(node.value)
        if not parent:
            return ''
        return f'{parent}.{node.attr}'
    return ''
