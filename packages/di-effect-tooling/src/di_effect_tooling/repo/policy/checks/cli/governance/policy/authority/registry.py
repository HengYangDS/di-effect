"""Validate the policy registry TOML."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from typing import Annotated
from typing import Any

from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_sys_path
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Policy registry'
CHECK_USAGE = build_command_plane_tool_text('repo.check.governance.policy-registry') + ' [PATH]'
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.governance.policy-registry')
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Validate the policy registry TOML.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    path: Annotated[
        str | None,
        cyclopts.Parameter(
            help='Optional policy registry TOML path.',
            show_default=False,
        ),
    ] = None,
    /,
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
    """Validate the policy registry TOML."""
    prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
        ignore=('path',),
    )
    return _run(str(path) if path is not None else None)


# ============================================================================
# Private Helpers
# ============================================================================


def _bootstrap_paths() -> None:
    apply_sys_path(repo_root())


def _load_policy_registry_loader() -> Callable[[str | None], Any]:
    from di_effect_data.metadata.registry.defaults import load_policy_registry

    return load_policy_registry


def _run(path: str | None) -> int:
    _bootstrap_paths()
    try:
        load_policy_registry = _load_policy_registry_loader()
    except ImportError as exc:
        emit_check_error(CHECK_TITLE, reason=f'unable to import policy registry loader: {exc}')
        return 1

    try:
        registry = load_policy_registry(path)
    except (OSError, TypeError, ValueError) as exc:
        location = path or 'default registry'
        emit_check_error(
            CHECK_TITLE,
            reason=f'failed to load {location}: {exc}',
        )
        return 1

    emit_check_success(
        CHECK_TITLE,
        detail=f'version {registry.version}; keys={len(registry.keys)}; profiles={len(registry.profiles)}',
    )
    return 0


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
