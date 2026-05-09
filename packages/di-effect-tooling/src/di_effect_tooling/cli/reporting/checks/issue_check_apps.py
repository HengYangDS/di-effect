"""Typer app factories for declarative issue checks.

Responsibility: bind declarative issue-check contracts to Typer command surfaces.
Usage: import from package-owned check CLIs that expose RootIssueCheck or ScopedIssueCheck.
Boundary: Typer wiring only; check execution contracts live in root_issue_check.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import List
from typing import Optional
from typing import Union

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import ScopedIssueCheck
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import BASE_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import CHANGED_ONLY_OPTION
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import (
    CHANGED_SCOPE_PATHS_ARGUMENT,
)
from di_effect_tooling.cli.runtime_support.contracts.changed_scope import HEAD_OPTION
from di_effect_tooling.cli.runtime_support.contracts.targets import TARGETS_FILE_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.python.target_files import merge_scoped_target_strings

# ============================================================================
# Public API
# ============================================================================


def root_issue_check_app(
    check: Union[RootIssueCheck, Callable[[], RootIssueCheck]],
    *,
    help_text: str,
    paths_argument: Optional[DynamicValue] = None,
) -> object:
    """Build the standard Typer wrapper for a declaration-backed root issue check."""
    app = typer.Typer(help=help_text, add_completion=False)

    def _run_check(args: DynamicValue) -> int:
        declared_check = check if isinstance(check, RootIssueCheck) else check()
        paths = merge_scoped_target_strings(
            getattr(args, 'paths', ()) or (),
            targets_file=getattr(args, 'targets_file', None),
        )
        return declared_check.run(argv=tuple(paths))

    if paths_argument is not None:

        @app.command(name='run', help=help_text)
        def run_with_paths(
            ctx: typer.Context,
            config_path: Optional[str] = CONFIG_OPTION,
            config_section: Optional[str] = CONFIG_SECTION_OPTION,
            log_json: bool = LOG_JSON_OPTION,
            targets_file: Optional[Path] = TARGETS_FILE_OPTION,
            paths: Optional[List[str]] = paths_argument,
        ) -> int:
            """Run this declaration-backed root issue check."""
            return run_local_prepared_command(locals(), runner=_run_check)

        return app

    @app.command(name='run', help=help_text)
    def run_without_paths(
        ctx: typer.Context,
        config_path: Optional[str] = CONFIG_OPTION,
        config_section: Optional[str] = CONFIG_SECTION_OPTION,
        log_json: bool = LOG_JSON_OPTION,
    ) -> int:
        """Run this declaration-backed root issue check."""
        return run_local_prepared_command(locals(), runner=_run_check)

    return app


def scoped_issue_check_app(
    check: Union[ScopedIssueCheck, Callable[[], ScopedIssueCheck]],
    *,
    help_text: str,
) -> object:
    """Build the standard Typer wrapper for declaration-backed scoped issue checks."""
    app = typer.Typer(help=help_text, add_completion=False)

    def _run_check(args: DynamicValue) -> int:
        declared_check = check if isinstance(check, ScopedIssueCheck) else check()
        args.paths = merge_scoped_target_strings(
            getattr(args, 'paths', ()) or (),
            targets_file=getattr(args, 'targets_file', None),
        )
        return declared_check.run(args)

    @app.command(help=help_text)
    def run(
        ctx: typer.Context,
        changed_only: bool = CHANGED_ONLY_OPTION,
        base: Optional[str] = BASE_OPTION,
        head: Optional[str] = HEAD_OPTION,
        config_path: Optional[str] = CONFIG_OPTION,
        config_section: Optional[str] = CONFIG_SECTION_OPTION,
        log_json: bool = LOG_JSON_OPTION,
        targets_file: Optional[Path] = TARGETS_FILE_OPTION,
        paths: Optional[List[str]] = CHANGED_SCOPE_PATHS_ARGUMENT,
    ) -> int:
        """Run this declaration-backed scoped issue check."""
        return run_local_prepared_command(locals(), runner=_run_check)

    return app
