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

from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
from di_effect_tooling.lint.text_suffixes import TEXT_SUFFIXES
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'AI signature residue'
CHECK_USAGE = build_command_plane_tool_text('repo.check.governance.ai-signature-residue')
CHECK_DESCRIPTION = 'Fail when tracked AI signature residue appears in repository files.'
CHECK_HINT = 'remove assistant-generated signatures, co-author footers, and noreply residues from tracked files'
EXCLUDED_PATHS = {
    'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/language/ai_signature_residue.py',
    'tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/language/test_ai_signature_residue.py',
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
CLI_CHECK = RootIssueCheck(
    title=CHECK_TITLE,
    collect_issues=lambda root: _collect_issues(root, _tracked_paths(root)),
    hint=CHECK_HINT,
    resolve_root=repo_root,
    usage=CHECK_USAGE,
    description=CHECK_DESCRIPTION,
)

# ============================================================================
# Private Helpers
# ============================================================================


def _tracked_paths(root: Path) -> List[str]:
    result = run_command(
        ['git', 'ls-files', '-z'],
        cwd=root,
        check=False,
        capture_output=True,
    )
    if int(command_exit_code(result)) != 0:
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
    normalized = str(path or '').strip().replace('\\', '/')
    if not normalized or normalized in EXCLUDED_PATHS:
        return False
    name = Path(normalized).name
    if name in ALWAYS_SCAN_FILENAMES:
        return True
    return Path(normalized).suffix.lower() in TEXT_SUFFIXES


def _collect_issues(root: Path, paths: Sequence[str]) -> List[str]:
    issues: List[str] = []
    for rel in paths:
        normalized = str(rel or '').strip().replace('\\', '/')
        if not _should_scan_path(normalized):
            continue
        path = root / normalized
        if not path.is_file():
            continue
        try:
            lines = read_lines(path, encoding='utf-8')
        except OSError:
            continue
        for line_no, line in enumerate(lines, start=1):
            compact = ' '.join(line.strip().split())
            for label, pattern in FORBIDDEN_PATTERNS:
                if pattern.search(line) is None:
                    continue
                snippet = compact[:120]
                issues.append(
                    f'{normalized}:{line_no} contains AI signature residue ({label}): {snippet!r}'
                )
    return sorted(set(issues))


# ============================================================================
# Main
# ============================================================================

main = issue_check_main(lambda: CLI_CHECK)
