#!/usr/bin/env python
"""Fail when tracked AI signature residue appears in repository files."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List
from typing import Pattern
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.lint.text_suffixes import TEXT_SUFFIXES
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
EXCLUDED_PATHS = {
    'scripts/checks/check_no_ai_signature_residue.py',
    'tests/unit/scripts/test_check_no_ai_signature_residue.py',
}
ALWAYS_SCAN_FILENAMES = {
    '.aiignore',
    '.gitattributes',
    '.gitignore',
    '.gitmodules',
    'AGENTS.md',
    'Dockerfile',
    'LICENSE',
    'NOTICE.md',
    'README.md',
    'justfile',
}
FORBIDDEN_PATTERNS: Tuple[Tuple[str, Pattern], ...] = (
    (
        'generated-with signature',
        re.compile(r'(?i)\bgenerated with\b'),
    ),
    (
        'co-authored-by footer',
        re.compile(r'(?i)\bco-authored-by\s*:'),
    ),
    (
        'noreply email residue',
        re.compile(r'(?i)\bnoreply@[A-Za-z0-9._-]+(?:\.[A-Za-z0-9._-]+)+\b'),
    ),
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


def _should_scan_path(path: str) -> bool:
    """Return True when one tracked path should be scanned for signature residue."""
    normalized = str(path or '').strip().replace('\\', '/')
    if not normalized or normalized in EXCLUDED_PATHS:
        return False
    name = Path(normalized).name
    if name in ALWAYS_SCAN_FILENAMES:
        return True
    return Path(normalized).suffix.lower() in TEXT_SUFFIXES


def _collect_issues(root: Path, paths: Sequence[str]) -> List[str]:
    """Return AI signature residue issues across tracked text files."""
    issues: List[str] = []
    for rel in paths:
        normalized = str(rel or '').strip().replace('\\', '/')
        if not _should_scan_path(normalized):
            continue
        path = root / normalized
        if not path.is_file():
            continue
        try:
            lines = read_text(path, encoding='utf-8-sig', errors='replace').splitlines()
        except OSError:
            continue
        for line_no, line in enumerate(lines, start=1):
            compact = ' '.join(line.strip().split())
            for label, pattern in FORBIDDEN_PATTERNS:
                if pattern.search(line) is None:
                    continue
                snippet = compact[:120]
                issues.append(
                    '{0}:{1} contains AI signature residue ({2}): {3!r}'.format(
                        normalized,
                        line_no,
                        label,
                        snippet,
                    )
                )
    return sorted(set(issues))


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    issues = _collect_issues(root, _tracked_paths(root))
    if issues:
        emit_check_failure_report(
            'AI signature residue',
            issues=issues,
            hint='remove assistant-generated signatures, co-author footers, and noreply residues from tracked files',
        )
        return 1
    emit_check_success('AI signature residue')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
