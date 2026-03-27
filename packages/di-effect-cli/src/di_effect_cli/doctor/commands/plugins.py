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
                rich_print('CLI plugins cache hit; skipping.')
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
        if not payload:
            rich_print('No plugins discovered.')
            return
        for item in payload:
            line = f'{item.get("name")}: {item.get("status")}'
            if item.get('message'):
                line = f'{line} ({item.get("message")})'
            rich_print(line)
            if item.get('manifest_errors'):
                for err in item['manifest_errors']:
                    rich_print(f'  manifest.{err.get("field")}: {err.get("message")}')
            if verbose:
                if item.get('entrypoint'):
                    rich_print(f'  entrypoint: {item["entrypoint"]}')
                if item.get('distribution') or item.get('version'):
                    dist = item.get('distribution') or 'unknown'
                    version = item.get('version') or 'unknown'
                    rich_print(f'  distribution: {dist} {version}')
        if cache_ctx and fingerprint:
            plugins.update_plugins_cache(cache_ctx, fingerprint, ok=not failures)
        if strict and failures:
            rich_print('Plugin check failed.')
            raise typer.Exit(code=1)
