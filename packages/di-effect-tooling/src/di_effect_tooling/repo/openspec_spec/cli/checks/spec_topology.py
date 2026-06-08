"""OpenSpec live spec topology CLI.

Responsibility: expose package-owned validation for duplicate live spec requirement and scenario
topology anchors.
Usage: invoke via ``di-effect repo openspec check spec-topology`` or focused package CLI tests.
Boundary: CLI option binding and host-env delegation only; topology parsing lives in validation
helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Annotated

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.host_env.runtime.reexec import maybe_reexec_module_in_host_env
from di_effect_tooling.repo.openspec_spec.cli._control import attach_control_args
from di_effect_tooling.repo.openspec_spec.cli._control import build_control_reexec_argv
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.discovery import (
    live_capability_dirs,
)
from di_effect_tooling.repo.openspec_spec.validation.checks import validate_live_spec_topology
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_MODULE_NAME = 'di_effect_tooling.repo.openspec_spec.cli.checks.spec_topology'
_REEXEC_ENV = 'DI_EFFECT_REPO_OPENSPEC_SPEC_TOPOLOGY_REEXEC'
PUBLIC_COMMAND = build_command_plane_tool_text('repo.openspec.check.spec-topology')
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Fail when live OpenSpec specs contain ambiguous requirement or scenario topology.',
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
            help='TOML table path for config defaults.',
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
    """Run the OpenSpec live spec topology check."""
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


def _collect_validation_state(root: Path) -> tuple[tuple[str, ...], int]:
    specs = tuple(_live_spec_text_rows(root))
    issues = validate_live_spec_topology(specs)
    return issues, len(specs)


def _live_spec_text_rows(root: Path) -> tuple[tuple[str, str], ...]:
    rows: list[tuple[str, str]] = []
    for capability_dir in live_capability_dirs(root):
        spec_path = capability_dir / 'spec.md'
        rows.append(
            (spec_path.relative_to(root).as_posix(), read_text(spec_path, encoding='utf-8'))
        )
    return tuple(rows)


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

    issues, spec_count = _collect_validation_state(root)
    return emit_issue_check_outcome(
        'OpenSpec spec topology',
        rows=[('Live specs', spec_count)],
        issues=issues,
        hint='rename duplicate or blank live spec headings through an explicit OpenSpec change',
        issue_title='Topology issues',
        success_detail='live spec topology anchors are unique and traceable',
    )


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
