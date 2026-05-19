"""Tests for portability-import inspection helpers."""

# ============================================================================
# Imports
# ============================================================================

import ast
import warnings
from collections.abc import Iterable
from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_tooling.repo.python_portability.imports.inspection as scan_module
import di_effect_tooling.repo.python_portability.imports.policy as portability_imports_state
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.paths.root import repo_root
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _write_pyproject(package_dir: Path, dependencies: str) -> Path:
    return write_text_fixture(
        package_dir / 'pyproject.toml',
        '\n'.join(
            [
                '[project]',
                'name = "pkg-demo"',
                'version = "0.1.0"',
                'dependencies = [',
                dependencies,
                ']',
                '',
            ]
        ),
    )


def _defaults() -> RuntimeNamespace:
    return require_runtime_namespace(portability_imports_state.DEFAULTS)


# ============================================================================
# Tests
# ============================================================================


def test_scan_file_accepts_typing_symbol_import_from_typing(tmp_path: Path) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        'from typing import Protocol\n\nclass Demo(Protocol):\n    pass\n',
    )

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == []


def test_scan_file_accepts_typing_symbol_via_alias_attribute(tmp_path: Path) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        'import typing as t\n\nVALUE = t.Protocol\n',
    )

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == []


def test_scan_file_accepts_typing_extensions_import(tmp_path: Path) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        'from typing_extensions import Protocol\n\nclass Demo(Protocol):\n    pass\n',
    )

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert hits == []
    assert uses_typing_extensions is False


def test_scan_file_flags_direct_attrs_import(tmp_path: Path) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        'import attrs\n',
    )

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == [(1, 'import attrs')]


def test_scan_file_flags_dataclasses_from_import(tmp_path: Path) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        'from dataclasses import dataclass\n',
    )

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == [(1, 'from dataclasses import dataclass')]


def test_scan_file_flags_dataclasses_field_import(tmp_path: Path) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        'from dataclasses import field\n',
    )

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == [(1, 'from dataclasses import field')]


def test_scan_file_flags_disallowed_graphlib_compat_wrapper(tmp_path: Path) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        'from di_effect_foundation.graphlib import TopologicalSorter\n',
    )

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == [(1, 'from di_effect_foundation.graphlib import TopologicalSorter')]


def test_scan_file_flags_direct_graphlib_import(tmp_path: Path) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        'from graphlib import TopologicalSorter\n',
    )

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == [(1, 'from graphlib import TopologicalSorter')]


def test_scan_file_accepts_canonical_graphlib_wrapper(tmp_path: Path) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        'from di_effect_foundation.stdlib.graphlib import TopologicalSorter\n',
    )

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == []


def test_find_disallowed_portability_modules_detects_graphlib_wrapper(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    wrapper = write_text_fixture(
        tmp_path
        / 'packages'
        / 'di-effect-foundation'
        / 'src'
        / 'di_effect_foundation'
        / 'graphlib.py',
        'from graphlib import TopologicalSorter\n',
    )
    monkeypatch.setattr(
        scan_module,
        'package_src_paths',
        lambda _root: [tmp_path / 'packages' / 'di-effect-foundation' / 'src'],
    )

    matches = scan_module.find_disallowed_portability_modules(tmp_path)

    assert matches == [wrapper]


def test_scan_file_flags_direct_tomllib_import(tmp_path: Path) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        'import tomllib\n',
    )

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == [(1, 'import tomllib')]


def test_scan_file_flags_direct_cached_property_import(tmp_path: Path) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        'from functools import cached_property\n',
    )

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == [(1, 'from functools import cached_property')]


def test_scan_file_flags_direct_cache_import(tmp_path: Path) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        'from functools import cache\n',
    )

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == [(1, 'from functools import cache')]


def test_scan_file_flags_direct_asynccontextmanager_import(tmp_path: Path) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        'from contextlib import asynccontextmanager\n',
    )

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == [(1, 'from contextlib import asynccontextmanager')]


def test_scan_file_flags_direct_singledispatchmethod_import(tmp_path: Path) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        'from functools import singledispatchmethod\n',
    )

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == [(1, 'from functools import singledispatchmethod')]


