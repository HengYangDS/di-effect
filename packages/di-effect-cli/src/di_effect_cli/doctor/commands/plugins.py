"""Doctor plugins command registration.

Responsibility: Register the plugins command with the doctor CLI.
Usage: Imported by the doctor app builder.
Boundary: Does not implement plugin inspection logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

import di_effect_cli.doctor.plugins as plugins
from di_effect_cli.console import rich_print
from di_effect_cli.doctor.constants import RESERVED_COMMANDS
from di_effect_cli.doctor.serializers import emit_json
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'register_plugins_command',
]

# ============================================================================
# Public API
# ============================================================================


def register_plugins_command(doctor: Any, typer: Any) -> None:  # noqa: C901
    """Register the plugins command with the doctor CLI.

    Args:
        doctor (Any): Typer app for doctor commands.
        typer (Any): Typer module for CLI options.
    """
    json_option = typer.Option(
        False,
        '--json',
        help='Emit plugin load status as JSON',
    )
    verbose_option = typer.Option(
        False,
        '--verbose',
        help='Include entry point and distribution details.',
    )
    strict_option = typer.Option(
        False,
        '--strict',
        '--check',
        help='Exit non-zero when any plugin fails to load or is invalid.',
    )

    @doctor.command('plugins')
    def plugins_command(  # noqa: C901
        json_output: bool = json_option,
        verbose: bool = verbose_option,
        strict: bool = strict_option,
    ) -> None:
        cache_ctx = plugins.resolve_plugins_cache_context()
        fingerprint = plugins.compute_plugins_fingerprint() if cache_ctx else None
        if strict and cache_ctx and fingerprint:
            cached = plugins.plugins_cache_hit(cache_ctx, fingerprint)
            if cached:
                rich_print(
                    render_report_payload(
                        'Plugin Inspection',
                        [section_payload('Result', body=['CLI plugins cache hit; skipping.'])],
                    )
                )
                return
        infos = plugins.inspect_plugins(typer, reserved=RESERVED_COMMANDS)
        include_details = verbose or strict
        payload = [info.to_dict(verbose=include_details) for info in infos]
        failures = [
            info
            for info in infos
            if info.status in ('error', 'invalid', 'reserved') or info.manifest_errors
        ]
        if strict:
            plugins.write_plugin_snapshot(payload)
        if json_output:
            emit_json({'plugins': payload})
            if strict and failures:
                raise typer.Exit(code=1)
            return
        rich_print(_render_plugins_report(payload, verbose=verbose, failures=failures))
        if cache_ctx and fingerprint:
            plugins.update_plugins_cache(cache_ctx, fingerprint, ok=not failures)
        if strict and failures:
            rich_print(
                render_report_payload(
                    'Plugin check failed.',
                    [section_payload('Summary', rows=[('Failures', len(failures))])],
                )
            )
            raise typer.Exit(code=1)


# ============================================================================
# Private Helpers
# ============================================================================


def _render_plugins_report(payload: list, *, verbose: bool, failures: list) -> str:
    status_counts = {}
    for item in payload:
        status = str(item.get('status') or 'unknown')
        status_counts[status] = status_counts.get(status, 0) + 1
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Plugins', len(payload)),
                ('Failures', len(failures)),
                (
                    'Statuses',
                    ', '.join(
                        [
                            '{0}={1}'.format(name, status_counts[name])
                            for name in sorted(status_counts)
                        ]
                    )
                    if status_counts
                    else '-',
                ),
            ],
        )
    ]
    if not payload:
        sections.append(section_payload('Plugins', body=['No plugins discovered.']))
        return render_report_payload('Plugin Inspection', sections)
    sections.append(
        section_payload(
            'Plugins',
            bullets=[_plugin_summary_line(item) for item in payload],
        )
    )
    if verbose:
        for item in payload:
            rows = [
                ('Status', item.get('status') or '-'),
                ('Message', item.get('message') or '-'),
            ]
            if item.get('entrypoint'):
                rows.append(('Entrypoint', item.get('entrypoint')))
            distribution = _distribution_label(item)
            if distribution != '-':
                rows.append(('Distribution', distribution))
            bullets = [
                'manifest.{0}: {1}'.format(err.get('field'), err.get('message'))
                for err in item.get('manifest_errors') or []
            ]
            sections.append(
                section_payload('Plugin {0}'.format(item.get('name')), rows=rows, bullets=bullets)
            )
    return render_report_payload('Plugin Inspection', sections)


def _plugin_summary_line(item: dict) -> str:
    line = '{0}: {1}'.format(item.get('name'), item.get('status'))
    if item.get('message'):
        line = '{0} ({1})'.format(line, item.get('message'))
    return line


def _distribution_label(item: dict) -> str:
    dist = item.get('distribution')
    version = item.get('version')
    if dist or version:
        return '{0} {1}'.format(dist or 'unknown', version or 'unknown').strip()
    return '-'
