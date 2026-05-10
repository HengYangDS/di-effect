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

import di_effect_tooling.repo.policy.checks.surfaces.governance.language.ai_signature_residue as ai_signature_residue
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.result.cache import FingerprintIssueCheckCache
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import issue_check_main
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
EXCLUDED_PATHS = ai_signature_residue.EXCLUDED_PATHS
ALWAYS_SCAN_FILENAMES = ai_signature_residue.ALWAYS_SCAN_FILENAMES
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
    collect_issues=lambda root: _collect_issues(root, ai_signature_residue.tracked_paths(root)),
    hint=CHECK_HINT,
    resolve_root=repo_root,
    usage=CHECK_USAGE,
    description=CHECK_DESCRIPTION,
    cache=FingerprintIssueCheckCache(
        cache_env=ai_signature_residue.CACHE_ENV,
        cache_path_env=ai_signature_residue.CACHE_PATH_ENV,
        default_path=ai_signature_residue.DEFAULT_CACHE_PATH,
        version=ai_signature_residue.CACHE_VERSION,
        key=ai_signature_residue.CACHE_KEY,
        fingerprint_provider=ai_signature_residue.compute_ai_signature_residue_fingerprint,
    ),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_issues(root: Path, paths: Sequence[str]) -> List[str]:
    issues: List[str] = []
    for rel in paths:
        normalized = str(rel or '').strip().replace('\\', '/')
        if not ai_signature_residue.should_scan_path(normalized):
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
