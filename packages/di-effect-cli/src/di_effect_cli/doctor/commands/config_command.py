"""Doctor config command registration."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.doctor import config as config_ops
from di_effect_cli.doctor import io_utils
from di_effect_cli.doctor import scripts
from di_effect_cli.doctor.constants import TEMPLATE_FORMATS
from di_effect_cli.doctor.serializers import _safe_json

__all__ = [
    'register_config_command',
]


def register_config_command(doctor: Any, typer: Any) -> None:
    @doctor.command('config')
    def config_command(
        script: Optional[str] = typer.Option(
            None,
            '--script',
            help='Script path to derive env prefix.',
        ),
        env_prefix: Optional[str] = typer.Option(
            None,
            '--env-prefix',
            help='Override the env prefix (for example, DI_EFFECT_RUN_POLICY_).',
        ),
        config_path: Optional[str] = typer.Option(
            None,
            '--config',
            help='Config file path (.toml or .json).',
        ),
        config_section: Optional[str] = typer.Option(
            None,
            '--config-section',
            help='Config section or JSON key path.',
        ),
        keys: Optional[List[str]] = typer.Option(
            None,
            '--key',
            help='Keys to inspect (repeatable).',
        ),
        overrides: Optional[List[str]] = typer.Option(
            None,
            '--set',
            help='Override key=value to simulate CLI options.',
        ),
        template: bool = typer.Option(
            False,
            '--template',
            help='Emit a config template and exit.',
        ),
        template_format: str = typer.Option(
            'toml',
            '--template-format',
            help='Template format (toml or json).',
        ),
        template_output: Optional[str] = typer.Option(
            None,
            '--template-output',
            help='Write template to a file (use "-" for stdout).',
        ),
        command_name: Optional[str] = typer.Option(
            None,
            '--command',
            help='Command name when the script defines multiple commands.',
        ),
        export: bool = typer.Option(
            False,
            '--export',
            help='Emit resolved config values and exit.',
        ),
        export_format: str = typer.Option(
            'toml',
            '--export-format',
            help='Export format (toml or json).',
        ),
        export_output: Optional[str] = typer.Option(
            None,
            '--export-output',
            help='Write export to a file (use "-" for stdout).',
        ),
        json_output: bool = typer.Option(
            False,
            '--json',
            help='Emit config resolution as JSON.',
        ),
        strict: bool = typer.Option(
            False,
            '--strict',
            '--check',
            help='Exit non-zero when defaults are used.',
        ),
    ) -> None:
        if script and env_prefix:
            raise typer.BadParameter('--script and --env-prefix are mutually exclusive.')
        if template and export:
            raise typer.BadParameter('--template and --export are mutually exclusive.')
        if template and json_output:
            raise typer.BadParameter('--json cannot be used with --template.')
        if export and json_output:
            raise typer.BadParameter('--json cannot be used with --export.')
        prefix = env_prefix or (config_ops._env_prefix_from_script(script) if script else None)
        if prefix is None:
            prefix = 'DI_EFFECT_SCRIPT_'
        if export:
            fmt = export_format.strip().lower()
            if fmt not in TEMPLATE_FORMATS:
                raise typer.BadParameter('Invalid export format: {0}'.format(export_format))
        if template:
            if overrides:
                raise typer.BadParameter('--set is not supported with --template.')
            if strict:
                raise typer.BadParameter('--check is not supported with --template.')
            fmt = template_format.strip().lower()
            if fmt not in TEMPLATE_FORMATS:
                raise typer.BadParameter('Invalid template format: {0}'.format(template_format))
            template_values: Dict[str, Any] = {}
            script_path = None
            if script:
                script_path = Path(script).expanduser()
                try:
                    app_obj = scripts._load_script_app(script_path)
                    command = scripts._select_command(app_obj, command_name)
                    template_values = scripts._template_values_from_command(
                        command,
                        ignore_keys=('config_path', 'config_section', 'log_json'),
                    )
                except ValueError as exc:
                    raise typer.BadParameter(str(exc))
            if keys:
                if template_values:
                    template_values = {key: template_values.get(key, '') for key in keys}
                else:
                    template_values = {key: '' for key in keys}
            if not template_values:
                raise typer.BadParameter('Template requires --script or --key.')
            output_path = template_output or config_path or '-'
            payload = config_ops._render_config_template(
                template_values,
                prefix=prefix,
                config_section=config_section,
                template_format=fmt,
                script_path=script_path,
            )
            io_utils._write_plain_output(output_path, payload)
            return
        try:
            config_values = config_ops._load_config_file(config_path, section=config_section)
        except ValueError as exc:
            raise typer.BadParameter(str(exc))
        cli_overrides = config_ops._parse_overrides(overrides)
        requested_keys = list(keys or [])
        if export and not requested_keys and script:
            script_path = Path(script).expanduser()
            try:
                app_obj = scripts._load_script_app(script_path)
                command = scripts._select_command(app_obj, command_name)
                requested_keys = scripts._option_names_from_command(
                    command,
                    ignore_keys=('config_path', 'config_section', 'log_json'),
                )
            except ValueError as exc:
                raise typer.BadParameter(str(exc))
        env_keys = config_ops._collect_env_keys(prefix)
        all_keys = config_ops._merge_keys(requested_keys, env_keys, config_values, cli_overrides)
        env_values = config_ops._env_overrides(prefix, all_keys)
        resolved = config_ops._resolve_values(all_keys, cli_overrides, env_values, config_values)
        if export:
            export_values = {item.key: _safe_json(item.value) for item in resolved}
            output_path = export_output or '-'
            payload = config_ops._render_export_config(
                export_values,
                config_section=config_section,
                export_format=export_format.strip().lower(),
            )
            io_utils._write_plain_output(output_path, payload)
        else:
            config_ops._render_config(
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
                    message = 'Config check failed.'
                    if missing:
                        message = 'Config check failed (defaults used: {0}).'.format(
                            ', '.join(missing)
                        )
                    print(message, file=sys.stderr)
                raise typer.Exit(code=1)
