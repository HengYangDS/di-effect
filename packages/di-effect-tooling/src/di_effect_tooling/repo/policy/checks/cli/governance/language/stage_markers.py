"""Block opaque P* stage markers in active governance control-plane documents."""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Sequence
from pathlib import Path
from typing import Annotated

from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_USAGE = build_command_plane_tool_text('repo.check.governance.stage-markers')
CHECK_DESCRIPTION = 'Block opaque P* stage markers in active governance control-plane documents.'
CHECK_TITLE = 'Opaque stage marker'
CHECK_HINT = 'replace opaque P* stage markers with semantic identifiers or semantic stage names'
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}
TARGET_PATHS = (
    '.config/tooling/repo/work_tracking.toml',
    'docs/guides/reference/repo-governance-operating-model.md',
    'docs/guides/reference/repo-governance-executive-brief.md',
    'docs/guides/reference/docker-first-runtime-governance-roadmap.md',
    'docs/guides/reference/runbook-registry.md',
    'docs/architecture/lifecycle-and-diagnostics.md',
    'docs/guides/data-platform/spec-plan-runner.md',
    'docs/planning/archive/eco-004-architecture-map-and-progress-ledger.md',
    'docs/planning/archive/ir-001-execution-plan.md',
)
FORBIDDEN_PATTERNS: tuple[tuple[str, str], ...] = (
    (
        r'\bP(?:[0-9]|1[0-9]|20)-[0-9]{2}\b',
        'replace step ids with semantic prefixes (for example BI-01, BH-02, RG-03)',
    ),
    (
        r'\bP(?:[0-9]|1[0-9]|20)\b',
        'replace opaque stage tokens with semantic stage names',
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
    """Block opaque P* stage markers in active governance control-plane documents."""
    prepare_cyclopts_callback_args(locals(), explicit_options=_EXPLICIT_OPTIONS)
    return _CHECK.run(usage=CHECK_USAGE)


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_issues(root: Path, *, targets: Sequence[str] | None = None) -> list[str]:
    selected_targets = tuple(targets or TARGET_PATHS)
    resolved_targets, missing_targets = _resolve_target_files(root, selected_targets)
    issues: list[str] = list(missing_targets)
    compiled = [(re.compile(pattern), guidance) for pattern, guidance in FORBIDDEN_PATTERNS]
    for rel in resolved_targets:
        path = root / rel
        for line_no, line in enumerate(read_lines(path, encoding='utf-8'), 1):
            captured_spans: list[tuple[int, int]] = []
            for regex, guidance in compiled:
                for match in regex.finditer(line):
                    span = match.span()
                    if _overlaps_any(span, captured_spans):
                        continue
                    captured_spans.append(span)
                    issues.append(
                        f'{rel}:{line_no}: forbidden marker "{match.group(0)}" ({guidance})'
                    )
    return issues


def _resolve_target_files(root: Path, targets: Sequence[str]) -> tuple[list[str], list[str]]:
    resolved: list[str] = []
    missing: list[str] = []
    for rel in targets:
        path = root / rel
        if path.is_file():
            resolved.append(path.relative_to(root).as_posix())
            continue
        if path.is_dir():
            md_files = sorted(path.rglob('*.md'))
            if not md_files:
                missing.append(f'missing markdown files under target directory: {rel}')
                continue
            resolved.extend(file_path.relative_to(root).as_posix() for file_path in md_files)
            continue
        missing.append(f'missing target path: {rel}')
    unique_resolved = sorted(set(resolved))
    return unique_resolved, missing


def _overlaps_any(span: tuple[int, int], captured: Sequence[tuple[int, int]]) -> bool:
    left, right = span
    return any(left < old_right and right > old_left for old_left, old_right in captured)


# ============================================================================
# Module State
# ============================================================================

_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=_collect_issues,
    hint=CHECK_HINT,
    usage=CHECK_USAGE,
    description=CHECK_DESCRIPTION,
)

# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
