"""Doctor init command registration."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
import sys
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.cli import rich_print
from di_effect_cli.doctor import config as config_ops
from di_effect_cli.doctor import io_utils
from di_effect_cli.doctor import scaffold
from di_effect_cli.doctor import scripts
from di_effect_cli.doctor.constants import TEMPLATE_FORMATS

__all__ = [
    'register_init_command',
]


def register_init_command(app: Any, typer: Any) -> None:
    @app.command('init')
    def init(
        script: Optional[str] = typer.Option(
            None,
            '--script',
            help='Script path for config template generation.',
        ),
        config_output: Optional[str] = typer.Option(
            None,
            '--config',
            help='Write config template to this path.',
        ),
        config_section: Optional[str] = typer.Option(
            None,
            '--config-section',
            help='Config section for the template.',
        ),
        keys: Optional[List[str]] = typer.Option(
            None,
            '--key',
            help='Config keys to include (repeatable).',
        ),
        template_format: str = typer.Option(
            'toml',
            '--template-format',
            help='Template format (toml or json).',
        ),
        command_name: Optional[str] = typer.Option(
            None,
            '--command',
            help='Command name when the script defines multiple commands.',
        ),
        env_prefix: Optional[str] = typer.Option(
            None,
            '--env-prefix',
            help='Override env prefix for the template.',
        ),
        plugin_name: Optional[str] = typer.Option(
            None,
            '--plugin-name',
            help='Create a CLI plugin scaffold with this command name.',
        ),
        plugin_dir: Optional[str] = typer.Option(
            None,
            '--plugin-dir',
            help='Output directory for the plugin scaffold.',
        ),
        completions: bool = typer.Option(
            False,
            '--completions',
            help='Generate shell completions.',
        ),
        completions_output: str = typer.Option(
            'var/artifacts/completions',
            '--completions-output',
            help='Completions output directory.',
        ),
        shells: Optional[List[str]] = typer.Option(
            None,
            '--shell',
            help='Shells to generate (repeatable).',
        ),
        dry_run: bool = typer.Option(
            False,
            '--dry-run',
            help='Preview actions without writing files.',
        ),
        force: bool = typer.Option(
            False,
            '--force',
            help='Overwrite existing files or directories.',
        ),
    ) -> None:
        fmt = template_format.strip().lower()
        if fmt not in TEMPLATE_FORMATS:
            raise typer.BadParameter('Invalid template format: {0}'.format(template_format))
        did_any = False
        created: List[Path] = []
        planned: List[Path] = []
        messages: List[str] = []

        if script or keys or config_output:
            did_any = True
            prefix = env_prefix or (config_ops._env_prefix_from_script(script) if script else None)
            if prefix is None:
                prefix = 'DI_EFFECT_SCRIPT_'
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
            output_path = config_output
            if output_path is None:
                if script_path is None:
                    raise typer.BadParameter('--config is required when --script is not provided.')
                suffix = '.json' if fmt == 'json' else '.toml'
                output_path = str(Path('var') / 'config' / (script_path.stem + suffix))
            if output_path != '-':
                output_target = Path(output_path)
                if output_target.exists() and not force and not dry_run:
                    raise typer.BadParameter(
                        'Config output already exists: {0}'.format(output_path)
                    )
                if output_target.exists() and not force and dry_run:
                    messages.append(
                        'Would overwrite existing config: {0} (use --force)'.format(output_path)
                    )
            payload = config_ops._render_config_template(
                template_values,
                prefix=prefix,
                config_section=config_section,
                template_format=fmt,
                script_path=script_path,
            )
            if dry_run:
                if output_path == '-':
                    io_utils._write_plain_output(output_path, payload)
                else:
                    planned.append(Path(output_path))
            else:
                io_utils._write_plain_output(output_path, payload)
                if output_path != '-':
                    created.append(Path(output_path))

        if plugin_name:
            did_any = True
            plugin_path = (
                Path(plugin_dir).expanduser()
                if plugin_dir
                else Path('var') / 'plugins' / plugin_name
            )
            try:
                if plugin_path.exists() and not force and dry_run:
                    messages.append(
                        'Would overwrite existing plugin directory: {0} (use --force)'.format(
                            plugin_path
                        )
                    )
                    plugin_files = scaffold._scaffold_plugin(
                        plugin_path,
                        plugin_name,
                        force=True,
                        dry_run=True,
                    )
                else:
                    plugin_files = scaffold._scaffold_plugin(
                        plugin_path,
                        plugin_name,
                        force=force,
                        dry_run=dry_run,
                    )
                if dry_run:
                    planned.extend(plugin_files)
                else:
                    created.extend(plugin_files)
            except ValueError as exc:
                raise typer.BadParameter(str(exc))

        if completions:
            did_any = True
            root = scaffold._find_repo_root()
            if root is None:
                raise typer.BadParameter('Repo root not found for completions generation.')
            command = [
                sys.executable,
                str(root / 'scripts' / 'generate' / 'generate_completions.py'),
                '--output-dir',
                completions_output,
            ]
            if shells:
                for shell in shells:
                    command.extend(['--shell', shell])
            if dry_run:
                messages.append(
                    'Would run: {0}'.format(' '.join(command))
                )
            else:
                result = subprocess.run(command, cwd=str(root), check=False)
                if result.returncode != 0:
                    raise typer.Exit(code=result.returncode)

        if not did_any:
            raise typer.BadParameter(
                'Select at least one init action (config, plugin, completions).'
            )

        if dry_run:
            if planned:
                rich_print('Planned:')
                for path in planned:
                    rich_print('  - {0}'.format(path))
            for message in messages:
                rich_print(message)
        else:
            if created:
                rich_print('Created:')
                for path in created:
                    rich_print('  - {0}'.format(path))
            if completions:
                rich_print('Completions written to {0}'.format(completions_output))
