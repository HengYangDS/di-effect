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
from typing import Optional
from typing import Pattern
from typing import Sequence

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    load_bound_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    require_frontloaded_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# CLI
# ============================================================================

MATCH_REGEX_OPTION = typer.Option(
    '',
    '--match-regex',
    help='Optional Python regular expression used to filter repo-relative paths.',
)

REQUIRE_BOUND_OPTION = typer.Option(
    False,
    '--require-bound',
    help='Fail when no governance-facts changed scope is bound.',
)

app = typer.Typer(help='Print bound changed-scope paths.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    *,
    match_regex: str = MATCH_REGEX_OPTION,
    require_bound: bool = REQUIRE_BOUND_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Print bound changed-scope paths."""
    return run_local_prepared_command(
        locals(),
        runner=_run,
    )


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


def _load_paths(args: DynamicValue) -> Optional[Sequence[str]]:
    root = repo_root()
    if bool(args.require_bound):
        return require_frontloaded_changed_scope_paths(root)
    return load_bound_changed_scope_paths(root)


def _compile_match_regex(raw: str) -> Optional[Pattern[str]]:
    token = str(raw or '').strip()
    if not token:
        return None
    try:
        return re.compile(token)
    except re.error as exc:
        emit_line(f'Changed scope paths failed: invalid --match-regex: {exc}', file=sys.stderr)
        return None


def _matching_paths(paths: Sequence[str], pattern: Optional[Pattern[str]]) -> Sequence[str]:
    if pattern is None:
        return tuple(paths)
    return tuple(path for path in paths if pattern.search(path))


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
