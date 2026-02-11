"""Diagnostics CLI commands."""

import importlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.cli import require_typer
from di_effect_cli.cli import rich_print
from di_effect_core.events import EVENT_SCHEMA_VERSION
from di_effect_core.exceptions import DependencyError
from di_effect_compat.metadata import entry_points
from di_effect_core.injector import Injector

PLUGIN_GROUP = 'di_effect_cli.plugins'
EVIDENCE_DIR_ENV = 'DI_EFFECT_EVIDENCE_DIR'
PLUGIN_SNAPSHOT_NAME = 'cli_plugins.json'
RESERVED_COMMANDS = frozenset(['doctor', 'init'])
TEMPLATE_FORMATS = frozenset(['toml', 'json'])
PLUGIN_NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_-]*$')

try:
    import tomllib
except ImportError:  # pragma: no cover - py<3.11 fallback
    try:
        import tomli as tomllib  # type: ignore
    except ImportError:
        tomllib = None  # type: ignore


class PluginInfo(object):
    __slots__ = (
        'name',
        'status',
        'message',
        'app',
        'entrypoint',
        'distribution',
        'version',
        'manifest',
        'manifest_errors',
    )

    def __init__(
        self,
        name: str,
        status: str,
        *,
        message: Optional[str] = None,
        app: Optional[object] = None,
        entrypoint: Optional[str] = None,
        distribution: Optional[str] = None,
        version: Optional[str] = None,
        manifest: Optional[dict] = None,
        manifest_errors: Optional[List[dict]] = None,
    ) -> None:
        self.name = name
        self.status = status
        self.message = message
        self.app = app
        self.entrypoint = entrypoint
        self.distribution = distribution
        self.version = version
        self.manifest = manifest
        self.manifest_errors = manifest_errors

    def to_dict(self, *, verbose: bool = False) -> dict:
        payload = {
            'name': self.name,
            'status': self.status,
            'message': self.message,
        }
        if verbose:
            payload['entrypoint'] = self.entrypoint
            payload['distribution'] = self.distribution
            payload['version'] = self.version
            if self.manifest is not None:
                payload['manifest'] = _safe_json(self.manifest)
            if self.manifest_errors:
                payload['manifest_errors'] = _safe_json(self.manifest_errors)
        return payload


class ConfigValue(object):
    __slots__ = ('key', 'value', 'source')

    def __init__(self, key: str, value: object, source: str) -> None:
        self.key = key
        self.value = value
        self.source = source

    def to_dict(self) -> dict:
        return {
            'value': _safe_json(self.value),
            'source': self.source,
        }


def _load_injector(factory: Optional[str]) -> Injector:
    if not factory:
        return Injector()
    module_name, sep, attr = factory.partition(':')
    if not sep or not module_name or not attr:
        raise ValueError('factory must be in module:attribute format')
    module = importlib.import_module(module_name)
    target = getattr(module, attr, None)
    if not callable(target):
        raise TypeError('factory must be callable')
    injector = target()
    if not isinstance(injector, Injector):
        raise TypeError('factory must return Injector')
    return injector


def _format_diagnostics(payload: dict) -> str:
    plan = payload.get('plan_cache', {}) or {}
    graph = payload.get('graph', {}) or {}
    unresolved = payload.get('unresolved_edges', []) or []
    config = payload.get('config', {}) or {}
    lines = [
        f"Registry version: {payload.get('registry_version')}",
        f"Graph version: {payload.get('graph_version')}",
        (
            'Plan cache: hits={hits} misses={misses} evictions={evictions} size={size}/{maxsize}'
        ).format(
            hits=plan.get('hits', 0),
            misses=plan.get('misses', 0),
            evictions=plan.get('evictions', 0),
            size=plan.get('size', 0),
            maxsize=plan.get('maxsize', 0),
        ),
        (
            'Graph: nodes={nodes} edges={edges} dag={dag}'
        ).format(
            nodes=graph.get('node_count', 0),
            edges=graph.get('edge_count', 0),
            dag=graph.get('is_dag'),
        ),
        f'Unresolved edges: {len(unresolved)}',
    ]
    if config:
        lines.append(
            (
                'Config: auto_compile={auto_compile} compile_threshold={compile_threshold} '
                'compile_cache_size={compile_cache_size}'
            ).format(**config)
        )
        lines.append(
            (
                'Config: share_plan_cache={share_plan_cache} use_global_cache={use_global_cache} '
                'cache_maxsize={cache_maxsize} cache_ttl={cache_ttl}'
            ).format(**config)
        )
        lines.append(
            'Config: strict_markers={strict_markers} diagnostics_level={diagnostics_level}'.format(
                **config
            )
        )
    for edge in unresolved:
        lines.append(
            '  - {dependent} -> {dependency} (lazy={lazy})'.format(
                dependent=edge.get('dependent'),
                dependency=edge.get('dependency'),
                lazy=edge.get('lazy'),
            )
        )
    return '\n'.join(lines)


