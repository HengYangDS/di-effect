"""Ensure platform-specific packages in lock files include platform markers."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_REQ_NAME_RE = re.compile(r'^([A-Za-z0-9_.-]+)')
_MARKER_TOKENS: Dict[str, Tuple[str, ...]] = {
    'pywinpty': ('win32', 'windows'),
    'pywin32': ('win32', 'windows'),
}

# ============================================================================
# Helpers
# ============================================================================


def _iter_lock_files(root: Path) -> List[Path]:
    """Return all lock files under .config/requirements."""
    files = iter_paths_by_root_glob(
        root,
        ['.config/requirements/*.lock'],
        include_dirs=False,
    )
    return sorted(files)


def _iter_requirement_lines(path: Path) -> Iterable[Tuple[int, str]]:
    """Yield requirement-like lines with line numbers from a lock file."""
    for line_no, raw_line in enumerate(read_text(path, encoding='utf-8-sig').splitlines(), 1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        if stripped.startswith(('-', '--')):
            continue
        yield line_no, stripped


def _extract_name(requirement_line: str) -> Optional[str]:
    """Extract normalized requirement name from a lock line."""
    head = requirement_line.split(';', 1)[0].strip()
    match = _REQ_NAME_RE.match(head)
    if not match:
        return None
    raw = match.group(1).lower()
    return re.sub(r'[-_.]+', '-', raw)


def _marker_value(requirement_line: str) -> str:
    """Return normalized marker expression (or empty string)."""
    if ';' not in requirement_line:
        return ''
    return requirement_line.split(';', 1)[1].strip().lower()


def _validate_requirement_line(requirement_line: str) -> Optional[str]:
    """Validate one requirement line and return an error when invalid."""
    name = _extract_name(requirement_line)
    if not name:
        return None
    expected_tokens = _MARKER_TOKENS.get(name)
    if not expected_tokens:
        return None
    marker = _marker_value(requirement_line)
    if not marker:
        return f'{name} must include a platform marker'
    if not any(token in marker for token in expected_tokens):
        return f'{name} marker must reference one of ' + ', '.join(
            f'"{token}"' for token in expected_tokens
        )
    return None


def _collect_issues(lock_files: Sequence[Path], root: Path) -> List[str]:
    """Collect lock marker issues."""
    issues: List[str] = []
    for lock_file in lock_files:
        rel = lock_file.relative_to(root).as_posix()
        for line_no, requirement in _iter_requirement_lines(lock_file):
            error = _validate_requirement_line(requirement)
            if error is None:
                continue
            issues.append(f'{rel}:{line_no}: {error} ({requirement})')
    return issues


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the lock platform marker check."""
    root = repo_root()
    lock_files = _iter_lock_files(root)
    issues = _collect_issues(lock_files, root)
    if issues:
        emit_check_failure_report(
            'Lock platform markers',
            issues=issues,
            hint='add platform markers to platform-specific lock entries',
        )
        return 1
    emit_check_success('Lock platform markers')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
