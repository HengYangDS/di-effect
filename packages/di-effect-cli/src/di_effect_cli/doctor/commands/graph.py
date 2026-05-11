"""Doctor graph command registration.

Responsibility: Register the graph command with the doctor CLI.
Usage: Imported by the doctor app builder.
Boundary: Does not implement graph diagnostics logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

import di_effect_cli.doctor.output.formatters as formatters
import di_effect_cli.doctor.output.writers as output_writers
import di_effect_cli.doctor.runtime.command_support as command_support
from di_effect_cli.console import rich_print
from di_effect_cli.doctor.output.serializers import emit_json
from di_effect_compat.typing.dynamic import as_dynamic
from di_effect_tooling.cli.reporting.presentation import render_section
from di_effect_tooling.cli.runtime_support.contracts.surface import json_option
from di_effect_tooling.cli.runtime_support.typing.typer import TyperApp
from di_effect_tooling.cli.runtime_support.typing.typer import TyperModule

# ============================================================================
# Public API
# ============================================================================


def register_graph_command(doctor: TyperApp, typer: TyperModule) -> None:
    """Register the graph command with the doctor CLI."""

    @doctor.command('graph')
    def graph(
        factory: Optional[str] = typer.Option(
            None,
            '--factory',
            help='Injector factory in module:attribute format',
        ),
        json_output: bool = json_option(
            typer_module=typer,
            help_text='Emit diagnostics as JSON',
        ),
        graph_json: Optional[str] = typer.Option(
            None,
            '--graph-json',
            help='Write dependency graph JSON to a file (use "-" for stdout)',
        ),
        graph_mermaid: Optional[str] = typer.Option(
            None,
            '--graph-mermaid',
            '--mermaid',
            help='Write dependency graph Mermaid to a file (use "-" for stdout)',
        ),
        include_lazy: bool = typer.Option(
            True,
            '--include-lazy/--strong-only',
            help='Include lazy edges in graph exports.',
        ),
        edges_summary: bool = typer.Option(
            False,
            '--edges-summary',
            help='Include strong/lazy edge counts in the text output.',
        ),
    ) -> None:
        injector = as_dynamic(command_support.load_injector(factory))
        diagnostics = injector.diagnostics()
        if json_output:
            emit_json(diagnostics)
        else:
            rich_print(formatters.format_diagnostics(diagnostics))
            if edges_summary:
                edge_stats = diagnostics.get('graph_edges', {}) or {}
                rich_print(
                    render_section(
                        'Edge Summary',
                        rows=[
                            ('Strong', edge_stats.get('strong', 0)),
                            ('Lazy', edge_stats.get('lazy', 0)),
                            ('Total', edge_stats.get('total', 0)),
                        ],
                    )
                )
        if graph_json:
            output_writers.write_output(
                graph_json,
                injector.dependency_graph.to_json(include_lazy=include_lazy),
            )
        if graph_mermaid:
            output_writers.write_output(
                graph_mermaid,
                injector.dependency_graph.to_mermaid(include_lazy=include_lazy),
            )
