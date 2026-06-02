"""Fail when tracked AI signature residue appears in repository files."""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Sequence
from pathlib import Path
from re import Pattern
from typing import Annotated

import di_effect_tooling.repo.policy.checks.surfaces.governance.language.ai_signature_residue as ai_signature_residue
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.result.cache import fingerprint_issue_check_cache
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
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
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}
EXCLUDED_PATHS = ai_signature_residue.EXCLUDED_PATHS
ALWAYS_SCAN_FILENAMES = ai_signature_residue.ALWAYS_SCAN_FILENAMES
FORBIDDEN_PATTERNS: tuple[tuple[str, Pattern], ...] = (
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
# CLI
# ============================================================================

app = cyclopts.App(
    name=CHECK_USAGE,
    help=CHECK_DESCRIPTION,
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Fail when tracked AI signature residue appears in repository files."""
    prepare_cyclopts_callback_args(locals(), explicit_options=_EXPLICIT_OPTIONS)
    return _CHECK.run(usage=CHECK_USAGE)


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_issues(root: Path, paths: Sequence[str]) -> list[str]:
    issues: list[str] = []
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
# Module State
# ============================================================================

_CHECK = RootIssueCheck(
    title=CHECK_TITLE,
    collect_issues=lambda root: _collect_issues(root, ai_signature_residue.tracked_paths(root)),
    hint=CHECK_HINT,
    resolve_root=repo_root,
    usage=CHECK_USAGE,
    description=CHECK_DESCRIPTION,
    cache=fingerprint_issue_check_cache(
        ai_signature_residue,
        fingerprint_provider=ai_signature_residue.compute_ai_signature_residue_fingerprint,
    ),
)

# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
