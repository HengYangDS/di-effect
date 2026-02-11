"""Typer application wiring for doctor commands."""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.cli import require_typer
from di_effect_cli.cli import rich_print
from di_effect_cli.doctor import config as config_ops
from di_effect_cli.doctor import formatters
from di_effect_cli.doctor import io_utils
from di_effect_cli.doctor import plans
from di_effect_cli.doctor import plugins
from di_effect_cli.doctor import scaffold
from di_effect_cli.doctor import scripts
from di_effect_cli.doctor.constants import RESERVED_COMMANDS
from di_effect_cli.doctor.constants import TEMPLATE_FORMATS
from di_effect_cli.doctor.serializers import _emit_json
from di_effect_cli.doctor.serializers import _safe_json

__all__ = [
    '_build_app',
]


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
        include_lazy: bool = typer.Option(
            True,
            '--include-lazy/--strong-only',
            help='Include lazy edges in graph exports.',
        ),
        edges_summary: bool = typer.Option(
            False,
            '--edges-summary',
            help='Include strong/lazy edge counts in the text output.',
        ),
    ) -> None:
        injector = scripts._load_injector(factory)
        diagnostics = injector.diagnostics()
        if json_output:
            _emit_json(diagnostics)
        else:
            rich_print(formatters._format_diagnostics(diagnostics))
            if edges_summary:
                edge_stats = diagnostics.get('graph_edges', {}) or {}
                rich_print(
                    'Edge summary: strong={strong} lazy={lazy} total={total}'.format(
                        strong=edge_stats.get('strong', 0),
                        lazy=edge_stats.get('lazy', 0),
                        total=edge_stats.get('total', 0),
                    )
                )
        if graph_json:
            io_utils._write_output(
                graph_json,
                injector.dependency_graph.to_json(include_lazy=include_lazy),
            )
        if graph_mermaid:
            io_utils._write_output(
                graph_mermaid,
                injector.dependency_graph.to_mermaid(include_lazy=include_lazy),
            )

    @doctor.command('plan')
    def plan(
        factory: Optional[str] = typer.Option(
            None,
            '--factory',
            help='Injector factory in module:attribute format',
        ),
        import_path: Optional[str] = typer.Option(
            None,
            '--import',
            help='Read plan cache snapshot JSON from a file (use "-" for stdin).',
        ),
        json_output: bool = typer.Option(
            False,
            '--json',
            help='Emit plan cache snapshot as JSON',
        ),
        limit: Optional[int] = typer.Option(
            None,
            '--limit',
            help='Limit the number of plans displayed.',
        ),
        plan_filter: Optional[str] = typer.Option(
            None,
            '--filter',
            help='Filter plans by status (all, ok, valid, invalid, incompatible).',
        ),
        prune: bool = typer.Option(
            False,
            '--prune',
            help='Prune invalid plans before reporting.',
        ),
        prune_strict: bool = typer.Option(
            False,
            '--prune-strict',
            help='Prune incompatible plans (registry/graph mismatch).',
        ),
        export_path: Optional[str] = typer.Option(
            None,
            '--export',
            help='Write plan cache snapshot JSON to a file (use "-" for stdout).',
        ),
        strict: bool = typer.Option(
            False,
            '--strict',
            '--check',
            help='Exit non-zero when any plan is incompatible.',
        ),
    ) -> None:
        if import_path:
            if factory or prune or prune_strict:
                raise typer.BadParameter('--import cannot be combined with --factory or --prune.')
            try:
                snapshot = plans._load_plan_snapshot(import_path)
            except ValueError as exc:
                raise typer.BadParameter(str(exc))
        else:
            injector = scripts._load_injector(factory)
            if prune_strict:
                prune = True
            pruned = None
            if prune:
                pruned = injector.plan_cache_prune(strict=prune_strict)
            snapshot = injector.plan_cache_snapshot()
            if pruned is not None:
                snapshot['pruned'] = pruned
        all_plans = list(snapshot.get('plans', []))
        try:
            plans_list = plans._filter_plans(all_plans, plan_filter)
        except ValueError as exc:
            raise typer.BadParameter(str(exc))
        if limit is not None:
            if limit < 0:
                raise typer.BadParameter('--limit must be non-negative')
            plans_list = plans_list[:limit]
        snapshot['plans'] = plans_list
        skip_output = False
        if export_path:
            payload = json.dumps(snapshot, indent=2, sort_keys=True) + '\n'
            io_utils._write_plain_output(export_path, payload)
            if export_path == '-':
                skip_output = True
        if json_output:
            if not skip_output:
                _emit_json(snapshot)
            if strict and plans._has_incompatible_plans(all_plans):
                raise typer.Exit(code=1)
            return
        if not skip_output:
            rich_print(formatters._format_plan_snapshot(snapshot))
        if strict and plans._has_incompatible_plans(all_plans):
            rich_print('Plan cache check failed.')
            raise typer.Exit(code=1)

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
                        message = 'Config check failed (defaults used: {0}).'.format(', '.join(missing))
                    print(message, file=sys.stderr)
                raise typer.Exit(code=1)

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
                    raise typer.BadParameter('Config output already exists: {0}'.format(output_path))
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
            plugin_path = Path(plugin_dir).expanduser() if plugin_dir else Path('var') / 'plugins' / plugin_name
            try:
                if plugin_path.exists() and not force and dry_run:
                    messages.append(
                        'Would overwrite existing plugin directory: {0} (use --force)'.format(plugin_path)
                    )
                    plugin_files = scaffold._scaffold_plugin(plugin_path, plugin_name, force=True, dry_run=True)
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
                messages.append('Would run: {0}'.format(' '.join(command)))
            else:
                result = subprocess.run(command, cwd=str(root), check=False)
                if result.returncode != 0:
                    raise typer.Exit(code=result.returncode)

        if not did_any:
            raise typer.BadParameter('Select at least one init action (config, plugin, completions).')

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

    app.add_typer(doctor, name='doctor')
    plugins._register_plugins(app, typer)
    return app
