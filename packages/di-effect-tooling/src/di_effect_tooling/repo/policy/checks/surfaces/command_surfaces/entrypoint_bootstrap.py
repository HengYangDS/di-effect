"""Entrypoint bootstrap issue collection helpers.

Responsibility: enforce governed direct-run bootstrap contracts before repo imports.
Usage: import from package-owned CLI surfaces or focused contract tests.
Boundary: repository issue collection only; no CLI bootstrap or terminal emission.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Entrypoint bootstrap'
CHECK_HINT = (
    'stable command surfaces must establish bootstrap import paths before repo imports '
    'and route through repo_path_bootstrap helpers'
)
RETIRED_ENTRYPOINT_ROOT = '__retired_root_scripts__'
SOURCE_SUFFIXES = ('.py',)
REPO_PATH_EXPECTED_ROOTS: Tuple[str, ...] = ()
RUN_BOOTSTRAP_ROOT = '__retired_root_scripts__/run'
IGNORED_PATHS = frozenset()
_ENTRYPOINT_GUARD_TEXT = "if __name__ == '__main__':"
_TYPE_CHECKING_PREFIX = 'if TYPE_CHECKING:'
_ROOT_SCAN_TEXT = 'for _repo_root in _SCRIPT_PATH.parents:'
_REPO_PATH_CALL_TEXT = 'bootstrap_entrypoint('
_REPO_IMPORT_RE = re.compile(r'^(from|import)\s+(repo_path_bootstrap|di_effect_)')
_RUNTIME_REPO_IMPORT_RE = re.compile(r'^(from|import)\s+di_effect_')
_REPO_PATH_IMPORT_RE = re.compile(r'^(from|import)\s+repo_path_bootstrap\b')

# ============================================================================
# Public API
# ============================================================================


def collect_entrypoint_bootstrap_issues(root: Path) -> List[str]:
    """Collect direct-run bootstrap contract issues for one repository root."""
    issues: List[str] = []
    for path in _iter_governed_entrypoints(root):
        rel_path = path.relative_to(root).as_posix()
        text = read_text(path, encoding='utf-8')
        if _resolve_contract(rel_path, text) != 'repo_path':
            continue
        issues.extend(_collect_repo_path_contract_issues(rel_path, text))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _ContractState:
    first_repo_import_line: Optional[int]
    first_runtime_repo_import_line: Optional[int]
    bootstrap_import_line: Optional[int]
    path_guard_line: Optional[int]
    bootstrap_call_line: Optional[int]


def _iter_governed_entrypoints(root: Path) -> Tuple[Path, ...]:
    base = root / RETIRED_ENTRYPOINT_ROOT
    if not base.is_dir():
        return ()
    found = []
    for path in iter_repo_paths_by_suffix(base, suffixes=SOURCE_SUFFIXES):
        rel_path = path.relative_to(root).as_posix()
        if rel_path in IGNORED_PATHS:
            continue
        text = read_text(path, encoding='utf-8')
        if _ENTRYPOINT_GUARD_TEXT not in text:
            continue
        if _resolve_contract(rel_path, text) is None:
            continue
        found.append(path)
    return tuple(found)


def _resolve_contract(rel_path: str, text: str) -> Optional[str]:
    if _ENTRYPOINT_GUARD_TEXT not in text or rel_path in IGNORED_PATHS:
        return None
    if any(
        rel_path == scan_root or rel_path.startswith(scan_root + '/')
        for scan_root in (*REPO_PATH_EXPECTED_ROOTS, RUN_BOOTSTRAP_ROOT)
    ):
        return 'repo_path'
    return None


def _collect_repo_path_contract_issues(rel_path: str, text: str) -> List[str]:
    state = _scan_repo_path_contract(text)
    issues: List[str] = []
    if state.bootstrap_import_line is None:
        issues.append(f'{rel_path}: direct-run entrypoint missing repo_path_bootstrap import')
        return issues
    if state.first_repo_import_line is not None and (
        state.path_guard_line is None or state.path_guard_line > state.first_repo_import_line
    ):
        issues.append(
            f'{rel_path}:{state.first_repo_import_line}: repo root discovery missing before first repo import'
        )
    if state.first_runtime_repo_import_line is not None and (
        state.bootstrap_call_line is None
        or state.bootstrap_call_line > state.first_runtime_repo_import_line
    ):
        issues.append(
            f'{rel_path}:{state.first_runtime_repo_import_line}: bootstrap_entrypoint(...) missing before first top-level repo package import'
        )
    return issues


def _scan_repo_path_contract(text: str) -> _ContractState:
    first_repo_import_line = None
    first_runtime_repo_import_line = None
    bootstrap_import_line = None
    path_guard_line = None
    bootstrap_call_line = None
    for lineno, stripped in _iter_top_level_lines(text):
        if path_guard_line is None and _ROOT_SCAN_TEXT in stripped:
            path_guard_line = lineno
        if bootstrap_import_line is None and _REPO_PATH_IMPORT_RE.match(stripped):
            bootstrap_import_line = lineno
        if bootstrap_call_line is None and _REPO_PATH_CALL_TEXT in stripped:
            bootstrap_call_line = lineno
        if first_repo_import_line is None and _REPO_IMPORT_RE.match(stripped):
            first_repo_import_line = lineno
        if first_runtime_repo_import_line is None and _RUNTIME_REPO_IMPORT_RE.match(stripped):
            first_runtime_repo_import_line = lineno
    return _ContractState(
        first_repo_import_line=first_repo_import_line,
        first_runtime_repo_import_line=first_runtime_repo_import_line,
        bootstrap_import_line=bootstrap_import_line,
        path_guard_line=path_guard_line,
        bootstrap_call_line=bootstrap_call_line,
    )


def _iter_top_level_lines(text: str) -> Iterable[Tuple[int, str]]:
    type_checking_indent: Optional[int] = None
    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.strip()
        indent = len(raw_line) - len(raw_line.lstrip())

        if type_checking_indent is not None:
            if stripped and indent <= type_checking_indent:
                type_checking_indent = None
            else:
                continue

        if indent == 0 and stripped.startswith(_TYPE_CHECKING_PREFIX):
            type_checking_indent = indent
            continue

        if indent != 0 or not stripped:
            continue
        yield lineno, stripped
