"""OpenSpec artifact-path contract CLI.

Responsibility: expose package-owned validation for canonical OpenSpec artifact and workflow paths.
Usage: invoke via ``di-effect repo openspec check artifact-paths`` or focused package CLI tests.
Boundary: CLI option binding and host-env delegation only; artifact-path inspection lives in runtime helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path
from typing import Annotated

import di_effect_tooling.repo.openspec_change.surface.artifact_paths.cache as artifact_paths_cache
import di_effect_tooling.repo.openspec_change.surface.artifact_paths.governed as artifact_paths_governed
import di_effect_tooling.repo.openspec_change.surface.artifact_paths.inspection as artifact_paths_inspection
from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_issue_check
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.artifact_defaults import OPENSPEC_ARTIFACTS
from di_effect_tooling.repo.host_env.runtime.reexec import maybe_reexec_module_in_host_env
from di_effect_tooling.repo.openspec_spec.cli._control import attach_control_args
from di_effect_tooling.repo.openspec_spec.cli._control import build_control_reexec_argv
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = artifact_paths_cache.CACHE_ENV
CACHE_PATH_ENV = artifact_paths_cache.CACHE_PATH_ENV
CACHE_VERSION = artifact_paths_cache.CACHE_VERSION
DEFAULT_CACHE_PATH = artifact_paths_cache.DEFAULT_CACHE_PATH
_MODULE_NAME = 'di_effect_tooling.repo.openspec_spec.cli.checks.artifact_paths'
_REEXEC_ENV = 'DI_EFFECT_REPO_OPENSPEC_ARTIFACT_PATHS_REEXEC'
PUBLIC_COMMAND = build_command_plane_tool_text('repo.openspec.check.artifact-paths')
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Fail when noncanonical OpenSpec artifact or workflow paths appear in governed text files.',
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
    """Run the OpenSpec artifact-path contract check."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run(
        attach_control_args(
            args,
            config_path=config_path,
            config_section=config_section,
            log_json=log_json,
        )
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_issues(root: Path) -> Sequence[str]:
    return artifact_paths_inspection.collect_issues(
        root,
        artifact_paths_governed.collect_governed_paths(root),
    )


def _run(args: object) -> int:
    cli_args = require_runtime_namespace(args)
    root = repo_root()
    reexec_exit_code = maybe_reexec_module_in_host_env(
        _MODULE_NAME,
        build_control_reexec_argv(cli_args),
        root=root,
        reexec_env=_REEXEC_ENV,
    )
    if reexec_exit_code is not None:
        return reexec_exit_code

    return run_fingerprint_issue_check(
        title='OpenSpec artifact path contract',
        root=root,
        cache_env=CACHE_ENV,
        cache_path_env=CACHE_PATH_ENV,
        default_path=DEFAULT_CACHE_PATH,
        cache_version=CACHE_VERSION,
        cache_key=artifact_paths_cache.CACHE_KEY,
        fingerprint_provider=lambda: artifact_paths_cache.compute_fingerprint(root),
        collect_issues=lambda: _collect_issues(root),
        hint=(
            f'use {OPENSPEC_ARTIFACTS.toolchain_probe.prefix}.<name>.json and canonical '
            'openspec change/spec/decision paths'
        ),
    )


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
