"""Integration test for CLI plugin entry point discovery."""

import importlib
import sys
from pathlib import Path

import typer

from di_effect_cli import doctor as doctor_module


def _write_plugin_fixture(root: Path, *, module_name: str, plugin_name: str) -> None:
    package_dir = root / module_name
    package_dir.mkdir()
    (package_dir / '__init__.py').write_text('', encoding='utf-8')
    (package_dir / 'cli.py').write_text(
        'import typer\napp = typer.Typer()\n',
        encoding='utf-8',
    )

    dist_name = module_name.replace('_', '-')
    dist_info = root / '{0}-0.0.0.dist-info'.format(dist_name)
    dist_info.mkdir()
    dist_info.joinpath('METADATA').write_text(
        'Metadata-Version: 2.1\nName: {0}\nVersion: 0.0.0\n'.format(dist_name),
        encoding='utf-8',
    )
    dist_info.joinpath('entry_points.txt').write_text(
        '[di_effect_cli.plugins]\n{0} = {1}.cli:app\n'.format(plugin_name, module_name),
        encoding='utf-8',
    )


def test_entry_point_discovery(tmp_path):
    module_name = 'example_plugin_test'
    plugin_name = 'example-plugin-test'
    _write_plugin_fixture(tmp_path, module_name=module_name, plugin_name=plugin_name)

    sys_path = str(tmp_path)
    sys.path.insert(0, sys_path)
    try:
        importlib.invalidate_caches()
        infos = doctor_module._inspect_plugins(typer, reserved={'doctor'})
        matches = [info for info in infos if info.name == plugin_name]
        assert matches
        assert matches[0].status == 'loaded'
    finally:
        if sys_path in sys.path:
            sys.path.remove(sys_path)
        sys.modules.pop(module_name, None)
        sys.modules.pop(module_name + '.cli', None)
        importlib.invalidate_caches()
