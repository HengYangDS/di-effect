"""Validate the policy registry TOML."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Optional

from di_effect_tooling.cli.reporting.checks.command_lifecycle import parsed_check_main
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.runtime_support.parsing.arguments import compact_namespace_parser
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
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

# ============================================================================
# Private Helpers
# ============================================================================


def _run_policy_registry_check(args: object) -> int:
    cli_args = require_runtime_namespace(args)
    return _run(cli_args.path)


def _optional_single_path(value: object) -> Optional[str]:
    paths = tuple(value) if isinstance(value, tuple) else (value,)
    if not paths:
        return None
    if len(paths) > 1:
        message = f'unexpected argument: {paths[1]}'
        raise ValueError(message)
    return str(paths[0])


def _bootstrap_paths() -> None:
    apply_sys_path(repo_root())


def _load_policy_registry_loader() -> Callable[[Optional[str]], Any]:
    from di_effect_data.metadata.registry.defaults import load_policy_registry

    return load_policy_registry


def _run(path: Optional[str]) -> int:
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
# Module State
# ============================================================================

main = parsed_check_main(
    CHECK_TITLE,
    usage=CHECK_USAGE,
    description='Validate the policy registry TOML.',
    parse_args=compact_namespace_parser(
        allow_positionals=True,
        positional_name='path',
        value_converters={'path': _optional_single_path},
    ),
    run_check=lambda args: _run_policy_registry_check(require_runtime_namespace(args)),
)
