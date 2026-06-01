r"""Print bound changed-scope paths.

Responsibility: expose changed-scope path projection for CI shell gates that already received
frontloaded governance facts.
Usage: invoke via ``di-effect repo changed-scope paths --match-regex '\\.(md|rst)$'``.
Boundary: read-only path projection only; scope materialization remains in sibling commands.
"""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from collections.abc import Sequence
from re import Pattern
from typing import Annotated

from di_effect_core.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    load_bound_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    require_frontloaded_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

PUBLIC_COMMAND = build_command_plane_tool_text('repo.changed-scope.paths')
_EXPLICIT_OPTIONS = {
    'match_regex': ('--match-regex',),
    'require_bound': ('--require-bound',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Print bound changed-scope paths.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
    match_regex: Annotated[
        str,
        cyclopts.Parameter(
            name='--match-regex',
            help='Optional Python regular expression used to filter repo-relative paths.',
            show_default=False,
        ),
    ] = '',
    require_bound: Annotated[
        bool,
        cyclopts.Parameter(
            name='--require-bound',
            negative=False,
            help='Fail when no governance-facts changed scope is bound.',
            show_default=False,
        ),
    ] = False,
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
    """Print bound changed-scope paths."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run(args)


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: DynamicValue) -> int:
    try:
        paths = _load_paths(args)
    except (RuntimeError, ValueError) as exc:
        emit_line(f'Changed scope paths failed: {exc}', file=sys.stderr, level='error')
        return 2 if bool(args.require_bound) else 1
    if paths is None:
        if bool(args.require_bound):
            emit_line(
                'Changed scope paths failed: no governance-facts scope is bound.', file=sys.stderr
            )
            return 2
        return 0
    pattern = _compile_match_regex(str(args.match_regex or ''))
    if pattern is None and str(args.match_regex or '').strip():
        return 2
    for path in _matching_paths(paths, pattern):
        emit_line(path)
    return 0


def _load_paths(args: DynamicValue) -> Sequence[str] | None:
    root = repo_root()
    if bool(args.require_bound):
        return require_frontloaded_changed_scope_paths(root)
    return load_bound_changed_scope_paths(root)


def _compile_match_regex(raw: str) -> Pattern[str] | None:
    token = str(raw or '').strip()
    if not token:
        return None
    try:
        return re.compile(token)
    except re.error as exc:
        emit_line(f'Changed scope paths failed: invalid --match-regex: {exc}', file=sys.stderr)
        return None


def _matching_paths(paths: Sequence[str], pattern: Pattern[str] | None) -> Sequence[str]:
    if pattern is None:
        return tuple(paths)
    return tuple(path for path in paths if pattern.search(path))


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
