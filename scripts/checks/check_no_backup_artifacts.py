#!/usr/bin/env python
"""Fail when tracked backup/residual artifact files exist in the repository.

Exit codes:
  0: no tracked backup artifacts
  1: tracked backup artifacts detected
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Sequence

from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_BACKUP_PATTERNS = (
    '*.bak',
    '*.bak_*',
    '*.orig',
    '*.rej',
    '*~',
)
_FORBIDDEN_SEGMENTS = (
    '/__pycache__/',
    '/.pytest_cache/',
)

# ============================================================================
# Helpers
# ============================================================================


def _tracked_paths(root: Path) -> List[str]:
    """Return tracked git paths in normalized slash form."""
    result = run_command(
        ['git', 'ls-files', '-z'],
        cwd=root,
        check=False,
        capture_output=True,
    )
    if int(result.returncode) != 0:
        return []
    raw = str(result.stdout or '')
    items = [token.strip().replace('\\', '/') for token in raw.split('\x00')]
    existing: List[str] = []
    for item in items:
        if not item:
            continue
        if not (root / item).exists():
            continue
        existing.append(item)
    return existing


def _collect_issues(paths: Sequence[str]) -> List[str]:
    """Return tracked backup/residual artifact issues."""
    issues: List[str] = []
    for raw in paths:
        path = str(raw or '').strip().replace('\\', '/')
        if not path:
            continue
        lower = path.lower()
        for token in _FORBIDDEN_SEGMENTS:
            if token in f'/{lower}':
                issues.append(f'tracked runtime residue path detected: {path}')
                break
        name = Path(path).name
        for pattern in _BACKUP_PATTERNS:
            if Path(name).match(pattern):
                issues.append(f'tracked backup artifact detected: {path}')
                break
    return sorted(set(issues))


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    issues = _collect_issues(_tracked_paths(root))
    if issues:
        emit_check_failure_report(
            'Backup/residual artifacts',
            issues=issues,
            hint='remove tracked backup/residual files and runtime residue to keep no-legacy guarantees',
        )
        return 1
    emit_check_success('Backup/residual artifacts')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
