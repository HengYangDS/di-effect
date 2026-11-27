"""Doctor graph command.

Responsibility: Declare the graph command of the doctor CLI.
Usage: Registered by the doctor app builder.
Boundary: Does not implement graph diagnostics logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Annotated

from cyclopts import App
from cyclopts import Parameter

import di_effect_cli.doctor.output.formatters as formatters
import di_effect_cli.doctor.output.writers as output_writers
import di_effect_cli.doctor.runtime.injectors as injectors
from di_effect_cli.console import rich_print
from di_effect_cli.doctor.output.serializers import emit_json
from di_effect_cli.report import render_section
from di_effect_core.typing.dynamic import as_dynamic

# ============================================================================
# Public API
# ============================================================================


def register_graph_command(doctor: App) -> None:
    """Register the graph command with the doctor CLI."""
    doctor.command(graph, name="graph")


def graph(
    *,
    factory: Annotated[
        str | None,
        Parameter(name="--factory", help="Injector factory in module:attribute format"),
    ] = None,
    json_output: Annotated[bool, Parameter(name="--json", help="Emit diagnostics as JSON")] = False,
    graph_json: Annotated[
        str | None,
        Parameter(
            name="--graph-json",
            allow_leading_hyphen=True,
            help='Write dependency graph JSON to a file (use "-" for stdout)',
        ),
    ] = None,
    graph_mermaid: Annotated[
        str | None,
        Parameter(
            name=["--graph-mermaid", "--mermaid"],
            allow_leading_hyphen=True,
            help='Write dependency graph Mermaid to a file (use "-" for stdout)',
        ),
    ] = None,
    include_lazy: Annotated[
        bool,
        Parameter(
            name="--include-lazy",
            negative="--strong-only",
            help="Include lazy edges in graph exports.",
        ),
    ] = True,
    edges_summary: Annotated[
        bool,
        Parameter(
            name="--edges-summary",
            help="Include strong/lazy edge counts in the text output.",
        ),
    ] = False,
) -> None:
    """Inspect dependency graph diagnostics."""
    injector = as_dynamic(injectors.load_injector(factory))
    diagnostics = injector.diagnostics()
    if json_output:
        emit_json(diagnostics)
    else:
        rich_print(formatters.format_diagnostics(diagnostics))
        if edges_summary:
            edge_stats = diagnostics.get("graph_edges", {}) or {}
            rich_print(
                render_section(
                    "Edge Summary",
                    rows=[
                        ("Strong", edge_stats.get("strong", 0)),
                        ("Lazy", edge_stats.get("lazy", 0)),
                        ("Total", edge_stats.get("total", 0)),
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
