"""OpenSpec routing-signals generation CLI.

Responsibility: expose package-owned generation of advisory OpenSpec routing-signal reports.
Usage: invoke via ``di-effect repo openspec routing-signals`` or focused package CLI tests.
Boundary: CLI option binding and host-env delegation only; routing snapshot and rendering live in runtime helpers.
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
from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import (
    render_routing_signal_markdown,
)
from di_effect_tooling.repo.openspec_change.routing.snapshot.build import (
    build_routing_signal_snapshot,
)
from di_effect_tooling.repo.openspec_spec.cli._control import attach_control_args
from di_effect_tooling.repo.openspec_spec.cli._control import build_control_reexec_argv
from di_effect_tooling.repo.runtime.arguments.access import namespace_str
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.artifacts.writing.json_mapping import write_json_mapping_output
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_output
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

REPORT_SCHEMA_VERSION = 4
_MODULE_NAME = 'di_effect_tooling.repo.openspec_spec.cli.routing.signals'
_REEXEC_ENV = 'DI_EFFECT_REPO_OPENSPEC_ROUTING_SIGNALS_REEXEC'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate OpenSpec routing-signal evidence.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    output_json: str = typer.Option(
        OPENSPEC_ARTIFACTS.routing_signals.report_json,
        '--output-json',
        help='Machine-readable report path.',
    ),
    output_markdown: str = typer.Option(
        OPENSPEC_ARTIFACTS.routing_signals.report_markdown,
        '--output-markdown',
        help='Markdown summary report path.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate the OpenSpec routing-signal reports."""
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
    if output_json != OPENSPEC_ARTIFACTS.routing_signals.report_json:
        tokens = [*tokens, '--output-json', output_json]
    if output_markdown != (OPENSPEC_ARTIFACTS.routing_signals.report_markdown):
        tokens = [*tokens, '--output-markdown', output_markdown]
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
    snapshot = build_routing_signal_snapshot(root)
    payload: dict[str, object] = {
        'schema_version': REPORT_SCHEMA_VERSION,
        'generated_at': format_utc_timestamp(active_clock.utc_now()),
        **snapshot,
    }
    output_json = namespace_str(args, 'output_json')
    output_markdown = namespace_str(args, 'output_markdown')
    json_path = write_json_mapping_output(root, output_json, payload)
    markdown_path = write_text_output(
        root,
        output_markdown,
        render_routing_signal_markdown(payload),
    )
    raw_summary = payload.get('summary', {})
    summary = cast('Mapping[str, object]', raw_summary) if isinstance(raw_summary, dict) else {}
    emit_line(
        'Generated OpenSpec routing signals: resolved={} unresolved={} json={} markdown={}'.format(
            _summary_int(summary, 'resolved_entries'),
            _summary_int(summary, 'unresolved_routes'),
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
