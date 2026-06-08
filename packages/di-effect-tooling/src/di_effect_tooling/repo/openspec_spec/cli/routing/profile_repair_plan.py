"""OpenSpec profile-repair plan CLI.

Responsibility: expose read-only profile-repair maintenance planning from routing evidence.
Usage: invoke via ``di-effect repo openspec profile-repair plan``.
Boundary: CLI option binding and artifact writing only; candidate projection lives in planner helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from typing import cast

from di_effect_core.runtime.clock.protocol import Clock
from di_effect_core.runtime.clock.system import system_clock
from di_effect_stdlib.runtime.time import format_utc_timestamp
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.artifact_defaults import OPENSPEC_ARTIFACTS
from di_effect_tooling.repo.host_env.runtime.reexec import maybe_reexec_module_in_host_env
from di_effect_tooling.repo.openspec_change.routing.profile_repair.plan import (
    DEFAULT_MAX_MARKDOWN_CANDIDATES,
)
from di_effect_tooling.repo.openspec_change.routing.profile_repair.plan import (
    build_profile_repair_plan,
)
from di_effect_tooling.repo.openspec_change.routing.profile_repair.plan import (
    render_profile_repair_plan_markdown,
)
from di_effect_tooling.repo.openspec_change.routing.snapshot.build import (
    build_routing_signal_snapshot,
)
from di_effect_tooling.repo.openspec_spec.cli._control import attach_control_args
from di_effect_tooling.repo.openspec_spec.cli._control import build_control_reexec_argv
from di_effect_tooling.repo.runtime.arguments.access import namespace_int
from di_effect_tooling.repo.runtime.arguments.access import namespace_str
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_output
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_output
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

REPORT_SCHEMA_VERSION = 1
_MODULE_NAME = 'di_effect_tooling.repo.openspec_spec.cli.routing.profile_repair_plan'
_REEXEC_ENV = 'DI_EFFECT_REPO_OPENSPEC_PROFILE_REPAIR_PLAN_REEXEC'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate a read-only OpenSpec profile-repair plan.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    output_json: str = typer.Option(
        OPENSPEC_ARTIFACTS.profile_repair_plan.report_json,
        '--output-json',
        help='Machine-readable profile repair plan path.',
    ),
    output_markdown: str = typer.Option(
        OPENSPEC_ARTIFACTS.profile_repair_plan.report_markdown,
        '--output-markdown',
        help='Markdown profile repair plan path.',
    ),
    max_markdown_candidates: int = typer.Option(
        DEFAULT_MAX_MARKDOWN_CANDIDATES,
        '--max-markdown-candidates',
        min=0,
        help='Maximum candidate rows to render in Markdown.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate a read-only OpenSpec profile-repair plan."""
    return run_local_prepared_command(
        locals(),
        runner=_run,
        post_prepare=lambda args: attach_control_args(
            args,
            config_path=config_path,
            config_section=config_section,
            log_json=log_json,
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _build_reexec_argv(args: RuntimeNamespace) -> Sequence[str]:
    tokens: Sequence[str] = []
    output_json = namespace_str(args, 'output_json').strip()
    output_markdown = namespace_str(args, 'output_markdown').strip()
    max_markdown_candidates = namespace_int(
        args,
        'max_markdown_candidates',
        default=DEFAULT_MAX_MARKDOWN_CANDIDATES,
    )
    if output_json != OPENSPEC_ARTIFACTS.profile_repair_plan.report_json:
        tokens = [*tokens, '--output-json', output_json]
    if output_markdown != (OPENSPEC_ARTIFACTS.profile_repair_plan.report_markdown or ''):
        tokens = [*tokens, '--output-markdown', output_markdown]
    if max_markdown_candidates != DEFAULT_MAX_MARKDOWN_CANDIDATES:
        tokens = [*tokens, '--max-markdown-candidates', str(max_markdown_candidates)]
    return build_control_reexec_argv(args, *tokens)


def _run(args: RuntimeNamespace, *, clock: Clock | None = None) -> int:
    root = repo_root()
    reexec_exit_code = maybe_reexec_module_in_host_env(
        _MODULE_NAME,
        _build_reexec_argv(args),
        root=root,
        reexec_env=_REEXEC_ENV,
    )
    if reexec_exit_code is not None:
        return reexec_exit_code

    active_clock = system_clock() if clock is None else clock
    routing_snapshot = build_routing_signal_snapshot(root)
    plan = build_profile_repair_plan(
        routing_snapshot,
        max_markdown_candidates=namespace_int(
            args,
            'max_markdown_candidates',
            default=DEFAULT_MAX_MARKDOWN_CANDIDATES,
        ),
    )
    payload: dict[str, object] = {
        'schema_version': REPORT_SCHEMA_VERSION,
        'generated_at': format_utc_timestamp(active_clock.utc_now()),
        'routing_summary': routing_snapshot.get('summary', {}),
        **plan,
    }
    output_json = namespace_str(args, 'output_json')
    output_markdown = namespace_str(args, 'output_markdown')
    json_path = write_json_mapping_output(root, output_json, payload)
    markdown_path = write_text_output(
        root,
        output_markdown,
        render_profile_repair_plan_markdown(payload),
    )
    raw_summary = payload.get('summary', {})
    summary = cast('Mapping[str, object]', raw_summary) if isinstance(raw_summary, dict) else {}
    emit_line(
        'Generated OpenSpec profile repair plan: candidates={} warnings={} json={} markdown={}'.format(
            _summary_int(summary, 'total_candidates'),
            _summary_int(summary, 'warning_count'),
            json_path,
            markdown_path,
        )
    )
    return 0


def _summary_int(summary: Mapping[str, object], key: str) -> int:
    value = summary.get(key, 0)
    if isinstance(value, int):
        return value
    return int(str(value or 0))


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
