"""Doctor init command registration.

Responsibility: Register the init command with the doctor CLI.
Usage: Imported by the doctor app builder.
Boundary: Does not implement scaffold generation logic.
"""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path

import di_effect_cli.doctor.extensions.scaffold as scaffold
import di_effect_cli.doctor.output.writers as output_writers
import di_effect_cli.doctor.runtime.config as config_ops
import di_effect_cli.doctor.runtime.surfaces as surfaces
from di_effect_cli.console import rich_print
from di_effect_cli.doctor.runtime.constants import TEMPLATE_FORMATS
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.cli.runtime.contracts.options import false_option
from di_effect_tooling.cli.runtime.contracts.surface import dry_run_option
from di_effect_tooling.cli.runtime.typing.typer import TyperApp
from di_effect_tooling.cli.runtime.typing.typer import TyperModule
from di_effect_tooling.config.env import default_env_prefix
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.repo.artifact_defaults import COMPLETIONS_ARTIFACTS_ROOT
from di_effect_tooling.repo.paths.state.artifacts import resolve_artifacts_subdir
from di_effect_tooling.repo.paths.state.directories import resolve_config_dir
from di_effect_tooling.repo.paths.state.directories import resolve_plugins_dir
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath

# ============================================================================
# Public API
# ============================================================================


def register_init_command(app: TyperApp, typer: TyperModule) -> None:  # noqa: C901, PLR0915
    """Register the init command with the doctor CLI."""
    surface_option = typer.Option(
        None,
        '--surface',
        help='Canonical command surface id for config template generation.',
    )
    config_output_option = typer.Option(
        None,
        '--config',
        help='Write config template to this path.',
    )
    config_section_option = typer.Option(
        None,
        '--config-section',
        help='TOML table path for config defaults.',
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
        help='Subcommand name when the surface exposes nested commands.',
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
    completions_option = false_option(
        '--completions',
        help='Generate shell completions.',
    )
    completions_output_option = typer.Option(
        None,
        '--completions-output',
        help=f'Completions output directory (defaults to {COMPLETIONS_ARTIFACTS_ROOT}).',
    )
    shells_option = typer.Option(
        None,
        '--shell',
        help='Shells to generate (repeatable).',
    )
    dry_run_option_value = dry_run_option(
        typer_module=typer, help_text='Preview actions without writing files.'
    )
    force_option = false_option(
        '--force',
        help='Overwrite existing files or directories.',
    )

    @app.command('init')
    def init(  # noqa: C901, PLR0912, PLR0913, PLR0915
        surface: str | None = surface_option,
        config_output: str | None = config_output_option,
        config_section: str | None = config_section_option,
        keys: list[str] | None = keys_option,
        template_format: str = template_format_option,
        command_name: str | None = command_name_option,
        env_prefix: str | None = env_prefix_option,
        plugin_name: str | None = plugin_name_option,
        plugin_dir: str | None = plugin_dir_option,
        *,
        completions: bool = completions_option,
        completions_output: str | None = completions_output_option,
        shells: list[str] | None = shells_option,
        dry_run: bool = dry_run_option_value,
        force: bool = force_option,
    ) -> None:
        fmt = template_format.strip().lower()
        if fmt not in TEMPLATE_FORMATS:
            raise typer.BadParameter(f'Invalid template format: {template_format}')
        did_any = False
        created: list[Path] = []
        planned: list[Path] = []
        messages: list[str] = []

        if surface or keys or config_output:
            did_any = True
            root = scaffold.find_repo_root() or Path.cwd()
            prefix = env_prefix
            if prefix is None and surface:
                try:
                    prefix = surfaces.resolve_surface_env_prefix(surface)
                except ValueError as exc:
                    raise typer.BadParameter(str(exc)) from exc
            if prefix is None:
                prefix = default_env_prefix()
            template_values: dict[str, object] = {}
            if surface:
                try:
                    template_values = surfaces.template_values_from_surface(
                        surface,
                        command_name=command_name,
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
                raise typer.BadParameter('Template requires --surface or --key.')
            output_path = config_output
            if output_path is None:
                if surface is None:
                    raise typer.BadParameter('--config is required when --surface is not provided.')
                suffix = '.json' if fmt == 'json' else '.toml'
                output_path = str(
                    resolve_config_dir(root)
                    / f'{surfaces.resolve_surface_config_stem(surface)}{suffix}'
                )
            if output_path != '-':
                output_target = Path(output_path)
                if output_target.exists() and not force and not dry_run:
                    raise typer.BadParameter(f'Config output already exists: {output_path}')
                if output_target.exists() and not force and dry_run:
                    messages.append(f'Would overwrite existing config: {output_path} (use --force)')
            try:
                payload = config_ops.render_config_template(
                    template_values,
                    prefix=prefix,
                    config_section=config_section,
                    template_format=fmt,
                    surface=surface,
                )
            except ValueError as exc:
                raise typer.BadParameter(str(exc)) from exc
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
                str(completions_root / 'di-effect'),
                'repo',
                'workspace',
                'completions',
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
                result = subprocess.run(  # nosec
                    command,
                    cwd=completions_root,
                    check=False,
                    env=apply_pythonpath(root=completions_root),
                )
                if not command_ok(result):
                    raise typer.Exit(code=command_exit_code(result))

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


def _render_init_report(*, dry_run: bool, paths: list[Path], messages: list[str]) -> str:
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
