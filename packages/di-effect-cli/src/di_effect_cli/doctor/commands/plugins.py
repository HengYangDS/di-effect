"""Doctor plugins command registration."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

from di_effect_cli.cli import rich_print
from di_effect_cli.doctor import plugins
from di_effect_cli.doctor.constants import RESERVED_COMMANDS
from di_effect_cli.doctor.serializers import _emit_json

__all__ = [
    'register_plugins_command',
]


def register_plugins_command(doctor: Any, typer: Any) -> None:
    @doctor.command('plugins')
    def plugins_command(
        json_output: bool = typer.Option(
            False,
            '--json',
            help='Emit plugin load status as JSON',
        ),
        verbose: bool = typer.Option(
            False,
            '--verbose',
            help='Include entry point and distribution details.',
        ),
        strict: bool = typer.Option(
            False,
            '--strict',
            '--check',
            help='Exit non-zero when any plugin fails to load or is invalid.',
        ),
    ) -> None:
        infos = plugins._inspect_plugins(typer, reserved=RESERVED_COMMANDS)
        include_details = verbose or strict
        payload = [info.to_dict(verbose=include_details) for info in infos]
        failures = [
            info
            for info in infos
            if info.status in ('error', 'invalid', 'reserved') or info.manifest_errors
        ]
        if strict:
            plugins._write_plugin_snapshot(payload)
        if json_output:
            _emit_json({'plugins': payload})
            if strict and failures:
                raise typer.Exit(code=1)
            return
        if not payload:
            rich_print('No plugins discovered.')
            if strict and failures:
                rich_print('Plugin check failed.')
                raise typer.Exit(code=1)
            return
        for item in payload:
            line = '{name}: {status}'.format(**item)
            if item.get('message'):
                line = line + ' ({message})'.format(**item)
            rich_print(line)
            if item.get('manifest_errors'):
                for err in item['manifest_errors']:
                    rich_print(
                        '  manifest.{field}: {message}'.format(
                            field=err.get('field'),
                            message=err.get('message'),
                        )
                    )
            if verbose:
                if item.get('entrypoint'):
                    rich_print('  entrypoint: {0}'.format(item['entrypoint']))
                if item.get('distribution') or item.get('version'):
                    dist = item.get('distribution') or 'unknown'
                    version = item.get('version') or 'unknown'
                    rich_print('  distribution: {0} {1}'.format(dist, version))
        if strict and failures:
            rich_print('Plugin check failed.')
            raise typer.Exit(code=1)
