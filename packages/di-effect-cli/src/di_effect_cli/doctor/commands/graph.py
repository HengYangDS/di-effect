"""Doctor graph command registration.

Responsibility: Register the graph command with the doctor CLI.
Usage: Imported by the doctor app builder.
Boundary: Does not implement graph diagnostics logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional

import di_effect_cli.doctor.formatters as formatters
import di_effect_cli.doctor.io_utils as io_utils
import di_effect_cli.doctor.scripts as scripts
from di_effect_cli.console import rich_print
from di_effect_cli.doctor.serializers import emit_json

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'register_graph_command',
]

# ============================================================================
# Public API
# ============================================================================


def register_graph_command(doctor: Any, typer: Any) -> None:
    """Register the graph command with the doctor CLI.

    Args:
        doctor (Any): Typer app for doctor commands.
        typer (Any): Typer module for CLI options.
    """

    @doctor.command('graph')
    def graph(
        factory: Optional[str] = typer.Option(
            None,
            '--factory',
            help='Injector factory in module:attribute format',
        ),
        json_output: bool = typer.Option(
            False,
            '--json',
            help='Emit diagnostics as JSON',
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
        injector = scripts.load_injector(factory)
        diagnostics = injector.diagnostics()
        if json_output:
            emit_json(diagnostics)
        else:
            rich_print(formatters.format_diagnostics(diagnostics))
            if edges_summary:
                edge_stats = diagnostics.get('graph_edges', {}) or {}
                rich_print(
                    'Edge summary: strong={strong} lazy={lazy} total={total}'.format(
                        strong=edge_stats.get('strong', 0),
                        lazy=edge_stats.get('lazy', 0),
                        total=edge_stats.get('total', 0),
                    )
                )
        if graph_json:
            io_utils.write_output(
                graph_json,
                injector.dependency_graph.to_json(include_lazy=include_lazy),
            )
        if graph_mermaid:
            io_utils.write_output(
                graph_mermaid,
                injector.dependency_graph.to_mermaid(include_lazy=include_lazy),
            )