def _format_timestamp(value: Optional[float]) -> str:
    if value is None:
        return '-'
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(value))


def _format_plan_snapshot(snapshot: dict) -> str:
    plan_cache = snapshot.get('plan_cache', {}) or {}
    plans = snapshot.get('plans', []) or []
    lines = [
        (
            'Plan cache: hits={hits} misses={misses} evictions={evictions} size={size}/{maxsize}'
        ).format(
            hits=plan_cache.get('hits', 0),
            misses=plan_cache.get('misses', 0),
            evictions=plan_cache.get('evictions', 0),
            size=plan_cache.get('size', 0),
            maxsize=plan_cache.get('maxsize', 0),
        ),
    ]
    pruned = snapshot.get('pruned')
    if pruned:
        lines.append(
            'Pruned: removed={removed} remaining={remaining} mode={mode}'.format(
                removed=pruned.get('removed', 0),
                remaining=pruned.get('remaining', 0),
                mode=pruned.get('mode', 'valid'),
            )
        )
    if not plans:
        lines.append('No cached plans.')
        return '\n'.join(lines)
    for plan in plans:
        plan_id = plan.get('plan_id') or '<unknown>'
        computation = plan.get('computation') or '<unknown>'
        compatible = plan.get('compatible', True)
        valid = plan.get('valid', True)
        status = 'ok'
        if not compatible:
            status = 'invalid' if not valid else 'incompatible'
        lines.append('Plan {0}: {1} [{2}]'.format(plan_id, computation, status))
        lines.append(
            '  deps={deps} precompiled={precompiled} lazy={lazy} dynamic={dynamic}'.format(
                deps=plan.get('dependency_count', 0),
                precompiled=plan.get('precompiled_count', 0),
                lazy=plan.get('lazy_count', 0),
                dynamic=plan.get('dynamic_count', 0),
            )
        )
        lines.append(
            '  compiled_at={compiled_at} compile_ms={compile_ms:.2f} uses={uses} last_used_at={last_used_at}'.format(
                compiled_at=_format_timestamp(plan.get('compiled_at')),
                compile_ms=float(plan.get('compile_ms', 0.0)),
                uses=plan.get('uses', 0),
                last_used_at=_format_timestamp(plan.get('last_used_at')),
            )
        )
        if not compatible:
            report = plan.get('compatibility_report', {}) or {}
            lines.append(
                '  incompatible: registry={plan_registry}->{current_registry} graph={plan_graph}->{current_graph}'.format(
                    plan_registry=report.get('plan_registry_version'),
                    current_registry=report.get('current_registry_version'),
                    plan_graph=report.get('plan_graph_version'),
                    current_graph=report.get('current_graph_version'),
                )
            )
            alias_count = report.get('alias_mismatch_count', 0)
            reg_count = report.get('registration_mismatch_count', 0)
            if alias_count or reg_count:
                lines.append(
                    '  invalid: alias_mismatch_count={alias_count} registration_mismatch_count={reg_count}'.format(
                        alias_count=alias_count,
                        reg_count=reg_count,
                    )
                )
                samples = report.get('mismatch_samples', {}) or {}
                alias_samples = samples.get('alias') or []
                reg_samples = samples.get('registration') or []
                for sample in alias_samples:
                    lines.append(
                        '  alias mismatch: {requested} -> {plan_resolved} (current={current_resolved})'.format(
                            requested=sample.get('requested'),
                            plan_resolved=sample.get('plan_resolved'),
                            current_resolved=sample.get('current_resolved'),
                        )
                    )
                for sample in reg_samples:
                    lines.append(
                        '  registration mismatch: {key} plan={plan_version} current={current_version}'.format(
                            key=sample.get('key'),
                            plan_version=sample.get('plan_version'),
                            current_version=sample.get('current_version'),
                        )
                    )
    return '\n'.join(lines)


def _has_incompatible_plans(plans: Iterable[dict]) -> bool:
    return any(not plan.get('compatible', True) for plan in plans)


def _write_output(path: str, payload: str) -> None:
    if path == '-':
        rich_print(payload)
        return
    output_path = Path(path)
    if output_path.parent and not output_path.parent.exists():
        output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(payload, encoding='utf-8')


def _write_plain_output(path: Optional[str], payload: str) -> None:
    if path is None or path == '-':
        sys.stdout.write(payload)
        sys.stdout.flush()
        return
    output_path = Path(path)
    if output_path.parent and not output_path.parent.exists():
        output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(payload, encoding='utf-8')


