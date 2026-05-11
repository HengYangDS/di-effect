"""Tests for di_effect_tooling.repo.module.import_surface."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.module.import_surface as module
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _write_module(root: Path, package: str, module_name: str, content: str) -> Path:
    src_root = root / 'packages' / package / 'src'
    parts = module_name.split('.')
    module_path = src_root.joinpath(*parts).with_suffix('.py')
    module_path.parent.mkdir(parents=True, exist_ok=True)
    for index in range(len(parts) - 1):
        package_dir = src_root.joinpath(*parts[: index + 1])
        init_file = package_dir / '__init__.py'
        if not init_file.exists():
            init_file.write_text('', encoding='utf-8')
    module_path.write_text(content, encoding='utf-8')
    return module_path


def _clear_caches() -> None:
    module._SOURCE_ROOTS_CACHE.clear()  # noqa: SLF001
    module._RESOLVED_PATH_CACHE.clear()  # noqa: SLF001
    module._RESOLVED_SOURCE_ROOTS_CACHE.clear()  # noqa: SLF001
    module._MODULE_FILE_CACHE.clear()  # noqa: SLF001
    module._MODULE_NAME_CACHE.clear()  # noqa: SLF001
    module._MODULE_EXPORT_CACHE.clear()  # noqa: SLF001


# ============================================================================
# Tests
# ============================================================================


def test_resolve_module_file_returns_module_and_package_init(tmp_path: Path) -> None:
    module_file = _write_module(tmp_path, 'demo', 'di_effect_demo.existing', 'VALUE = 1\n')
    package_init = write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'src' / 'di_effect_demo' / 'pkg' / '__init__.py',
        '"""Package boundary."""\n',
    )

    assert module.resolve_module_file(tmp_path, 'di_effect_demo.existing') == module_file
    assert module.resolve_module_file(tmp_path, 'di_effect_demo.pkg') == package_init


def test_resolve_module_dir_helpers_return_expected_directories(tmp_path: Path) -> None:
    _write_module(tmp_path, 'demo', 'di_effect_demo.pkg.inner', 'VALUE = 1\n')

    package_root_dir = module.resolve_package_root_dir(tmp_path, 'di_effect_demo')
    module_dir = module.resolve_module_dir(tmp_path, 'di_effect_demo.pkg')

    assert package_root_dir == tmp_path / 'packages' / 'demo' / 'src' / 'di_effect_demo'
    assert module_dir == tmp_path / 'packages' / 'demo' / 'src' / 'di_effect_demo' / 'pkg'


def test_resolve_non_package_parent_module_file_flags_submodule_under_module(
    tmp_path: Path,
) -> None:
    module_file = _write_module(
        tmp_path,
        'demo',
        'di_effect_demo.artifact_defaults',
        'VALUE = 1\n',
    )
    _write_module(tmp_path, 'demo', 'di_effect_demo.pkg.inner', 'VALUE = 1\n')

    assert (
        module.resolve_non_package_parent_module_file(
            tmp_path,
            'di_effect_demo.artifact_defaults.workspace',
        )
        == module_file
    )
    assert (
        module.resolve_non_package_parent_module_file(tmp_path, 'di_effect_demo.pkg.inner') is None
    )


def test_module_name_for_path_returns_package_and_module_names(tmp_path: Path) -> None:
    module_file = _write_module(tmp_path, 'demo', 'di_effect_demo.pkg.inner', 'VALUE = 1\n')
    package_init = write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'src' / 'di_effect_demo' / '__init__.py',
        '"""Package boundary."""\n',
    )

    assert module.module_name_for_path(tmp_path, module_file) == 'di_effect_demo.pkg.inner'
    assert module.module_name_for_path(tmp_path, package_init) == 'di_effect_demo'


def test_module_name_for_path_reuses_cached_resolution(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module_file = _write_module(tmp_path, 'demo', 'di_effect_demo.pkg.inner', 'VALUE = 1\n')
    _clear_caches()
    resolve_calls = []
    original_resolve = module.Path.resolve

    def _tracking_resolve(path_obj: object) -> object:  # noqa: ANN001
        resolve_calls.append(path_obj.as_posix())
        return original_resolve(path_obj)

    monkeypatch.setattr(module.Path, 'resolve', _tracking_resolve)

    assert module.module_name_for_path(tmp_path, module_file) == 'di_effect_demo.pkg.inner'
    first_call_count = len(resolve_calls)

    assert first_call_count > 0
    assert module.module_name_for_path(tmp_path, module_file) == 'di_effect_demo.pkg.inner'
    assert len(resolve_calls) == first_call_count


def test_package_name_for_module_maps_repo_packages() -> None:
    assert module.package_name_for_module('di_effect_demo.pkg.inner') == 'di-effect-demo'
    assert module.package_name_for_module('json') is None


def test_symbol_exists_accepts_child_module_for_package_init(tmp_path: Path) -> None:
    init_file = write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'src' / 'di_effect_demo' / '__init__.py',
        '"""Package boundary."""\n',
    )
    _write_module(tmp_path, 'demo', 'di_effect_demo.attrs', 'VALUE = 1\n')

    assert module.symbol_exists(init_file, 'attrs') is True


def test_module_exports_include_conditional_and_try_guarded_names(tmp_path: Path) -> None:
    module_file = _write_module(
        tmp_path,
        'demo',
        'di_effect_demo.compat',
        '\n'.join(
            [
                'FLAG = True',
                '',
                'if FLAG:',
                '    class Thing:',
                '        pass',
                'else:',
                '    Thing = object',
                '',
                'try:',
                '    from functools import lru_cache as cache',
                'except ImportError:',
                '    def cache(fn):',
                '        return fn',
                '',
            ]
        )
        + '\n',
    )

    assert module.symbol_exists(module_file, 'Thing') is True
    assert module.symbol_exists(module_file, 'cache') is True
