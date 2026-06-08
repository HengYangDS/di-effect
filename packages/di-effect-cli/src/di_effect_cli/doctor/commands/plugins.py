"""Doctor plugins command registration.

Responsibility: Register the plugins command with the doctor CLI.
Usage: Imported by the doctor app builder.
Boundary: Does not implement plugin inspection logic.
"""

# ============================================================================
# Imports
# ============================================================================

import di_effect_cli.doctor.extensions.inspection as plugins
from di_effect_cli.console import rich_print
from di_effect_cli.doctor.output.serializers import emit_json
from di_effect_cli.doctor.runtime.constants import RESERVED_COMMANDS
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.cli.runtime.contracts.options import false_option
from di_effect_tooling.cli.runtime.contracts.surface import json_option
from di_effect_tooling.cli.runtime.contracts.surface import strict_option
from di_effect_tooling.cli.runtime.typing.typer import TyperApp
from di_effect_tooling.cli.runtime.typing.typer import TyperModule

# ============================================================================
# Public API
# ============================================================================


def register_plugins_command(doctor: TyperApp, typer: TyperModule) -> None:  # noqa: C901
    """Register the plugins command with the doctor CLI."""
    json_output_option = json_option(
        typer_module=typer, help_text='Emit plugin load status as JSON'
    )
    verbose_option = false_option(
        '--verbose',
        help='Include entry point and distribution details.',
    )
    strict_option_value = strict_option(
        typer_module=typer,
        flags=('--strict', '--check'),
        help_text='Exit non-zero when any plugin fails to load or is invalid.',
    )

    @doctor.command('plugins')
    def plugins_command(  # noqa: C901
        *,
        json_output: bool = json_output_option,
        verbose: bool = verbose_option,
        strict: bool = strict_option_value,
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
                    ', '.join([f'{name}={status_counts[name]}' for name in sorted(status_counts)])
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
            bullets=[_format_plugin_summary(item) for item in payload],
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
            dist = item.get('distribution')
            version = item.get('version')
            distribution = (
                '{} {}'.format(dist or 'unknown', version or 'unknown').strip()
                if dist or version
                else '-'
            )
            if distribution != '-':
                rows.append(('Distribution', distribution))
            bullets = [
                'manifest.{}: {}'.format(err.get('field'), err.get('message'))
                for err in item.get('manifest_errors') or []
            ]
            sections.append(
                section_payload('Plugin {}'.format(item.get('name')), rows=rows, bullets=bullets)
            )
    return render_report_payload('Plugin Inspection', sections)


def _format_plugin_summary(item: dict) -> str:
    message = item.get('message')
    suffix = f' ({message})' if message else ''
    return f'{item.get("name")}: {item.get("status")}{suffix}'