def _module_name_from_path(path: Path) -> str:
    slug = re.sub(r'[^A-Za-z0-9]+', '_', str(path)).strip('_').lower()
    return 'cli_' + (slug or 'script')


def _load_script_app(path: Path) -> object:
    if not path.exists():
        raise ValueError('Script not found: {0}'.format(path))
    if path.name == 'doctor.py' and 'di_effect_cli' in path.parts:
        return _build_app()
    module_name = _module_name_from_path(path)
    spec = importlib.util.spec_from_file_location(module_name, str(path))
    if spec is None or spec.loader is None:
        raise ValueError('Unable to load script: {0}'.format(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    app = getattr(module, 'app', None)
    if app is None:
        raise ValueError('Script does not define a Typer app: {0}'.format(path))
    return app


def _select_command(app: object, command_name: Optional[str]) -> object:
    from typer.main import get_command
    import click

    command = get_command(app)
    if isinstance(command, click.core.Group):
        if command_name:
            selected = command.commands.get(command_name)
            if selected is None:
                available = ', '.join(sorted(command.commands))
                raise ValueError('Unknown command: {0} (available: {1})'.format(command_name, available))
            return selected
        if len(command.commands) == 1:
            return next(iter(command.commands.values()))
        available = ', '.join(sorted(command.commands))
        raise ValueError('Multiple commands available: {0}. Use --command.'.format(available))
    return command


def _template_value_for_param(param: object) -> object:
    import click

    default = getattr(param, 'default', None)
    multiple = bool(getattr(param, 'multiple', False))
    if isinstance(default, tuple) and multiple:
        return list(default) if default else []
    if default is not None:
        return default
    if multiple:
        return []
    param_type = getattr(param, 'type', None)
    if param_type is click.BOOL:
        return False
    if param_type is click.INT:
        return 0
    if param_type is click.FLOAT:
        return 0.0
    return ''


def _template_values_from_command(command: object, *, ignore_keys: Iterable[str]) -> Dict[str, Any]:
    import click

    ignored = set(ignore_keys)
    values: Dict[str, Any] = {}
    for param in getattr(command, 'params', []):
        if not isinstance(param, click.Option):
            continue
        name = getattr(param, 'name', None)
        if not name or name in ignored:
            continue
        values[name] = _safe_json(_template_value_for_param(param))
    return values


def _option_names_from_command(command: object, *, ignore_keys: Iterable[str]) -> List[str]:
    import click

    ignored = set(ignore_keys)
    names: List[str] = []
    for param in getattr(command, 'params', []):
        if not isinstance(param, click.Option):
            continue
        name = getattr(param, 'name', None)
        if not name or name in ignored:
            continue
        names.append(name)
    return sorted(set(names))


def _set_nested_section(payload: Dict[str, Any], section: str, values: Dict[str, Any]) -> None:
    current: Dict[str, Any] = payload
    parts = [part for part in section.split('.') if part]
    if not parts:
        current.update(values)
        return
    for part in parts[:-1]:
        existing = current.get(part)
        if not isinstance(existing, dict):
            current[part] = {}
        current = current[part]
    current[parts[-1]] = values


def _format_toml_value(value: object) -> str:
    if value is None:
        return '""'
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, (list, tuple)):
        return json.dumps([_safe_json(item) for item in value], ensure_ascii=True)
    return json.dumps(str(value), ensure_ascii=True)


def _render_config_template(
    values: Dict[str, Any],
    *,
    prefix: str,
    config_section: Optional[str],
    template_format: str,
    script_path: Optional[Path] = None,
) -> str:
    keys = sorted(values.keys())
    env_map = {key: prefix + key.upper() for key in keys}
    if template_format == 'json':
        payload: Dict[str, Any] = {'_meta': {'env_prefix': prefix, 'env_map': env_map}}
        section_values = {key: _safe_json(values[key]) for key in keys}
        if config_section:
            _set_nested_section(payload, config_section, section_values)
        else:
            payload.update(section_values)
        return json.dumps(payload, indent=2, sort_keys=True) + '\n'
    lines = [
        '# Config template generated by di-effect doctor config --template',
    ]
    if script_path is not None:
        lines.append('# Script: {0}'.format(script_path))
    lines.append('# Env prefix: {0}'.format(prefix))
    if keys:
        lines.append('# Env mapping:')
        for key in keys:
            lines.append('#   {0} -> {1}'.format(key, env_map[key]))
    if config_section:
        lines.append('[{0}]'.format(config_section))
    for key in keys:
        lines.append('{0} = {1}'.format(key, _format_toml_value(values[key])))
    return '\n'.join(lines) + '\n'


def _render_export_config(
    values: Dict[str, Any],
    *,
    config_section: Optional[str],
    export_format: str,
) -> str:
    if export_format == 'json':
        payload: Dict[str, Any] = {}
        if config_section:
            _set_nested_section(payload, config_section, values)
        else:
            payload.update(values)
        return json.dumps(payload, indent=2, sort_keys=True) + '\n'
    lines: List[str] = []
    if config_section:
        lines.append('[{0}]'.format(config_section))
    for key in sorted(values.keys()):
        lines.append('{0} = {1}'.format(key, _format_toml_value(values[key])))
    return '\n'.join(lines) + '\n'


def _dist_slug(value: str) -> str:
    slug = re.sub(r'[^a-z0-9]+', '-', value.strip().lower()).strip('-')
    if not slug:
        raise ValueError('Invalid plugin name: {0}'.format(value))
    return slug


def _package_slug(value: str) -> str:
    slug = re.sub(r'[^A-Za-z0-9]+', '_', value.strip().lower()).strip('_')
    if not slug:
        raise ValueError('Invalid plugin name: {0}'.format(value))
    if slug[0].isdigit():
        slug = 'plugin_' + slug
    return slug


def _scaffold_plugin(
    plugin_dir: Path,
    plugin_name: str,
    *,
    force: bool = False,
    dry_run: bool = False,
) -> List[Path]:
    if not PLUGIN_NAME_RE.match(plugin_name):
        raise ValueError('Plugin name must be alphanumeric with optional "_" or "-".')
    if plugin_name in RESERVED_COMMANDS:
        raise ValueError('Plugin name is reserved: {0}'.format(plugin_name))
    if plugin_dir.exists():
        if plugin_dir.is_file():
            raise ValueError('Plugin path is a file: {0}'.format(plugin_dir))
        if not force:
            raise ValueError('Plugin directory already exists: {0}'.format(plugin_dir))
    dist_slug = _dist_slug(plugin_name)
    package_slug = _package_slug(plugin_name)
    src_dir = plugin_dir / 'src' / package_slug
    if not dry_run:
        plugin_dir.mkdir(parents=True, exist_ok=force)
        src_dir.mkdir(parents=True, exist_ok=True)
    created: List[Path] = []

    pyproject = plugin_dir / 'pyproject.toml'
    if not dry_run:
        pyproject.write_text(
            '\n'.join(
                [
                    '[build-system]',
                    'requires = ["hatchling"]',
                    'build-backend = "hatchling.build"',
                    '',
                    '[project]',
                    'name = "di-effect-cli-plugin-{0}"'.format(dist_slug),
                    'version = "0.1.0"',
                    'description = "di-effect CLI plugin scaffold"',
                    'readme = { file = "README.md", content-type = "text/markdown" }',
                    'requires-python = ">=3.6,<3.14"',
                    'dependencies = [',
                    '  "typer>=0.9.0,<0.11.0; python_version < \'3.7\'",',
                    '  "typer>=0.9.0; python_version >= \'3.7\'",',
                    ']',
                    '',
                    '[project.entry-points."di_effect_cli.plugins"]',
                    '{0} = "{1}.cli:app"'.format(plugin_name, package_slug),
                    '',
                    '[tool.hatch.build.targets.wheel]',
                    'include = ["/src/{0}"]'.format(package_slug),
                    'sources = ["src"]',
                    '',
                ]
            ),
            encoding='utf-8',
        )
    created.append(pyproject)

    readme = plugin_dir / 'README.md'
    if not dry_run:
        readme.write_text(
            '\n'.join(
                [
                    '# di-effect CLI Plugin Scaffold',
                    '',
                    'This scaffold registers a Typer CLI app via entry points.',
                    '',
                    'Quick start:',
                    '1. Install in editable mode:',
                    '   - python -m pip install -e {0}'.format(plugin_dir),
                    '2. Verify discovery:',
                    '   - di-effect doctor plugins --check',
                    '3. Run the plugin:',
                    '   - di-effect {0} hello --name codex'.format(plugin_name),
                    '',
                ]
            ),
            encoding='utf-8',
        )
    created.append(readme)

    init_file = src_dir / '__init__.py'
    if not dry_run:
        init_file.write_text('', encoding='utf-8')
    created.append(init_file)

    cli_file = src_dir / 'cli.py'
    if not dry_run:
        cli_file.write_text(
            '\n'.join(
                [
                    '"""Typer app scaffold for di-effect plugin discovery."""',
                    '',
                    'import typer',
                    '',
                    'app = typer.Typer(help="di-effect plugin: {0}.")'.format(plugin_name),
                    '',
                    '',
                    '@app.command()',
                    'def hello(name: str = "world") -> None:',
                    '    """Emit a greeting."""',
                    '    typer.echo("hello {0}".format(name))',
                    '',
                ]
            ),
            encoding='utf-8',
        )
    created.append(cli_file)

    return created


def _find_repo_root(start: Optional[Path] = None) -> Optional[Path]:
    current = (start or Path.cwd()).resolve()
    for candidate in [current] + list(current.parents):
        if (candidate / 'scripts' / 'generate' / 'generate_completions.py').exists():
            return candidate
    return None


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
        injector = _load_injector(factory)
        diagnostics = injector.diagnostics()
        if json_output:
            _emit_json(diagnostics)
        else:
            rich_print(_format_diagnostics(diagnostics))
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
            _write_output(graph_json, injector.dependency_graph.to_json(include_lazy=include_lazy))
        if graph_mermaid:
            _write_output(graph_mermaid, injector.dependency_graph.to_mermaid(include_lazy=include_lazy))

    @doctor.command('plan')
    def plan(
        factory: Optional[str] = typer.Option(
            None,
            '--factory',
            help='Injector factory in module:attribute format',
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
        strict: bool = typer.Option(
            False,
            '--strict',
            '--check',
            help='Exit non-zero when any plan is incompatible.',
        ),
    ) -> None:
        injector = _load_injector(factory)
        if prune_strict:
            prune = True
        pruned = None
        if prune:
            pruned = injector.plan_cache_prune(strict=prune_strict)
        snapshot = injector.plan_cache_snapshot()
        plans = list(snapshot.get('plans', []))
        if pruned is not None:
            snapshot['pruned'] = pruned
        if limit is not None:
            if limit < 0:
                raise typer.BadParameter('--limit must be non-negative')
            snapshot['plans'] = plans[:limit]
        if json_output:
            _emit_json(snapshot)
            if strict and _has_incompatible_plans(plans):
                raise typer.Exit(code=1)
            return
        else:
            rich_print(_format_plan_snapshot(snapshot))
        if strict and _has_incompatible_plans(plans):
            rich_print('Plan cache check failed.')
            raise typer.Exit(code=1)

    @doctor.command('plugins')
    def plugins(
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
        infos = _inspect_plugins(typer, reserved=RESERVED_COMMANDS)
        include_details = verbose or strict
        payload = [info.to_dict(verbose=include_details) for info in infos]
        failures = [
            info
            for info in infos
            if info.status in ('error', 'invalid', 'reserved') or info.manifest_errors
        ]
        if strict:
            _write_plugin_snapshot(payload)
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
    def config(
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
        prefix = env_prefix or (_env_prefix_from_script(script) if script else None)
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
                    app = _load_script_app(script_path)
                    command = _select_command(app, command_name)
                    template_values = _template_values_from_command(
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
            payload = _render_config_template(
                template_values,
                prefix=prefix,
                config_section=config_section,
                template_format=fmt,
                script_path=script_path,
            )
            _write_plain_output(output_path, payload)
            return
        try:
            config_values = _load_config_file(config_path, section=config_section)
        except ValueError as exc:
            raise typer.BadParameter(str(exc))
        cli_overrides = _parse_overrides(overrides)
        requested_keys = list(keys or [])
        if export and not requested_keys and script:
            script_path = Path(script).expanduser()
            try:
                app = _load_script_app(script_path)
                command = _select_command(app, command_name)
                requested_keys = _option_names_from_command(
                    command,
                    ignore_keys=('config_path', 'config_section', 'log_json'),
                )
            except ValueError as exc:
                raise typer.BadParameter(str(exc))
        env_keys = _collect_env_keys(prefix)
        all_keys = _merge_keys(requested_keys, env_keys, config_values, cli_overrides)
        env_values = _env_overrides(prefix, all_keys)
        resolved = _resolve_values(all_keys, cli_overrides, env_values, config_values)
        if export:
            export_values = {item.key: _safe_json(item.value) for item in resolved}
            output_path = export_output or '-'
            payload = _render_export_config(
                export_values,
                config_section=config_section,
                export_format=export_format.strip().lower(),
            )
            _write_plain_output(output_path, payload)
        else:
            _render_config(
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
            prefix = env_prefix or (_env_prefix_from_script(script) if script else None)
            if prefix is None:
                prefix = 'DI_EFFECT_SCRIPT_'
            template_values: Dict[str, Any] = {}
            script_path = None
            if script:
                script_path = Path(script).expanduser()
                try:
                    app = _load_script_app(script_path)
                    command = _select_command(app, command_name)
                    template_values = _template_values_from_command(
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
            payload = _render_config_template(
                template_values,
                prefix=prefix,
                config_section=config_section,
                template_format=fmt,
                script_path=script_path,
            )
            if dry_run:
                if output_path == '-':
                    _write_plain_output(output_path, payload)
                else:
                    planned.append(Path(output_path))
            else:
                _write_plain_output(output_path, payload)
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
                    plugin_files = _scaffold_plugin(plugin_path, plugin_name, force=True, dry_run=True)
                else:
                    plugin_files = _scaffold_plugin(plugin_path, plugin_name, force=force, dry_run=dry_run)
                if dry_run:
                    planned.extend(plugin_files)
                else:
                    created.extend(plugin_files)
            except ValueError as exc:
                raise typer.BadParameter(str(exc))

        if completions:
            did_any = True
            root = _find_repo_root()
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
    _register_plugins(app, typer)
    return app


def _iter_entry_points(group: str) -> Iterable[object]:
    try:
        eps = entry_points()
    except Exception:
        return []
    select = getattr(eps, 'select', None)
    if callable(select):
        return select(group=group)
    if isinstance(eps, dict):
        return eps.get(group, [])
    try:
        return [ep for ep in eps if getattr(ep, 'group', None) == group]
    except TypeError:
        return []


def _entrypoint_details(ep: object) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    value = getattr(ep, 'value', None)
    if value is None:
        module = getattr(ep, 'module', None)
        attr = getattr(ep, 'attr', None)
        if module and attr:
            value = '{0}:{1}'.format(module, attr)
        elif module:
            value = module
    dist_name = None
    dist_version = None
    dist = getattr(ep, 'dist', None)
    if dist is not None:
        dist_name = getattr(dist, 'name', None)
        if not dist_name:
            try:
                metadata = dist.metadata
            except Exception:
                metadata = None
            if metadata:
                dist_name = metadata.get('Name')
        dist_version = getattr(dist, 'version', None)
    return value, dist_name, dist_version


def _manifest_payload(manifest: object) -> Optional[dict]:
    if manifest is None:
        return None
    payload = None
    to_dict = getattr(manifest, 'to_dict', None)
    if callable(to_dict):
        try:
            payload = to_dict()
        except Exception:
            payload = None
    if payload is None and isinstance(manifest, dict):
        payload = dict(manifest)
    if payload is None:
        details: Dict[str, Any] = {}
        for key in ('name', 'plugin_type', 'capabilities', 'events', 'schema_version', 'version'):
            if hasattr(manifest, key):
                details[key] = getattr(manifest, key)
        if details:
            payload = details
    if payload is None:
        payload = {'value': str(manifest)}
    return _safe_json(payload)


def _resolve_manifest(plugin: Optional[object]) -> Optional[dict]:
    if plugin is None:
        return None
    manifest_attr = getattr(plugin, 'manifest', None)
    if manifest_attr is None:
        return None
    if callable(manifest_attr):
        try:
            manifest = manifest_attr()
        except Exception:
            return None
    else:
        manifest = manifest_attr
    return _manifest_payload(manifest)


def _manifest_error(field: str, message: str, value: Optional[object] = None) -> dict:
    payload = {
        'field': field,
        'message': message,
    }
    if value is not None:
        payload['value'] = _safe_json(value)
    return payload


def _is_non_empty_str(value: Optional[object]) -> bool:
    return isinstance(value, str) and value.strip() != ''


def _validate_manifest_payload(manifest: Optional[dict]) -> List[dict]:
    if manifest is None:
        return []
    if not isinstance(manifest, dict):
        return [_manifest_error('manifest', 'manifest must be a mapping', manifest)]
    errors: List[dict] = []
    if not _is_non_empty_str(manifest.get('name')):
        errors.append(_manifest_error('name', 'name must be a non-empty string', manifest.get('name')))
    plugin_type = manifest.get('plugin_type')
    adapter_type = manifest.get('adapter_type')
    if not _is_non_empty_str(plugin_type) and not _is_non_empty_str(adapter_type):
        errors.append(
            _manifest_error(
                'plugin_type',
                'manifest must define plugin_type or adapter_type',
                plugin_type or adapter_type,
            )
        )
    if 'schema_version' in manifest:
        schema_version = manifest.get('schema_version')
        if not isinstance(schema_version, int) or schema_version < 1:
            errors.append(
                _manifest_error('schema_version', 'schema_version must be a positive integer', schema_version)
            )
        elif schema_version != EVENT_SCHEMA_VERSION:
            errors.append(
                _manifest_error(
                    'schema_version',
                    'schema_version mismatch (expected {0})'.format(EVENT_SCHEMA_VERSION),
                    schema_version,
                )
            )
    if 'version' in manifest and not _is_non_empty_str(manifest.get('version')):
        errors.append(_manifest_error('version', 'version must be a non-empty string', manifest.get('version')))
    for field in ('capabilities', 'events'):
        if field not in manifest:
            continue
        value = manifest.get(field)
        if value is None:
            continue
        try:
            items = tuple(value)
        except TypeError:
            errors.append(_manifest_error(field, '{0} must be a sequence'.format(field), value))
            continue
        for item in items:
            if not _is_non_empty_str(item):
                errors.append(
                    _manifest_error(field, '{0} entries must be non-empty strings'.format(field), item)
                )
    return errors


def _coerce_plugin(plugin: object, typer) -> Optional[object]:
    if isinstance(plugin, typer.Typer):
        return plugin
    if callable(plugin):
        try:
            candidate = plugin()
        except Exception:
            return None
        if isinstance(candidate, typer.Typer):
            return candidate
    return None


def _safe_json(value: object) -> object:
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(key): _safe_json(val) for key, val in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_safe_json(item) for item in value]
    return str(value)


def _format_value(value: object) -> str:
    if value is None:
        return 'null'
    try:
        return json.dumps(value, ensure_ascii=True)
    except TypeError:
        return repr(value)


def _emit_json(payload: object) -> None:
    sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + '\n')
    sys.stdout.flush()


def _resolve_evidence_dir() -> Optional[Path]:
    env_dir = os.getenv(EVIDENCE_DIR_ENV)
    if env_dir:
        return Path(env_dir).expanduser()
    cwd = Path.cwd()
    var_dir = cwd / 'var'
    if var_dir.exists():
        return var_dir / 'evidence'
    return None


def _write_plugin_snapshot(payload: List[dict]) -> None:
    evidence_dir = _resolve_evidence_dir()
    if evidence_dir is None:
        return
    try:
        evidence_dir.mkdir(parents=True, exist_ok=True)
        snapshot_path = evidence_dir / PLUGIN_SNAPSHOT_NAME
        snapshot_path.write_text(
            json.dumps({'plugins': payload}, indent=2, sort_keys=True) + '\n',
            encoding='utf-8',
        )
    except OSError:
        return


def _truthy(value: str) -> bool:
    return value.strip().lower() in ('1', 'true', 'yes', 'on')


def _parse_env_value(raw: str) -> Any:
    if raw is None:
        return None
    stripped = raw.strip()
    if not stripped:
        return ''
    if _truthy(stripped):
        return True
    if stripped.lower() in ('0', 'false', 'no', 'off'):
        return False
    try:
        return json.loads(stripped)
    except Exception:
        return stripped


def _env_prefix_from_script(script: Optional[str]) -> Optional[str]:
    if not script:
        return None
    stem = Path(script).stem
    slug = re.sub(r'[^A-Za-z0-9]+', '_', stem).strip('_').upper()
    return 'DI_EFFECT_' + (slug or 'SCRIPT') + '_'


def _collect_env_keys(prefix: str) -> List[str]:
    keys: List[str] = []
    for env_key in os.environ:
        if env_key.startswith(prefix):
            suffix = env_key[len(prefix):]
            if suffix:
                keys.append(suffix.lower())
    return keys


def _merge_keys(
    requested: List[str],
    env_keys: List[str],
    config_values: Dict[str, Any],
    cli_overrides: Dict[str, Any],
) -> List[str]:
    if requested:
        return requested
    merged = set(env_keys)
    merged.update(config_values.keys())
    merged.update(cli_overrides.keys())
    return sorted(merged)


def _parse_overrides(values: Optional[List[str]]) -> Dict[str, Any]:
    overrides: Dict[str, Any] = {}
    if not values:
        return overrides
    for raw in values:
        if '=' not in raw:
            raise typer.BadParameter('Invalid --set value: {0}'.format(raw))
        key, value = raw.split('=', 1)
        key = key.strip()
        if not key:
            raise typer.BadParameter('Invalid --set value: {0}'.format(raw))
        overrides[key] = _parse_env_value(value)
    return overrides


def _env_overrides(prefix: str, keys: List[str]) -> Dict[str, Any]:
    values: Dict[str, Any] = {}
    for key in keys:
        env_key = prefix + key.upper()
        if env_key in os.environ:
            values[key] = _parse_env_value(os.environ.get(env_key, ''))
    return values


def _resolve_config_section(data: Any, section: Optional[str]) -> Dict[str, Any]:
    if not section:
        if isinstance(data, dict):
            return data
        raise ValueError('Config file must contain a mapping at the top level.')
    current: Any = data
    for part in section.split('.'):
        if not isinstance(current, dict) or part not in current:
            raise ValueError('Config section not found: {0}'.format(section))
        current = current[part]
    if not isinstance(current, dict):
        raise ValueError('Config section {0!r} must be a mapping.'.format(section))
    return current


def _load_config_file(path: Optional[str], *, section: Optional[str]) -> Dict[str, Any]:
    if not path:
        return {}
    config_path = Path(path).expanduser()
    try:
        content = config_path.read_text(encoding='utf-8-sig')
    except OSError as exc:
        raise ValueError('Failed to read config file: {0}'.format(config_path)) from exc
    suffix = config_path.suffix.lower()
    if suffix in ('.toml', '.tml'):
        if tomllib is None:
            raise ValueError('tomllib or tomli is required to parse TOML configs')
        data = tomllib.loads(content)
    elif suffix in ('.json',):
        try:
            data = json.loads(content)
        except json.JSONDecodeError as exc:
            raise ValueError('Invalid JSON in config file: {0}'.format(config_path)) from exc
    else:
        raise ValueError('Config file must be .toml or .json')
    return _resolve_config_section(data, section)


def _resolve_values(
    keys: List[str],
    overrides: Dict[str, Any],
    env_values: Dict[str, Any],
    config_values: Dict[str, Any],
) -> List[ConfigValue]:
    resolved: List[ConfigValue] = []
    for key in keys:
        if key in overrides:
            resolved.append(ConfigValue(key, overrides[key], 'cli'))
            continue
        if key in env_values:
            resolved.append(ConfigValue(key, env_values[key], 'env'))
            continue
        if key in config_values:
            resolved.append(ConfigValue(key, config_values[key], 'file'))
            continue
        resolved.append(ConfigValue(key, None, 'default'))
    return resolved


def _render_config(
    resolved: List[ConfigValue],
    *,
    prefix: str,
    config_path: Optional[str],
    config_section: Optional[str],
    json_output: bool,
) -> None:
    if json_output:
        payload = {
            'precedence': ['cli', 'env', 'file', 'default'],
            'env_prefix': prefix,
            'config_path': config_path,
            'config_section': config_section,
            'values': {item.key: item.to_dict() for item in resolved},
        }
        _emit_json(payload)
        return
    rich_print('Config precedence: CLI > env > file > default')
    rich_print('Env prefix: {0}'.format(prefix))
    if config_path:
        rich_print('Config file: {0}'.format(config_path))
    if config_section:
        rich_print('Config section: {0}'.format(config_section))
    if not resolved:
        rich_print('No keys discovered.')
        return
    for item in resolved:
        value = _format_value(item.value)
        rich_print('{0}={1} ({2})'.format(item.key, value, item.source))


def _inspect_plugins(typer, *, reserved: Optional[Iterable[str]] = None) -> List[PluginInfo]:
    plugins: List[PluginInfo] = []
    reserved_names = set(reserved or ())
    for ep in _iter_entry_points(PLUGIN_GROUP):
        name = getattr(ep, 'name', None) or 'unknown'
        entrypoint, dist_name, dist_version = _entrypoint_details(ep)
        if name in reserved_names:
            plugins.append(
                PluginInfo(
                    name,
                    'reserved',
                    message='name is reserved',
                    entrypoint=entrypoint,
                    distribution=dist_name,
                    version=dist_version,
                )
            )
            continue
        try:
            loaded = ep.load()
        except Exception as exc:
            plugins.append(
                PluginInfo(
                    name,
                    'error',
                    message='failed to load: {0}'.format(exc),
                    entrypoint=entrypoint,
                    distribution=dist_name,
                    version=dist_version,
                )
            )
            continue
        app = _coerce_plugin(loaded, typer)
        if app is None:
            plugins.append(
                PluginInfo(
                    name,
                    'invalid',
                    message='did not return a Typer app',
                    entrypoint=entrypoint,
                    distribution=dist_name,
                    version=dist_version,
                )
            )
            continue
        manifest = _resolve_manifest(loaded)
        if manifest is None:
            manifest = _resolve_manifest(app)
        manifest_errors = _validate_manifest_payload(manifest)
        message = 'manifest invalid' if manifest_errors else None
        plugins.append(
            PluginInfo(
                name,
                'loaded',
                app=app,
                entrypoint=entrypoint,
                distribution=dist_name,
                version=dist_version,
                manifest=manifest,
                manifest_errors=manifest_errors or None,
                message=message,
            )
        )
    return plugins


def _register_plugins(app, typer) -> None:
    infos = _inspect_plugins(typer, reserved=RESERVED_COMMANDS)
    for info in infos:
        if info.status == 'loaded' and info.app is not None:
            app.add_typer(info.app, name=info.name)
            if info.manifest_errors:
                print(
                    'warning: plugin {0} manifest invalid'.format(info.name),
                    file=sys.stderr,
                )
            continue
        message = info.message or info.status
        print(
            'warning: plugin {0} {1}'.format(info.name, message),
            file=sys.stderr,
        )


def main() -> None:
    try:
        app = _build_app()
    except DependencyError as exc:
        print('di-effect doctor requires typer (pip install di-effect-cli)', file=sys.stderr)
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)
    app()


__all__ = [
    'main',
]


if __name__ == '__main__':
    raise SystemExit(main())
