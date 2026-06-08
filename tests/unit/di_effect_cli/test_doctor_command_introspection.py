"""Tests for doctor command introspection."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import re
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

import di_effect_cli.doctor.__main__ as doctor_main_module
import di_effect_cli.doctor.runtime.app as doctor_app
import di_effect_cli.doctor.runtime.command_introspection as command_introspection
import di_effect_cli.doctor.runtime.current_checkout as doctor_checkout_module
from di_effect_core.injector.variants.core import Injector
from di_effect_tooling.cli.runtime.entrypoint import click
from di_effect_tooling.cli.runtime.entrypoint import typer
from tests._cli_output import invoke_with_stable_terminal
from tests._namespace import TestNamespace
from tests._namespace import module_double
from tests._toml import write_toml_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _write_command_source(path: Path, content: str) -> None:
    """Write command source."""
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_doctor_main_invokes_app(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}

    def _run_app(app: object, *, prog_name: object = None) -> int:  # noqa: ANN001
        calls['app'] = app
        calls['prog_name'] = prog_name
        return 17

    monkeypatch.setattr(
        doctor_main_module, 'resolve_current_module_root', lambda _path: Path('/repo')
    )
    monkeypatch.setattr(
        doctor_main_module,
        'resolve_entrypoint_repo_root',
        lambda module_root: module_root,
    )
    monkeypatch.setattr(
        doctor_main_module,
        'route_current_checkout',
        lambda repo_root, module_root, *, module_name='di_effect_cli.doctor': None,
    )
    monkeypatch.setattr(doctor_main_module, 'build_app', lambda: 'APP')
    monkeypatch.setattr(doctor_main_module, 'run_app', _run_app)

    assert doctor_main_module.main() == 17
    assert calls['app'] == 'APP'
    assert calls['prog_name'] == 'di-effect'


def test_doctor_main_reexecutes_other_checkout_before_building_app(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        doctor_main_module,
        'resolve_current_module_root',
        lambda _path: Path('/module-root'),
    )
    monkeypatch.setattr(
        doctor_main_module,
        'resolve_entrypoint_repo_root',
        lambda _module_root: Path('/repo-root'),
    )
    monkeypatch.setattr(
        doctor_main_module,
        'route_current_checkout',
        lambda repo_root, module_root, *, module_name='di_effect_cli.doctor': 23,
    )

    with pytest.MonkeyPatch.context() as local_patch:
        local_patch.setattr(
            doctor_main_module, 'build_app', lambda: (_ for _ in ()).throw(AssertionError)
        )
        assert doctor_main_module.main() == 23


def test_doctor_build_app_routes_current_checkout_before_dispatch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []
    monkeypatch.setattr(
        doctor_app,
        'route_callback_current_checkout',
        lambda *args, **kwargs: calls.append((args, kwargs)),
    )

    result = invoke_with_stable_terminal(
        runner,
        doctor_app.build_app(),
        ['policy', 'run', '--help'],
    )

    assert result.exit_code == 0
    assert calls == [
        (
            (Path(doctor_app.__file__),),
            {'module_name': 'di_effect_cli.doctor'},
        )
    ]


def test_doctor_looks_like_checkout_root_accepts_repo_shape(tmp_path: Path) -> None:
    (tmp_path / '.git').mkdir()
    (tmp_path / 'packages').mkdir()
    (tmp_path / '.config' / 'tooling').mkdir(parents=True)
    write_toml_text_file(tmp_path / 'pyproject.toml', '[project]\nname = "di-effect"\n')

    assert doctor_checkout_module.looks_like_checkout_root(tmp_path) is True


def test_doctor_route_current_checkout_reexecutes_other_checkout(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo_root = tmp_path / 'task'
    repo_root.mkdir()
    module_root = tmp_path / 'primary'
    module_root.mkdir()
    monkeypatch.delenv(doctor_checkout_module.ACTIVE_ROOT_ENV, raising=False)
    monkeypatch.setattr(
        doctor_checkout_module, 'run_current_checkout_module', lambda root, **_kwargs: 19
    )

    assert doctor_checkout_module.route_current_checkout(repo_root, module_root) == 19


def test_doctor_route_current_checkout_raises_when_reexec_does_not_switch(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    repo_root = tmp_path / 'task'
    repo_root.mkdir()
    module_root = tmp_path / 'primary'
    module_root.mkdir()
    monkeypatch.setenv(doctor_checkout_module.ACTIVE_ROOT_ENV, str(repo_root))

    with pytest.raises(SystemExit, match='Unable to activate current checkout'):
        doctor_checkout_module.route_current_checkout(repo_root, module_root)


def test_doctor_run_current_checkout_module_uses_repo_pythonpath(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo_root = tmp_path / 'task'
    repo_root.mkdir()
    captured = {}
    monkeypatch.setattr(
        doctor_checkout_module,
        'apply_pythonpath',
        lambda *, root: {'PYTHONPATH': 'BASE', 'ROOT': str(root)},
    )
    monkeypatch.setattr(
        doctor_checkout_module.sys, 'argv', ['di_effect_cli.doctor', 'policy', 'run']
    )

    def _capture_run_command(command: object, env: object, cwd: object) -> str:  # noqa: ANN001
        captured['command'] = list(command)
        captured['env'] = dict(env)
        captured['cwd'] = cwd
        return 'RESULT'

    monkeypatch.setattr(doctor_checkout_module, 'run_command', _capture_run_command)
    monkeypatch.setattr(doctor_checkout_module, 'command_exit_code', lambda result: 0)

    assert doctor_checkout_module.run_current_checkout_module(repo_root) == 0
    assert captured['command'] == [
        str(repo_root / 'di-effect'),
        'policy',
        'run',
    ]
    assert captured['env']['PYTHONPATH'] == 'BASE'
    assert captured['env']['ROOT'] == str(repo_root)
    assert captured['env'][doctor_checkout_module.ACTIVE_ROOT_ENV] == str(repo_root)
    assert captured['cwd'] == Path.cwd()


def test_module_name_from_path_slug(tmp_path: Path) -> None:
    script_path = tmp_path / 'Some Dir' / 'Script Name.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    _write_command_source(script_path, 'class Demo:\n    pass\n\napp = Demo()\n')
    app = command_introspection.load_command_app(script_path)
    module_name = app.__class__.__module__
    assert module_name.startswith('cli_')
    assert re.fullmatch(r'cli_[a-z0-9_]+', module_name) is not None


def test_load_injector_invalid_format() -> None:
    with pytest.raises(ValueError):
        command_introspection.load_injector('invalid')


def test_load_injector_default() -> None:
    injector = command_introspection.load_injector(None)
    assert isinstance(injector, Injector)


def test_load_injector_accepts_injector_like_return(monkeypatch: pytest.MonkeyPatch) -> None:
    module = module_double('doctor_factory_module_like')

    class Graph:
        pass

    class InjectorLike:
        dependency_graph = Graph()

        def diagnostics(self) -> object:
            return {}

        def plan_cache_prune(self, *, strict: object = False) -> object:
            return {'strict': strict}

        def plan_cache_snapshot(self) -> object:
            return {'plans': []}

    def build() -> object:
        return InjectorLike()

    module.build = build
    monkeypatch.setitem(sys.modules, 'doctor_factory_module_like', module)

    injector = command_introspection.load_injector('doctor_factory_module_like:build')

    assert isinstance(injector, InjectorLike)


def test_load_injector_requires_callable(monkeypatch: pytest.MonkeyPatch) -> None:
    module = module_double('doctor_factory_module')
    module.build = object()
    monkeypatch.setitem(sys.modules, 'doctor_factory_module', module)
    with pytest.raises(TypeError):
        command_introspection.load_injector('doctor_factory_module:build')


def test_load_injector_requires_injector_return(monkeypatch: pytest.MonkeyPatch) -> None:
    module = module_double('doctor_factory_module_return')

    def build() -> object:
        return object()

    module.build = build
    monkeypatch.setitem(sys.modules, 'doctor_factory_module_return', module)
    with pytest.raises(TypeError):
        command_introspection.load_injector('doctor_factory_module_return:build')


def test_load_command_app_missing_path(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match='Command source not found'):
        command_introspection.load_command_app(tmp_path / 'missing.py')


def test_load_command_app_invalid_spec(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    script_path = tmp_path / 'bad_spec.py'
    _write_command_source(script_path, 'app = None\n')

    monkeypatch.setattr(
        importlib.util,
        'spec_from_file_location',
        lambda *_a, **_k: TestNamespace(loader=None),
    )
    with pytest.raises(ValueError, match='Unable to load command source'):
        command_introspection.load_command_app(script_path)


def test_load_command_app_doctor_path(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    doctor_path = tmp_path / 'di_effect_cli' / 'doctor.py'
    doctor_path.parent.mkdir(parents=True, exist_ok=True)
    _write_command_source(doctor_path, '# doctor stub\n')
    sentinel = object()
    monkeypatch.setattr(doctor_app, 'build_app', lambda: sentinel)
    assert command_introspection.load_command_app(doctor_path) is sentinel


def test_load_command_app_requires_app(tmp_path: Path) -> None:
    script_path = tmp_path / 'no_app.py'
    _write_command_source(script_path, 'value = 1\n')
    with pytest.raises(ValueError, match='Typer app'):
        command_introspection.load_command_app(script_path)


def test_load_command_app_returns_app(tmp_path: Path) -> None:
    script_path = tmp_path / 'has_app.py'
    _write_command_source(script_path, 'class Demo:\n    pass\n\napp = Demo()\n')
    app = command_introspection.load_command_app(script_path)
    assert app.__class__.__name__ == 'Demo'


def test_load_command_app_registers_module_before_decorators_run(tmp_path: Path) -> None:
    script_path = tmp_path / 'decorated_app.py'
    _write_command_source(
        script_path,
        (
            'import sys\n'
            '\n'
            'def require_import_visible(cls):\n'
            '    if sys.modules.get(cls.__module__) is None:\n'
            '        raise RuntimeError("module not registered")\n'
            '    return cls\n'
            '\n'
            '@require_import_visible\n'
            'class Demo:\n'
            '    def __init__(self, value):\n'
            '        self.value = value\n'
            '\n'
            'app = Demo("ok")\n'
        ),
    )
    app = command_introspection.load_command_app(script_path)
    assert app.value == 'ok'


def test_select_command_handles_groups() -> None:
    app = typer.Typer()

    @app.command()
    def first() -> None:
        return None

    @app.command()
    def second() -> None:
        return None

    with pytest.raises(ValueError, match='Multiple commands'):
        command_introspection.select_command(app, None)
    with pytest.raises(ValueError, match='Unknown command'):
        command_introspection.select_command(app, 'missing')
    selected = command_introspection.select_command(app, 'first')
    assert selected.name == 'first'


def test_select_command_handles_structural_groups(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    commands = {
        'first': click.Command('first'),
        'second': click.Command('second'),
    }
    group = type('StructuralGroup', (), {'commands': commands})()

    monkeypatch.setattr(command_introspection, 'get_typer_command', lambda _app: group)

    with pytest.raises(ValueError, match='Multiple commands'):
        command_introspection.select_command(object(), None)
    with pytest.raises(ValueError, match='Unknown command'):
        command_introspection.select_command(object(), 'missing')
    selected = command_introspection.select_command(object(), 'first')
    assert selected.name == 'first'


def test_select_command_single_command_default() -> None:
    app = typer.Typer()

    @app.command()
    def only() -> None:
        return None

    selected = command_introspection.select_command(app, None)
    assert selected.name == 'only'


def test_select_command_group_single(monkeypatch: pytest.MonkeyPatch) -> None:
    group = click.Group()

    @group.command()
    def only() -> None:
        return None

    monkeypatch.setattr('typer.main.get_command', lambda _app: group)
    selected = command_introspection.select_command(object(), None)
    assert selected.name == 'only'


def test_select_command_returns_command(monkeypatch: pytest.MonkeyPatch) -> None:
    command = click.Command('solo')
    monkeypatch.setattr('typer.main.get_command', lambda _app: command)
    selected = command_introspection.select_command(object(), None)
    assert selected is command


def test_template_values_from_command_variants() -> None:
    options = [
        click.Option(['--tags'], multiple=True, default=('a', 'b')),
        click.Option(['--empty'], multiple=True, default=()),
        click.Option(['--name'], default='alice'),
        click.Option(['--flag'], type=click.BOOL),
        click.Option(['--count'], type=click.INT),
        click.Option(['--ratio'], type=click.FLOAT),
        click.Option(['--other']),
    ]
    command = TestNamespace(params=options)
    values = command_introspection.template_values_from_command(command, ignore_keys=[])
    assert values['tags'] == ['a', 'b']
    assert values['empty'] == []
    assert values['name'] == 'alice'
    assert values['flag'] is False
    assert values['count'] == 0
    assert values['ratio'] == 0.0
    assert values['other'] == ''


def test_template_values_from_command_multiple_none_default() -> None:
    option = click.Option(['--items'], multiple=True, default=None)
    command = TestNamespace(params=[option])
    values = command_introspection.template_values_from_command(command, ignore_keys=[])
    assert values['items'] == []


def test_template_values_from_command_unset_sentinel_defaults() -> None:
    class Sentinel:
        name = 'UNSET'

        def __repr__(self) -> str:
            return 'Sentinel.UNSET'

    class ReprOnly:
        def __repr__(self) -> str:
            return 'Sentinel.UNSET'

    options = [
        click.Option(['--flag'], type=click.BOOL, default=Sentinel()),
        click.Option(['--count'], type=click.INT, default=ReprOnly()),
    ]
    command = TestNamespace(params=options)
    values = command_introspection.template_values_from_command(command, ignore_keys=[])
    assert values['flag'] is False
    assert values['count'] == 0


def test_template_values_and_option_names() -> None:
    opt_name = click.Option(['--name'], default='alice')
    opt_skip = click.Option(['--skip'], default='ignored')
    command = TestNamespace(params=[opt_name, opt_skip, click.Argument(['arg'])])

    values = command_introspection.template_values_from_command(command, ignore_keys=['skip'])
    assert values == {'name': 'alice'}

    names = command_introspection.option_names_from_command(command, ignore_keys=['skip'])
    assert names == ['name']


# ============================================================================
# Module State
# ============================================================================

runner = CliRunner()
