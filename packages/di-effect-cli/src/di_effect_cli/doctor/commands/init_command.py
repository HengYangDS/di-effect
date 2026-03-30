"""Doctor init command registration.

Responsibility: Register the init command with the doctor CLI.
Usage: Imported by the doctor app builder.
Boundary: Does not implement scaffold generation logic.
"""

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

import di_effect_cli.doctor.config as config_ops
import di_effect_cli.doctor.output_writers as output_writers
import di_effect_cli.doctor.scaffold as scaffold
import di_effect_cli.doctor.scripts as scripts
from di_effect_cli.console import rich_print
from di_effect_cli.doctor.constants import TEMPLATE_FORMATS
from di_effect_tooling.cli.presentation import render_report_payload
from di_effect_tooling.cli.presentation import section_payload
from di_effect_tooling.config.env import default_env_prefix
from di_effect_tooling.config.env import env_prefix_from_path
from di_effect_tooling.repo.completions_artifact_defaults import COMPLETIONS_ARTIFACTS_ROOT
from di_effect_tooling.repo.paths.artifacts import resolve_artifacts_subdir
from di_effect_tooling.repo.paths.directories import resolve_config_dir
from di_effect_tooling.repo.paths.directories import resolve_plugins_dir

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'register_init_command',
]

# ============================================================================
# Public API
# ============================================================================