def test_scan_file_flags_parent_module_import_of_disallowed_stdlib_submodule(
    tmp_path: Path,
) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        'from importlib import resources\n',
    )

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == [(1, 'from importlib import resources')]


def test_scan_file_flags_contextlib_symbol_via_module_attribute(tmp_path: Path) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        'import contextlib\n\nVALUE = contextlib.nullcontext\n',
    )

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == [(3, 'VALUE = contextlib.nullcontext')]


def test_scan_file_flags_functools_symbol_via_alias_attribute(tmp_path: Path) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        'import functools as f\n\nVALUE = f.cached_property\n',
    )

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == [(3, 'VALUE = f.cached_property')]


def test_scan_file_flags_typing_star_import(tmp_path: Path) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        'from typing import *\n\nVALUE = Protocol\n',
    )

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == [(1, 'from typing import *')]


def test_scan_file_flags_disallowed_import_inside_inline_python_command(tmp_path: Path) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        '\n'.join(
            [
                'from subprocess import run',
                '',
                "script = '\\n'.join([",
                "    'import importlib.metadata as metadata',",
                '    \'print(metadata.version("pip"))\',',
                '])',
                "run(['python', '-c', script], check=False)",
                '',
            ]
        ),
    )

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == [(4, "    'import importlib.metadata as metadata',")]


def test_scan_file_accepts_safe_inline_python_command(tmp_path: Path) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        '\n'.join(
            [
                'from subprocess import run',
                '',
                "script = '\\n'.join([",
                "    'from pathlib import Path',",
                "    'print(Path.cwd())',",
                '])',
                "run(['python', '-c', script], check=False)",
                '',
            ]
        ),
    )

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == []


def test_scan_file_inline_python_command_avoids_ast_str_deprecation(tmp_path: Path) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        '\n'.join(
            [
                'from subprocess import run',
                '',
                "script = '\\n'.join([",
                "    'from pathlib import Path',",
                "    'print(Path.cwd())',",
                '])',
                "run(['python', '-c', script], check=False)",
                '',
            ]
        ),
    )

    with warnings.catch_warnings():
        warnings.simplefilter('error', DeprecationWarning)
        hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == []


def test_scan_file_skips_inline_python_scan_without_literal_dash_c(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        '\n'.join(
            [
                'HELP = "pass -c to a different tool"',
                '',
                'def demo() -> str:',
                '    return HELP',
                '',
            ]
        ),
    )

    def _fail_inline(*args: object, **kwargs: object) -> NoReturn:  # noqa: ANN001
        raise AssertionError('inline python scan should not run without literal -c token')

    monkeypatch.setattr(scan_module, '_scan_inline_python_commands', _fail_inline)

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == []


def test_scan_file_skips_parse_for_dash_c_substring_without_literal_token(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        '\n'.join(
            [
                'HELP = "--check keeps formatting in verification mode"',
                '',
                'def describe() -> str:',
                '    return HELP',
                '',
            ]
        ),
    )

    def _fail_parse(*args: object, **kwargs: object) -> NoReturn:  # noqa: ANN001
        raise AssertionError('ast.parse should not run for --check substring noise')

    monkeypatch.setattr(scan_module.ast, 'parse', _fail_parse)

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == []


def test_scan_file_skips_parse_for_irrelevant_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        'from pathlib import Path\n\nVALUE = Path.cwd()\n',
    )

    def _fail_parse(*args: object, **kwargs: object) -> NoReturn:  # noqa: ANN001
        raise AssertionError('ast.parse should not run for irrelevant source')

    monkeypatch.setattr(scan_module.ast, 'parse', _fail_parse)

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == []


def test_scan_file_skips_parse_for_symbol_only_hint_text(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        '\n'.join(
            [
                'HELP = "typing_extensions Protocol attrs tomllib di_effect_foundation"',
                '',
                'def describe() -> str:',
                '    return HELP',
                '',
            ]
        ),
    )

    def _fail_parse(*args: object, **kwargs: object) -> NoReturn:  # noqa: ANN001
        raise AssertionError('ast.parse should not run for symbol-only hint text')

    monkeypatch.setattr(scan_module.ast, 'parse', _fail_parse)

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == []


