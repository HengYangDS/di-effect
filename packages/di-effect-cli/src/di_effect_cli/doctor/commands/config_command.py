"""Doctor config command registration.

Responsibility: Register the config command with the doctor CLI.
Usage: Imported by the doctor app builder.
Boundary: Does not implement config resolution logic.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

import di_effect_cli.doctor.config as config_ops
import di_effect_cli.doctor.output_writers as output_writers
import di_effect_cli.doctor.scripts as scripts
from di_effect_cli.console import rich_print
from di_effect_cli.doctor.constants import TEMPLATE_FORMATS
from di_effect_cli.doctor.serializers import safe_json
from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload
from di_effect_tooling.config.env import collect_env_keys
from di_effect_tooling.config.env import default_env_prefix
from di_effect_tooling.config.env import env_overrides
from di_effect_tooling.config.env import env_prefix_from_path
from di_effect_tooling.config.files import load_config_mapping

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'register_config_command',
]

# ============================================================================
# Public API
# ============================================================================


def register_config_command(doctor: Any, typer: Any) -> None:  # noqa: C901, PLR0915
    """Register the config command with the doctor CLI.

    Args:
        doctor (Any): Typer app for doctor commands.
        typer (Any): Typer module for CLI options.
    """
    script_option = typer.Option(
        None,
        '--script',
        help='Script path to derive env prefix.',
    )
    env_prefix_option = typer.Option(
        None,
        '--env-prefix',
        help='Override the env prefix (for example, DI_EFFECT_RUN_POLICY_).',
    )
    config_path_option = typer.Option(
        None,
        '--config',
        help='Config file path (.toml or .json).',
    )
    config_section_option = typer.Option(
        None,
        '--config-section',
        help='Config section or JSON key path.',
    )
    keys_option = typer.Option(
        None,
        '--key',
        help='Keys to inspect (repeatable).',
    )
    overrides_option = typer.Option(
        None,
        '--set',
        help='Override key=value to simulate CLI options.',
    )
    template_option = typer.Option(
        False,
        '--template',
        help='Emit a config template and exit.',
    )
    template_format_option = typer.Option(
        'toml',
        '--template-format',
        help='Template format (toml or json).',
    )
    template_output_option = typer.Option(
        None,
        '--template-output',
        help='Write template to a file (use "-" for stdout).',
    )
    command_name_option = typer.Option(
        None,
        '--command',
        help='Command name when the script defines multiple commands.',
    )
    export_option = typer.Option(
        False,
        '--export',
        help='Emit resolved config values and exit.',
    )
    export_format_option = typer.Option(
        'toml',
        '--export-format',
        help='Export format (toml or json).',
    )
    export_output_option = typer.Option(
        None,
        '--export-output',
        help='Write export to a file (use "-" for stdout).',
    )
    json_output_option = typer.Option(
        False,
        '--json',
        help='Emit config resolution as JSON.',
    )
    strict_option = typer.Option(
        False,
        '--strict',
        '--check',
        help='Exit non-zero when defaults are used.',
    )

    @doctor.command('config')
    def config_command(  # noqa: C901, PLR0912, PLR0913, PLR0915
        script: Optional[str] = script_option,
        env_prefix: Optional[str] = env_prefix_option,
        config_path: Optional[str] = config_path_option,
        config_section: Optional[str] = config_section_option,
        keys: Optional[List[str]] = keys_option,
        overrides: Optional[List[str]] = overrides_option,
        template: bool = template_option,
        template_format: str = template_format_option,
        template_output: Optional[str] = template_output_option,
        command_name: Optional[str] = command_name_option,
        export: bool = export_option,
        export_format: str = export_format_option,
        export_output: Optional[str] = export_output_option,
        json_output: bool = json_output_option,
        strict: bool = strict_option,
    ) -> None:
        if script and env_prefix:
            raise typer.BadParameter('--script and --env-prefix are mutually exclusive.')
        if template and export:
            raise typer.BadParameter('--template and --export are mutually exclusive.')
        if template and json_output:
            raise typer.BadParameter('--json cannot be used with --template.')
        if export and json_output:
            raise typer.BadParameter('--json cannot be used with --export.')
        prefix = env_prefix
        if prefix is None and script:
            prefix = env_prefix_from_path(Path(script).expanduser())
        if prefix is None:
            prefix = default_env_prefix()
        if export:
            fmt = export_format.strip().lower()
            if fmt not in TEMPLATE_FORMATS:
                raise typer.BadParameter(f'Invalid export format: {export_format}')
        if template:
            if overrides:
                raise typer.BadParameter('--set is not supported with --template.')
            if strict:
                raise typer.BadParameter('--check is not supported with --template.')
            fmt = template_format.strip().lower()
            if fmt not in TEMPLATE_FORMATS:
                raise typer.BadParameter(f'Invalid template format: {template_format}')
            template_values: Dict[str, Any] = {}
            script_path = None
            if script:
                script_path = Path(script).expanduser()
                try:
                    app_obj = scripts.load_script_app(script_path)
                    command = scripts.select_command(app_obj, command_name)
                    template_values = scripts.template_values_from_command(
                        command,
                        ignore_keys=('config_path', 'config_section', 'log_json'),
                    )
                except ValueError as exc:
                    raise typer.BadParameter(str(exc)) from exc
            if keys:
                if template_values:
                    template_values = {key: template_values.get(key, '') for key in keys}
                else:
                    template_values = dict.fromkeys(keys, '')
            if not template_values:
                raise typer.BadParameter('Template requires --script or --key.')
            output_path = template_output or config_path or '-'
            payload = config_ops.render_config_template(
                template_values,
                prefix=prefix,
                config_section=config_section,
                template_format=fmt,
                script_path=script_path,
            )
            output_writers.write_plain_output(output_path, payload)
            return
        try:
            config_values = load_config_mapping(config_path, section=config_section)
        except ConfigError as exc:
            raise typer.BadParameter(exc.message) from exc
        cli_overrides = config_ops.parse_overrides(overrides)
        requested_keys = list(keys or [])
        if export and not requested_keys and script:
            script_path = Path(script).expanduser()
            try:
                app_obj = scripts.load_script_app(script_path)
                command = scripts.select_command(app_obj, command_name)
                requested_keys = scripts.option_names_from_command(
                    command,
                    ignore_keys=('config_path', 'config_section', 'log_json'),
                )
            except ValueError as exc:
                raise typer.BadParameter(str(exc)) from exc
        env_keys = collect_env_keys(prefix)
        all_keys = config_ops.merge_keys(requested_keys, env_keys, config_values, cli_overrides)
        env_values = env_overrides(prefix, all_keys)
        resolved = config_ops.resolve_values(all_keys, cli_overrides, env_values, config_values)
        if export:
            export_values = {item.key: safe_json(item.value) for item in resolved}
            output_path = export_output or '-'
            payload = config_ops.render_export_config(
                export_values,
                config_section=config_section,
                export_format=export_format.strip().lower(),
            )
            output_writers.write_plain_output(output_path, payload)
        else:
            config_ops.render_config(
                resolved,
                prefix=prefix,
                config_path=config_path,
                config_section=config_section,
                json_output=json_output,
            )
        if strict:
            missing = [item.key for item in resolved if item.source == 'default']
            if not resolved or missing:
                if not json_output:
                    sections = [
                        section_payload(
                            'Summary',
                            rows=[
                                ('Status', 'failed'),
                                ('Defaults used', ', '.join(missing) if missing else 'none'),
                                ('Discovered keys', len(resolved)),
                            ],
                        )
                    ]
                    if not resolved:
                        sections.append(section_payload('Details', body=['No keys discovered.']))
                    rich_print(
                        render_report_payload('Config check failed.', sections),
                        file=sys.stderr,
                    )
                raise typer.Exit(code=1)