def register_init_command(app: Any, typer: Any) -> None:  # noqa: C901, PLR0915
    """Register the init command with the doctor CLI.

    Args:
        app (Any): Typer app for doctor commands.
        typer (Any): Typer module for CLI options.
    """
    script_option = typer.Option(
        None,
        '--script',
        help='Script path for config template generation.',
    )
    config_output_option = typer.Option(
        None,
        '--config',
        help='Write config template to this path.',
    )
    config_section_option = typer.Option(
        None,
        '--config-section',
        help='Config section for the template.',
    )
    keys_option = typer.Option(
        None,
        '--key',
        help='Config keys to include (repeatable).',
    )
    template_format_option = typer.Option(
        'toml',
        '--template-format',
        help='Template format (toml or json).',
    )
    command_name_option = typer.Option(
        None,
        '--command',
        help='Command name when the script defines multiple commands.',
    )
    env_prefix_option = typer.Option(
        None,
        '--env-prefix',
        help='Override env prefix for the template.',
    )
    plugin_name_option = typer.Option(
        None,
        '--plugin-name',
        help='Create a CLI plugin scaffold with this command name.',
    )
    plugin_dir_option = typer.Option(
        None,
        '--plugin-dir',
        help='Output directory for the plugin scaffold.',
    )
    completions_option = typer.Option(
        False,
        '--completions',
        help='Generate shell completions.',
    )
    completions_output_option = typer.Option(
        None,
        '--completions-output',
        help='Completions output directory (defaults to {0}).'.format(COMPLETIONS_ARTIFACTS_ROOT),
    )
    shells_option = typer.Option(
        None,
        '--shell',
        help='Shells to generate (repeatable).',
    )
    dry_run_option = typer.Option(
        False,
        '--dry-run',
        help='Preview actions without writing files.',
    )
    force_option = typer.Option(
        False,
        '--force',
        help='Overwrite existing files or directories.',
    )

    @app.command('init')
    def init(  # noqa: C901, PLR0912, PLR0913, PLR0915
        script: Optional[str] = script_option,
        config_output: Optional[str] = config_output_option,
        config_section: Optional[str] = config_section_option,
        keys: Optional[List[str]] = keys_option,
        template_format: str = template_format_option,
        command_name: Optional[str] = command_name_option,
        env_prefix: Optional[str] = env_prefix_option,
        plugin_name: Optional[str] = plugin_name_option,
        plugin_dir: Optional[str] = plugin_dir_option,
        completions: bool = completions_option,
        completions_output: Optional[str] = completions_output_option,
        shells: Optional[List[str]] = shells_option,
        dry_run: bool = dry_run_option,
        force: bool = force_option,
    ) -> None:
        fmt = template_format.strip().lower()
        if fmt not in TEMPLATE_FORMATS:
            raise typer.BadParameter(f'Invalid template format: {template_format}')
        did_any = False
        created: List[Path] = []
        planned: List[Path] = []
        messages: List[str] = []

        if script or keys or config_output:
            did_any = True
            root = scaffold.find_repo_root() or Path.cwd()
            prefix = env_prefix
            if prefix is None and script:
                prefix = env_prefix_from_path(Path(script).expanduser())
            if prefix is None:
                prefix = default_env_prefix()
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
            output_path = config_output
            if output_path is None:
                if script_path is None:
                    raise typer.BadParameter('--config is required when --script is not provided.')
                suffix = '.json' if fmt == 'json' else '.toml'
                output_path = str(resolve_config_dir(root) / (script_path.stem + suffix))
            if output_path != '-':
                output_target = Path(output_path)
                if output_target.exists() and not force and not dry_run:
                    raise typer.BadParameter(f'Config output already exists: {output_path}')
                if output_target.exists() and not force and dry_run:
                    messages.append(f'Would overwrite existing config: {output_path} (use --force)')
            payload = config_ops.render_config_template(
                template_values,
                prefix=prefix,
                config_section=config_section,
                template_format=fmt,
                script_path=script_path,
            )
            if dry_run:
                if output_path == '-':
                    output_writers.write_plain_output(output_path, payload)
                else:
                    planned.append(Path(output_path))
            else:
                output_writers.write_plain_output(output_path, payload)
                if output_path != '-':
                    created.append(Path(output_path))

        if plugin_name:
            did_any = True
            root = scaffold.find_repo_root() or Path.cwd()
            plugin_path = (
                Path(plugin_dir).expanduser()
                if plugin_dir
                else resolve_plugins_dir(root) / plugin_name
            )
            try:
                if plugin_path.exists() and not force and dry_run:
                    messages.append(
                        f'Would overwrite existing plugin directory: {plugin_path} (use --force)'
                    )
                    plugin_files = scaffold.scaffold_plugin(
                        plugin_path,
                        plugin_name,
                        force=True,
                        dry_run=True,
                    )
                else:
                    plugin_files = scaffold.scaffold_plugin(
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
                raise typer.BadParameter(str(exc)) from exc

        if completions:
            did_any = True
            completions_root = scaffold.find_repo_root()
            if completions_root is None:
                raise typer.BadParameter('Repo root not found for completions generation.')
            if completions_output is None:
                completions_output = str(resolve_artifacts_subdir(completions_root, 'completions'))
            command = [
                sys.executable,
                str(completions_root / 'scripts' / 'generate' / 'generate_completions.py'),
                '--output-dir',
                completions_output,
            ]
            if shells:
                for shell in shells:
                    command.extend(['--shell', shell])
            if dry_run:
                messages.append(f'Would run: {" ".join(command)}')
            else:
                # Command built from repo paths and CLI options.
                result = subprocess.run(command, cwd=completions_root, check=False)  # nosec
                if result.returncode != 0:
                    raise typer.Exit(code=result.returncode)

        if not did_any:
            raise typer.BadParameter(
                'Select at least one init action (config, plugin, completions).'
            )

        if dry_run:
            report = _render_init_report(dry_run=True, paths=planned, messages=messages)
            if report:
                rich_print(report)
        else:
            if completions:
                messages.append(f'Completions written to {completions_output}')
            report = _render_init_report(dry_run=False, paths=created, messages=messages)
            if report:
                rich_print(report)


# ============================================================================
# Private Helpers
# ============================================================================


def _render_init_report(*, dry_run: bool, paths: List[Path], messages: List[str]) -> str:
    title = 'Init Preview' if dry_run else 'Init Results'
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Mode', 'preview' if dry_run else 'apply'),
                ('Files', len(paths)),
                ('Messages', len(messages)),
            ],
        )
    ]
    if paths:
        sections.append(
            section_payload(
                'Planned' if dry_run else 'Created', bullets=[str(path) for path in paths]
            )
        )
    if messages:
        sections.append(section_payload('Messages', bullets=messages))
    if len(sections) == 1 and not paths and not messages:
        return ''
    return render_report_payload(title, sections)
