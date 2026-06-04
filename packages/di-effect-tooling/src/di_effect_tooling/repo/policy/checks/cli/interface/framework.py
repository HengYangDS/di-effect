"""Validate tracked CLI framework rules.

Responsibility: expose CLI framework validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check cli framework`` or focused package CLI tests.
Boundary: CLI option binding and report emission only; inspection logic lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Annotated

from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_issue_check
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.policy.checks.surfaces.cli._framework.policy import (
    CLI_FRAMEWORK_DEFAULT_PATHS,
)
from di_effect_tooling.repo.policy.checks.surfaces.cli.framework import CACHE_ENV
from di_effect_tooling.repo.policy.checks.surfaces.cli.framework import CACHE_KEY
from di_effect_tooling.repo.policy.checks.surfaces.cli.framework import CACHE_PATH_ENV
from di_effect_tooling.repo.policy.checks.surfaces.cli.framework import CACHE_VERSION
from di_effect_tooling.repo.policy.checks.surfaces.cli.framework import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.cli.framework import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.cli.framework import DEFAULT_CACHE_PATH
from di_effect_tooling.repo.policy.checks.surfaces.cli.framework import (
    collect_cli_framework_migration_proof_gate_issues,
)
from di_effect_tooling.repo.policy.checks.surfaces.cli.framework import (
    collect_cli_framework_violations,
)
from di_effect_tooling.repo.policy.checks.surfaces.cli.framework import (
    compute_cli_framework_fingerprint,
)
from di_effect_tooling.repo.runtime.arguments.access import namespace_optional_str
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.arguments.sequences import namespace_str_list
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_USAGE = (
    build_command_plane_tool_text('repo.check.cli.framework') + ' [--root PATH] [--path PATH]...'
)
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.cli.framework')
_EXPLICIT_OPTIONS = {
    'root': ('--root',),
    'paths': ('--path',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Ensure CLI modules avoid argparse and direct click/typer imports.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
    root: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--root',
            help='Repository root override.',
            show_default=False,
        ),
    ] = None,
    paths: Annotated[
        list[str] | None,
        cyclopts.Parameter(
            name='--path',
            negative_iterable=(),
            help='Pathspec to scan; repeat for multiple pathspecs.',
            show_default=False,
        ),
    ] = None,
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
    """Ensure CLI modules avoid argparse and direct click/typer imports."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run_cli_framework_import_check(args)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_cli_framework_import_check(args: RuntimeNamespace) -> int:
    root_arg = namespace_optional_str(args, 'root')
    root = repo_root() if root_arg is None else Path(root_arg).resolve()
    paths = namespace_str_list(args, 'paths')
    pathspecs = tuple(paths) if paths else CLI_FRAMEWORK_DEFAULT_PATHS
    return run_fingerprint_issue_check(
        title=CHECK_TITLE,
        root=root,
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        cache_version=CACHE_VERSION,
        cache_key=CACHE_KEY,
        fingerprint_provider=lambda: compute_cli_framework_fingerprint(root, pathspecs),
        collect_issues=lambda: _framework_issues(root, pathspecs),
        hint=CHECK_HINT,
    )


def _framework_issues(root: Path, pathspecs: tuple[str, ...]) -> tuple[str, ...]:
    import_issues = tuple(
        f'{rel_path}:{lineno}: {line}'
        for rel_path, lineno, line in collect_cli_framework_violations(root, pathspecs)
    )
    return import_issues + tuple(collect_cli_framework_migration_proof_gate_issues())


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
