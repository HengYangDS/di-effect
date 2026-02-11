"""Diagnostics CLI commands."""

import importlib
import json
import sys
from pathlib import Path
from typing import Optional

from di_effect_cli.cli import require_typer
from di_effect_cli.cli import rich_print
from di_effect_core.exceptions import DependencyError
from di_effect_core.injector import Injector


def _load_injector(factory: Optional[str]) -> Injector:
    if not factory:
        return Injector()
    module_name, sep, attr = factory.partition(':')
    if not sep or not module_name or not attr:
        raise ValueError('factory must be in module:attribute format')
    module = importlib.import_module(module_name)
    target = getattr(module, attr, None)
    if not callable(target):
        raise TypeError('factory must be callable')
    injector = target()
    if not isinstance(injector, Injector):
        raise TypeError('factory must return Injector')
    return injector


def _format_diagnostics(payload: dict) -> str:
    plan = payload.get('plan_cache', {}) or {}
    graph = payload.get('graph', {}) or {}
    unresolved = payload.get('unresolved_edges', []) or []
    lines = [
        f"Registry version: {payload.get('registry_version')}",
        f"Graph version: {payload.get('graph_version')}",
        (
            'Plan cache: hits={hits} misses={misses} evictions={evictions} size={size}/{maxsize}'
        ).format(
            hits=plan.get('hits', 0),
            misses=plan.get('misses', 0),
            evictions=plan.get('evictions', 0),
            size=plan.get('size', 0),
            maxsize=plan.get('maxsize', 0),
        ),
        (
            'Graph: nodes={nodes} edges={edges} dag={dag}'
        ).format(
            nodes=graph.get('node_count', 0),
            edges=graph.get('edge_count', 0),
            dag=graph.get('is_dag'),
        ),
        f'Unresolved edges: {len(unresolved)}',
    ]
    for edge in unresolved:
        lines.append(
            '  - {dependent} -> {dependency} (lazy={lazy})'.format(
                dependent=edge.get('dependent'),
                dependency=edge.get('dependency'),
                lazy=edge.get('lazy'),
            )
        )
    return '\n'.join(lines)


def _write_output(path: str, payload: str) -> None:
    if path == '-':
        rich_print(payload)
        return
    output_path = Path(path)
    if output_path.parent and not output_path.parent.exists():
        output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(payload, encoding='utf-8')


def _build_app():
    typer = require_typer('doctor')
    app = typer.Typer(help='di-effect diagnostics')
    doctor = typer.Typer(help='Diagnostics commands')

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
    ) -> None:
        injector = _load_injector(factory)
        diagnostics = injector.diagnostics()
        if json_output:
            rich_print(json.dumps(diagnostics, indent=2, sort_keys=True))
        else:
            rich_print(_format_diagnostics(diagnostics))
        if graph_json:
            _write_output(graph_json, injector.dependency_graph.to_json())
        if graph_mermaid:
            _write_output(graph_mermaid, injector.dependency_graph.to_mermaid())

    app.add_typer(doctor, name='doctor')
    return app


def main() -> None:
    try:
        app = _build_app()
    except DependencyError as exc:
        print('di-effect doctor requires typer (pip install di-effect-cli[typer])', file=sys.stderr)
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)
    app()


__all__ = [
    'main',
]
