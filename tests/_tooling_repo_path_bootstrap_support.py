"""Static bootstrap-contract helpers for canonical entrypoint bootstrap tests."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

_REPO_IMPORT_RE = re.compile(r'^(from|import)\s+(repo_path_bootstrap|di_effect_|scripts\.)')
_RUNTIME_REPO_IMPORT_RE = re.compile(r'^(from|import)\s+(di_effect_|scripts\.)')
_ROOT_SCAN_TOKEN = 'for _repo_root in _SCRIPT_PATH.parents:'
_BOOTSTRAP_CALL_TOKENS = ('bootstrap_entrypoint(_SCRIPT_PATH)',)

# ============================================================================
# Public API
# ============================================================================


def collect_repo_path_bootstrap_offenders(relative_root: str) -> Tuple[str, ...]:
    """Return direct-entrypoint bootstrap-contract violations under one script root."""
    root = repository_root()
    offenders: List[str] = []
    for path in sorted((root / relative_root).rglob('*.py')):
        if path.name == '__init__.py':
            continue
        issues = _entrypoint_bootstrap_issues(path)
        if not issues:
            continue
        offenders.append(
            '{}: {}'.format(
                path.relative_to(root).as_posix(),
                '; '.join(issues),
            )
        )
    return tuple(offenders)


# ============================================================================
# Private Helpers
# ============================================================================


def _entrypoint_bootstrap_issues(path: Path) -> Tuple[str, ...]:
    """Return bootstrap-contract issues for one direct-run entrypoint."""
    text = path.read_text(encoding='utf-8')
    if "if __name__ == '__main__':" not in text:
        return ()

    first_repo_import = None
    first_runtime_repo_import = None
    root_scan_line = None
    bootstrap_call_line = None
    type_checking_indent: Optional[int] = None

    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.strip()
        indent = len(raw_line) - len(raw_line.lstrip())

        if type_checking_indent is not None:
            if stripped and indent <= type_checking_indent:
                type_checking_indent = None
            else:
                continue

        if indent == 0 and stripped.startswith('if TYPE_CHECKING:'):
            type_checking_indent = indent
            continue

        if indent != 0:
            continue

        if root_scan_line is None and _ROOT_SCAN_TOKEN in stripped:
            root_scan_line = lineno
        if bootstrap_call_line is None and any(
            token in stripped for token in _BOOTSTRAP_CALL_TOKENS
        ):
            bootstrap_call_line = lineno
        if first_repo_import is None and _REPO_IMPORT_RE.match(stripped):
            first_repo_import = lineno
        if first_runtime_repo_import is None and _RUNTIME_REPO_IMPORT_RE.match(stripped):
            first_runtime_repo_import = lineno

    if first_repo_import is None:
        return ()

    issues: List[str] = []
    if root_scan_line is None or root_scan_line > first_repo_import:
        issues.append('repo root discovery missing before first repo import')
    if first_runtime_repo_import is not None and (
        bootstrap_call_line is None or bootstrap_call_line > first_runtime_repo_import
    ):
        issues.append('bootstrap call missing before first top-level repo package import')
    return tuple(issues)
