"""Lock-platform-marker CLI.

Responsibility: validate platform markers for platform-specific locked requirements.
Usage: invoke via `di-effect repo check dependencies lock-markers`.
Boundary: lockfile scanning and report emission only; platform marker policy stays local to this surface.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Iterable
from collections.abc import Sequence
from pathlib import Path
from typing import Annotated

from di_effect_stdlib.io.path_scan import iter_paths_by_root_glob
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

CHECK_TITLE = 'Lock platform markers'
CHECK_HINT = 'add platform markers to platform-specific lock entries'
CHECK_USAGE = build_command_plane_tool_text('repo.check.dependencies.lock-markers')
CHECK_DESCRIPTION = 'Ensure platform-specific packages in lock files include platform markers.'
_REQ_NAME_RE = re.compile(r'^([A-Za-z0-9_.-]+)')
_MARKER_TOKENS: dict[str, tuple[str, ...]] = {'pywin32': ('win32', 'windows')}
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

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
    """Run the lock platform marker check."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run_lock_platform_marker_check(args)


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_lock_files(root: Path) -> list[Path]:
    files = iter_paths_by_root_glob(
        root,
        ['.config/requirements/*.lock'],
        include_dirs=False,
    )
    return sorted(files)


def _iter_requirement_lines(path: Path) -> Iterable[tuple[int, str]]:
    for line_no, raw_line in enumerate(read_lines(path, encoding='utf-8'), 1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        if stripped.startswith(('-', '--')):
            continue
        yield line_no, stripped


def _extract_name(requirement_line: str) -> str | None:
    head = requirement_line.split(';', 1)[0].strip()
    match = _REQ_NAME_RE.match(head)
    if not match:
        return None
    raw = match.group(1).lower()
    return re.sub(r'[-_.]+', '-', raw)


def _marker_value(requirement_line: str) -> str:
    if ';' not in requirement_line:
        return ''
    return requirement_line.split(';', 1)[1].strip().lower()


def _validate_requirement_line(requirement_line: str) -> str | None:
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


def _collect_issues(lock_files: Sequence[Path], root: Path) -> list[str]:
    issues: list[str] = []
    for lock_file in lock_files:
        rel = lock_file.relative_to(root).as_posix()
        for line_no, requirement in _iter_requirement_lines(lock_file):
            error = _validate_requirement_line(requirement)
            if error is None:
                continue
            issues.append(f'{rel}:{line_no}: {error} ({requirement})')
    return issues


_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=lambda root: _collect_issues(_iter_lock_files(root), root),
    hint=CHECK_HINT,
    usage=CHECK_USAGE,
    description=CHECK_DESCRIPTION,
)


def _run_lock_platform_marker_check(_args: object) -> int:
    return _CHECK.run(usage=CHECK_USAGE)


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
