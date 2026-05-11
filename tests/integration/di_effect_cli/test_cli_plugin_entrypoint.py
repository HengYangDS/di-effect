"""Integration test for CLI plugin entry point discovery."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import sys
from pathlib import Path

import di_effect_cli.doctor.extensions.inspection as doctor_plugins
import di_effect_cli.doctor.extensions.scaffold as doctor_scaffold
from di_effect_tooling.cli.runtime_support.entrypoint import typer

# ============================================================================
# Private Helpers
# ============================================================================


def _write_plugin_fixture(root: Path, *, module_name: str, plugin_name: str) -> None:
    """Write plugin fixture."""
    package_dir = root / module_name
    package_dir.mkdir()
    (package_dir / '__init__.py').write_text('', encoding='utf-8')
    (package_dir / 'cli.py').write_text(
        'import typer\napp = typer.Typer()\n',
        encoding='utf-8',
    )

    dist_name = module_name.replace('_', '-')
    dist_info = root / f'{dist_name}-0.0.0.dist-info'
    dist_info.mkdir()
    dist_info.joinpath('METADATA').write_text(
        f'Metadata-Version: 2.1\nName: {dist_name}\nVersion: 0.0.0\n',
        encoding='utf-8',
    )
    dist_info.joinpath('entry_points.txt').write_text(
        f'[di_effect_cli.plugins]\n{plugin_name} = {module_name}.cli:app\n',
        encoding='utf-8',
    )


# ============================================================================
# Tests
# ============================================================================


def test_entry_point_discovery(tmp_path: Path) -> None:
    module_name = 'example_plugin_test'
    plugin_name = 'example-plugin-test'
    _write_plugin_fixture(tmp_path, module_name=module_name, plugin_name=plugin_name)

    sys_path = str(tmp_path)
    sys.path.insert(0, sys_path)
    try:
        importlib.invalidate_caches()
        infos = doctor_plugins.inspect_plugins(typer, reserved={'doctor'})
        matches = [info for info in infos if info.name == plugin_name]
        assert matches
        assert matches[0].status == 'loaded'
        assert matches[0].manifest['entry_point_group'] == 'di_effect_cli.plugins'
        assert matches[0].manifest['extension_point'] == plugin_name
        assert matches[0].manifest_errors is None
    finally:
        if sys_path in sys.path:
            sys.path.remove(sys_path)
        sys.modules.pop(module_name, None)
        sys.modules.pop(module_name + '.cli', None)
        importlib.invalidate_caches()


def test_plugin_scaffold_smoke(tmp_path: Path) -> None:
    plugin_name = 'scaffold-plugin'
    plugin_dir = tmp_path / 'plugin_scaffold'
    doctor_scaffold.scaffold_plugin(plugin_dir, plugin_name)

    package_slug = plugin_name.replace('-', '_')
    dist_slug = plugin_name
    dist_name = f'di-effect-cli-plugin-{dist_slug}'
    dist_info = plugin_dir / f'{dist_name}-0.1.0.dist-info'
    dist_info.mkdir()
    dist_info.joinpath('METADATA').write_text(
        f'Metadata-Version: 2.1\nName: {dist_name}\nVersion: 0.1.0\n',
        encoding='utf-8',
    )
    dist_info.joinpath('entry_points.txt').write_text(
        f'[di_effect_cli.plugins]\n{plugin_name} = {package_slug}.cli:app\n',
        encoding='utf-8',
    )

    sys_path = str(plugin_dir)
    src_path = str(plugin_dir / 'src')
    sys.path.insert(0, sys_path)
    sys.path.insert(0, src_path)
    try:
        importlib.invalidate_caches()
        infos = doctor_plugins.inspect_plugins(typer, reserved={'doctor'})
        matches = [info for info in infos if info.name == plugin_name]
        assert matches
        assert matches[0].status == 'loaded'
    finally:
        for path in (src_path, sys_path):
            if path in sys.path:
                sys.path.remove(path)
        sys.modules.pop(package_slug, None)
        sys.modules.pop(package_slug + '.cli', None)
        importlib.invalidate_caches()