def test_scan_file_skips_parse_for_safe_typing_imports_without_disallowed_symbols(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        '\n'.join(
            [
                'from typing import Dict, List, Optional',
                '',
                'Payload = Dict[str, List[Optional[str]]]',
                '',
            ]
        ),
    )

    def _fail_parse(*args: object, **kwargs: object) -> NoReturn:  # noqa: ANN001
        raise AssertionError('ast.parse should not run for safe typing imports')

    monkeypatch.setattr(scan_module.ast, 'parse', _fail_parse)

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == []


def test_scan_file_avoids_ast_walk_for_direct_import_checks(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = write_text_fixture(
        tmp_path / 'demo.py',
        'import attrs\n',
    )
    original_walk = scan_module.ast.walk
    calls = []

    def _recording_walk(node: ast.AST) -> Iterable[ast.AST]:
        calls.append(type(node).__name__)
        return original_walk(node)

    monkeypatch.setattr(scan_module.ast, 'walk', _recording_walk)

    hits, uses_typing_extensions = scan_module.scan_file(path, is_script=False)

    assert uses_typing_extensions is False
    assert hits == [(1, 'import attrs')]
    assert calls == []


def test_collect_scan_violations_reuses_directory_script_scope_for_all_child_files(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    command_dir = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'commands'
    )
    command_files = [command_dir / 'alpha.py', command_dir / 'beta.py']
    is_script_calls = []
    scan_calls = []

    monkeypatch.setattr(
        scan_module,
        '_iter_scan_targets',
        lambda _root, _target: iter(command_files),
    )
    monkeypatch.setattr(
        scan_module,
        '_is_script_path',
        lambda path, _root: is_script_calls.append(path) or True,
    )
    monkeypatch.setattr(
        scan_module,
        'scan_file',
        lambda path, *, is_script: scan_calls.append((path, is_script)) or ([], False),
    )

    violations, package_dirs = scan_module.collect_scan_violations(tmp_path, [command_dir], [])

    assert violations == []
    assert package_dirs == set()
    assert is_script_calls == [command_dir]
    assert scan_calls == [
        (command_files[0], True),
        (command_files[1], True),
    ]


def test_collect_scan_violations_skips_package_lookup_for_files_without_typing_extensions(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    safe_file = write_text_fixture(
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'commands'
        / 'safe.py',
        'from pathlib import Path\n\nVALUE = Path.cwd()\n',
    )
    lookup_calls = []

    monkeypatch.setattr(
        scan_module,
        '_package_dir_for_path',
        lambda *args, **kwargs: lookup_calls.append(args),
    )

    violations, package_dirs = scan_module.collect_scan_violations(tmp_path, [safe_file], [])

    assert violations == []
    assert package_dirs == set()
    assert lookup_calls == []


def test_package_declares_typing_extensions_dependency(tmp_path: Path) -> None:
    package_dir = tmp_path / 'packages' / 'pkg-demo'
    _write_pyproject(package_dir, '  "typing-extensions>=4.0",')

    assert scan_module.package_declares_dependency(package_dir, 'typing-extensions')


def test_derived_policy_includes_authority_owned_raw_import_bans() -> None:
    defaults = _defaults()

    assert 'attrs' in defaults.disallowed_runtime_modules
    assert 'dataclasses' in defaults.disallowed_stdlib
    assert ('functools', 'cache') in defaults.disallowed_stdlib_module_symbols
    assert 'graphlib' in defaults.disallowed_modules


def test_derived_policy_retired_typing_backport_authority() -> None:
    defaults = _defaults()

    assert defaults.typing_backport_canonical_module == ''
    assert defaults.required_typing_backport_dependency == ''
    assert defaults.disallowed_typing_symbols == set()


def test_default_scan_targets_configured_portability_roots() -> None:
    root = repo_root()
    targets = list(scan_module.package_src_paths(root))
    for extra in _defaults().extra_paths:
        extra_path = root / extra
        if extra_path.exists():
            targets.append(extra_path)

    covered = set()
    expected = set()
    for target in targets:
        for path in scan_module.iter_python_files(root, target):
            covered.add(path.resolve())
        for path in iter_repo_paths_by_suffix(root, paths=[target], suffixes=['.py']):
            expected.add(path.resolve())

    assert covered == expected
    assert any(path.relative_to(root).as_posix().startswith('packages/') for path in covered)
