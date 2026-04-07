"""Tests for scripts.checks.check_compat_imports."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
from di_effect_tooling.repo.root import repo_root
from scripts.checks import check_compat_imports as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')
    return path


def _write_pyproject(package_dir: Path, dependencies: str) -> Path:
    return _write(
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


# ============================================================================
# Tests
# ============================================================================


def test_scan_file_flags_typing_symbol_import_from_typing(tmp_path: Path) -> None:
    path = _write(
        tmp_path / 'demo.py',
        'from typing import Protocol\n\nclass Demo(Protocol):\n    pass\n',
    )

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == [(1, 'from typing import Protocol')]


def test_scan_file_flags_typed_dict_import_from_typing(tmp_path: Path) -> None:
    path = _write(
        tmp_path / 'demo.py',
        'from typing import TypedDict\n\nclass Demo(TypedDict):\n    value: str\n',
    )

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == [(1, 'from typing import TypedDict')]


def test_scan_file_flags_typing_symbol_via_alias_attribute(tmp_path: Path) -> None:
    path = _write(
        tmp_path / 'demo.py',
        'import typing as t\n\nVALUE = t.Protocol\n',
    )

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == [(3, 'VALUE = t.Protocol')]


def test_scan_file_accepts_typing_extensions_import(tmp_path: Path) -> None:
    path = _write(
        tmp_path / 'demo.py',
        'from typing_extensions import Protocol\n\nclass Demo(Protocol):\n    pass\n',
    )

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert hits == []
    assert uses_typing_extensions is True


def test_scan_file_flags_direct_attrs_import(tmp_path: Path) -> None:
    path = _write(
        tmp_path / 'demo.py',
        'import attrs\n',
    )

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == [(1, 'import attrs')]


def test_scan_file_flags_disallowed_graphlib_compat_wrapper(tmp_path: Path) -> None:
    path = _write(
        tmp_path / 'demo.py',
        'from di_effect_compat.graphlib import TopologicalSorter\n',
    )

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == [(1, 'from di_effect_compat.graphlib import TopologicalSorter')]


def test_scan_file_accepts_direct_graphlib_import(tmp_path: Path) -> None:
    path = _write(
        tmp_path / 'demo.py',
        'from graphlib import TopologicalSorter\n',
    )

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == []


def test_find_disallowed_compat_modules_detects_graphlib_wrapper(
    tmp_path: Path,
    monkeypatch,
) -> None:
    wrapper = _write(
        tmp_path / 'packages' / 'di-effect-compat' / 'src' / 'di_effect_compat' / 'graphlib.py',
        'from graphlib import TopologicalSorter\n',
    )
    monkeypatch.setattr(
        module,
        'package_src_paths',
        lambda _root: [tmp_path / 'packages' / 'di-effect-compat' / 'src'],  # noqa: SLF001
    )

    matches = module._find_disallowed_compat_modules(tmp_path)  # noqa: SLF001

    assert matches == [wrapper]


def test_scan_file_flags_direct_tomllib_import(tmp_path: Path) -> None:
    path = _write(
        tmp_path / 'demo.py',
        'import tomllib\n',
    )

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == [(1, 'import tomllib')]


def test_scan_file_flags_direct_cached_property_import(tmp_path: Path) -> None:
    path = _write(
        tmp_path / 'demo.py',
        'from functools import cached_property\n',
    )

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == [(1, 'from functools import cached_property')]


def test_scan_file_flags_direct_cache_import(tmp_path: Path) -> None:
    path = _write(
        tmp_path / 'demo.py',
        'from functools import cache\n',
    )

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == [(1, 'from functools import cache')]


def test_scan_file_flags_direct_asynccontextmanager_import(tmp_path: Path) -> None:
    path = _write(
        tmp_path / 'demo.py',
        'from contextlib import asynccontextmanager\n',
    )

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == [(1, 'from contextlib import asynccontextmanager')]


def test_scan_file_flags_direct_singledispatchmethod_import(tmp_path: Path) -> None:
    path = _write(
        tmp_path / 'demo.py',
        'from functools import singledispatchmethod\n',
    )

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == [(1, 'from functools import singledispatchmethod')]


def test_scan_file_flags_parent_module_import_of_disallowed_stdlib_submodule(
    tmp_path: Path,
) -> None:
    path = _write(
        tmp_path / 'demo.py',
        'from importlib import resources\n',
    )

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == [(1, 'from importlib import resources')]


def test_scan_file_flags_contextlib_symbol_via_module_attribute(tmp_path: Path) -> None:
    path = _write(
        tmp_path / 'demo.py',
        'import contextlib\n\nVALUE = contextlib.nullcontext\n',
    )

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == [(3, 'VALUE = contextlib.nullcontext')]


def test_scan_file_flags_functools_symbol_via_alias_attribute(tmp_path: Path) -> None:
    path = _write(
        tmp_path / 'demo.py',
        'import functools as f\n\nVALUE = f.cached_property\n',
    )

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == [(3, 'VALUE = f.cached_property')]


def test_scan_file_flags_typing_star_import(tmp_path: Path) -> None:
    path = _write(
        tmp_path / 'demo.py',
        'from typing import *\n\nVALUE = Protocol\n',
    )

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == [(1, 'from typing import *')]


def test_scan_file_flags_disallowed_import_inside_inline_python_command(tmp_path: Path) -> None:
    path = _write(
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

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == [(4, "    'import importlib.metadata as metadata',")]


def test_scan_file_accepts_safe_inline_python_command(tmp_path: Path) -> None:
    path = _write(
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

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == []


def test_scan_file_skips_inline_python_scan_without_literal_dash_c(
    tmp_path: Path,
    monkeypatch,
) -> None:
    path = _write(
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

    def _fail_inline(*args, **kwargs):  # noqa: ANN001
        raise AssertionError('inline python scan should not run without literal -c token')

    monkeypatch.setattr(module, '_scan_inline_python_commands', _fail_inline)  # noqa: SLF001

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == []


def test_scan_file_skips_parse_for_dash_c_substring_without_literal_token(
    tmp_path: Path,
    monkeypatch,
) -> None:
    path = _write(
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

    def _fail_parse(*args, **kwargs):  # noqa: ANN001
        raise AssertionError('ast.parse should not run for --check substring noise')

    monkeypatch.setattr(module.ast, 'parse', _fail_parse)  # noqa: SLF001

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == []


def test_scan_file_skips_parse_for_irrelevant_source(tmp_path: Path, monkeypatch) -> None:
    path = _write(
        tmp_path / 'demo.py',
        'from pathlib import Path\n\nVALUE = Path.cwd()\n',
    )

    def _fail_parse(*args, **kwargs):  # noqa: ANN001
        raise AssertionError('ast.parse should not run for irrelevant source')

    monkeypatch.setattr(module.ast, 'parse', _fail_parse)  # noqa: SLF001

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == []


def test_scan_file_skips_parse_for_symbol_only_hint_text(tmp_path: Path, monkeypatch) -> None:
    path = _write(
        tmp_path / 'demo.py',
        '\n'.join(
            [
                'HELP = "typing_extensions Protocol attrs tomllib di_effect_compat"',
                '',
                'def describe() -> str:',
                '    return HELP',
                '',
            ]
        ),
    )

    def _fail_parse(*args, **kwargs):  # noqa: ANN001
        raise AssertionError('ast.parse should not run for symbol-only hint text')

    monkeypatch.setattr(module.ast, 'parse', _fail_parse)  # noqa: SLF001

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == []


def test_scan_file_skips_parse_for_safe_typing_imports_without_disallowed_symbols(
    tmp_path: Path,
    monkeypatch,
) -> None:
    path = _write(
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

    def _fail_parse(*args, **kwargs):  # noqa: ANN001
        raise AssertionError('ast.parse should not run for safe typing imports')

    monkeypatch.setattr(module.ast, 'parse', _fail_parse)  # noqa: SLF001

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == []


def test_scan_file_avoids_ast_walk_for_direct_import_checks(
    tmp_path: Path,
    monkeypatch,
) -> None:
    path = _write(
        tmp_path / 'demo.py',
        'import attrs\n',
    )
    original_walk = module.ast.walk
    calls = []

    def _recording_walk(node):  # noqa: ANN001
        calls.append(type(node).__name__)
        return original_walk(node)

    monkeypatch.setattr(module.ast, 'walk', _recording_walk)  # noqa: SLF001

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == [(1, 'import attrs')]
    assert calls == []


def test_package_declares_typing_extensions_dependency(tmp_path: Path) -> None:
    package_dir = tmp_path / 'packages' / 'pkg-demo'
    _write_pyproject(package_dir, '  "typing-extensions>=4.0",')

    assert module._package_declares_dependency(package_dir, 'typing-extensions')  # noqa: SLF001


def test_derived_policy_includes_authority_owned_raw_import_bans() -> None:
    assert 'attrs' in module.DISALLOWED_RUNTIME_MODULES
    assert 'dataclasses' in module.DISALLOWED_STDLIB
    assert ('functools', 'cache') in module.DISALLOWED_STDLIB_MODULE_SYMBOLS
    assert 'graphlib' in module.DISALLOWED_MODULES


def test_derived_policy_uses_py36_typing_backport_authority() -> None:
    assert module.TYPING_BACKPORT_CANONICAL_MODULE == 'typing_extensions'
    assert module.REQUIRED_TYPING_BACKPORT_DEPENDENCY == 'typing-extensions'
    assert 'Protocol' in module.DISALLOWED_TYPING_SYMBOLS


def test_main_flags_missing_typing_extensions_dependency(
    tmp_path: Path,
    monkeypatch,
) -> None:
    package_dir = tmp_path / 'packages' / 'pkg-demo'
    _write_pyproject(package_dir, '')
    _write(
        package_dir / 'src' / 'pkg_demo' / 'protocols.py',
        'from typing_extensions import Protocol\n\nclass Demo(Protocol):\n    pass\n',
    )
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [package_dir / 'src'])  # noqa: SLF001
    monkeypatch.setattr(
        module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )  # noqa: SLF001

    exit_code = module.main([])

    assert exit_code == 1
    assert reports == [
        (
            render_report(
                'Compat import check',
                [
                    render_section(
                        'Summary',
                        rows=[
                            ('Status', 'failed'),
                            ('Import violations', 0),
                            ('Disallowed compat modules', 0),
                            ('Missing runtime dependencies', 1),
                            ('Issues', 1),
                        ],
                    ),
                    render_section(
                        'Missing runtime dependencies',
                        bullets=[
                            'packages/pkg-demo/pyproject.toml: package imports typing_extensions '
                            'but does not declare runtime dependency `typing-extensions`'
                        ],
                    ),
                    render_section(
                        'Guidance',
                        bullets=[
                            'use di_effect_compat.<capability> wrappers instead of direct stdlib or backport imports',
                            'use typing_extensions instead of typing backports from typing',
                            'use di_effect_compat.attrs instead of attrs or dataclasses',
                            'declare runtime dependency `typing-extensions` when importing typing_extensions',
                            'scripts must use di_effect_stdlib.config.loaders.files.load_toml_file for TOML parsing',
                        ],
                    ),
                ],
            ),
            {'level': 'error'},
        )
    ]


def test_main_scans_githooks_extra_path(
    tmp_path: Path,
    monkeypatch,
) -> None:
    _write(
        tmp_path / '.githooks' / 'hook.py',
        'import attrs\n',
    )
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(
        module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )  # noqa: SLF001

    exit_code = module.main([])
    report, kwargs = reports[0]

    assert exit_code == 1
    assert kwargs == {'level': 'error'}
    assert 'Import violations' in report
    assert '.githooks/hook.py:1: import attrs' in report.replace('\\', '/')


def test_main_scans_root_conftest_extra_path(
    tmp_path: Path,
    monkeypatch,
) -> None:
    _write(
        tmp_path / 'conftest.py',
        'import attrs\n',
    )
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(
        module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )  # noqa: SLF001

    exit_code = module.main([])
    report, kwargs = reports[0]

    assert exit_code == 1
    assert kwargs == {'level': 'error'}
    assert 'Import violations' in report
    assert 'conftest.py:1: import attrs' in report.replace('\\', '/')


def test_main_scopes_to_requested_paths(
    tmp_path: Path,
    monkeypatch,
) -> None:
    _write(
        tmp_path / 'scripts' / 'safe.py',
        'from pathlib import Path\n\nVALUE = Path.cwd()\n',
    )
    _write(
        tmp_path / 'scripts' / 'bad.py',
        'import attrs\n',
    )
    emitted = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', emitted.append)

    exit_code = module.main(['scripts/safe.py'])

    assert exit_code == 0
    assert emitted == ['Compat import check passed.']


def test_main_accepts_declared_typing_extensions_dependency(
    tmp_path: Path,
    monkeypatch,
) -> None:
    package_dir = tmp_path / 'packages' / 'pkg-demo'
    _write_pyproject(package_dir, '  "typing-extensions>=4.0",')
    _write(
        package_dir / 'src' / 'pkg_demo' / 'protocols.py',
        'from typing_extensions import Protocol\n\nclass Demo(Protocol):\n    pass\n',
    )
    emitted = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [package_dir / 'src'])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', emitted.append)

    exit_code = module.main([])

    assert exit_code == 0
    assert emitted == ['Compat import check passed.']


def test_main_scoped_package_file_still_checks_runtime_dependency(
    tmp_path: Path,
    monkeypatch,
) -> None:
    package_dir = tmp_path / 'packages' / 'pkg-demo'
    _write_pyproject(package_dir, '')
    _write(
        package_dir / 'src' / 'pkg_demo' / 'protocols.py',
        'from typing_extensions import Protocol\n\nclass Demo(Protocol):\n    pass\n',
    )
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [package_dir / 'src'])  # noqa: SLF001
    monkeypatch.setattr(
        module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )  # noqa: SLF001

    exit_code = module.main(['packages/pkg-demo/src/pkg_demo/protocols.py'])

    assert exit_code == 1
    report, kwargs = reports[0]
    assert kwargs == {'level': 'error'}
    assert 'packages/pkg-demo/pyproject.toml' in report.replace('\\', '/')
    assert 'typing-extensions' in report


def test_main_skips_package_lookup_for_files_without_typing_extensions(
    tmp_path: Path,
    monkeypatch,
) -> None:
    _write(
        tmp_path / 'scripts' / 'safe.py',
        'from pathlib import Path\n\nVALUE = Path.cwd()\n',
    )
    emitted = []
    lookup_calls = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(
        module, '_package_dir_for_path', lambda *args, **kwargs: lookup_calls.append(args)
    )  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', emitted.append)

    exit_code = module.main(['scripts/safe.py'])

    assert exit_code == 0
    assert emitted == ['Compat import check passed.']
    assert lookup_calls == []


def test_run_skips_on_cache_hit(tmp_path: Path, monkeypatch) -> None:
    package_dir = tmp_path / 'packages' / 'pkg-demo'
    target = _write(
        package_dir / 'src' / 'pkg_demo' / 'protocols.py',
        'from typing_extensions import Protocol\n',
    )
    _write_pyproject(package_dir, '  "typing-extensions>=4.0",')
    messages = []

    monkeypatch.setenv(module.CACHE_ENV, '1')
    monkeypatch.setattr(module, 'apply_cli_options', lambda *args, **kwargs: None)  # noqa: SLF001
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [package_dir / 'src'])  # noqa: SLF001
    monkeypatch.setattr(module, '_resolve_scan_targets', lambda _root, _paths: [target])  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_compute_repo_state',
        lambda *args, **kwargs: {'head': 'abc', 'dirty': 'def'},
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'load_cache_entries',
        lambda *args, **kwargs: {
            module._cache_key([target]): {
                'fingerprint': 'stale',
                'repo_state': {'head': 'abc', 'dirty': 'def'},
            }
        },  # noqa: SLF001
    )
    monkeypatch.setattr(
        module,
        'emit_check_skip',
        lambda label, *, reason: messages.append('{0} skipped: {1}.'.format(label, reason)),
    )
    monkeypatch.setattr(
        module,
        '_scan_file',
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError('_scan_file should not run')),
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_find_disallowed_compat_modules',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('_find_disallowed_compat_modules should not run')
        ),
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_compute_fingerprint',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('_compute_fingerprint should not run on repo-state cache hit')
        ),
    )  # noqa: SLF001

    exit_code = module.run(
        ctx=None,
        paths=[Path('packages/pkg-demo/src/pkg_demo/protocols.py')],
        config_path='tooling.toml',
        config_section='scripts.checks.check_compat_imports',
        log_json=False,
    )

    assert exit_code == 0
    assert messages == ['Compat import check skipped: cache hit.']


def test_run_backfills_repo_state_on_fingerprint_cache_hit(tmp_path: Path, monkeypatch) -> None:
    package_dir = tmp_path / 'packages' / 'pkg-demo'
    target = _write(
        package_dir / 'src' / 'pkg_demo' / 'protocols.py',
        'from typing_extensions import Protocol\n',
    )
    _write_pyproject(package_dir, '  "typing-extensions>=4.0",')
    saved = []

    monkeypatch.setenv(module.CACHE_ENV, '1')
    monkeypatch.setattr(module, 'apply_cli_options', lambda *args, **kwargs: None)  # noqa: SLF001
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [package_dir / 'src'])  # noqa: SLF001
    monkeypatch.setattr(module, '_resolve_scan_targets', lambda _root, _paths: [target])  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_compute_repo_state',
        lambda *args, **kwargs: {'head': 'abc', 'dirty': 'def'},
    )  # noqa: SLF001
    monkeypatch.setattr(module, '_compute_fingerprint', lambda *args, **kwargs: 'abc')  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'load_cache_entries',
        lambda *args, **kwargs: {module._cache_key([target]): {'fingerprint': 'abc'}},  # noqa: SLF001
    )
    monkeypatch.setattr(module, 'save_cache_entries', lambda **kwargs: saved.append(kwargs))  # noqa: SLF001
    monkeypatch.setattr(module, 'emit_check_skip', lambda *args, **kwargs: None)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_scan_file',
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError('_scan_file should not run')),
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_find_disallowed_compat_modules',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('_find_disallowed_compat_modules should not run')
        ),
    )  # noqa: SLF001

    exit_code = module.run(
        ctx=None,
        paths=[Path('packages/pkg-demo/src/pkg_demo/protocols.py')],
        config_path='tooling.toml',
        config_section='scripts.checks.check_compat_imports',
        log_json=False,
    )

    assert exit_code == 0
    assert len(saved) == 1
    assert saved[0]['entries'][module._cache_key([target])] == {
        'fingerprint': 'abc',
        'repo_state': {'head': 'abc', 'dirty': 'def'},
    }  # noqa: SLF001


def test_run_only_saves_cache_after_success(tmp_path: Path, monkeypatch) -> None:
    package_dir = tmp_path / 'packages' / 'pkg-demo'
    target = _write(
        package_dir / 'src' / 'pkg_demo' / 'protocols.py',
        'from typing_extensions import Protocol\n',
    )
    _write_pyproject(package_dir, '  "typing-extensions>=4.0",')
    saved = []

    monkeypatch.setenv(module.CACHE_ENV, '1')
    monkeypatch.setattr(module, 'apply_cli_options', lambda *args, **kwargs: None)  # noqa: SLF001
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [package_dir / 'src'])  # noqa: SLF001
    monkeypatch.setattr(module, '_resolve_scan_targets', lambda _root, _paths: [target])  # noqa: SLF001
    monkeypatch.setattr(module, '_compute_fingerprint', lambda *args, **kwargs: 'abc')  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_compute_repo_state',
        lambda *args, **kwargs: {'head': 'abc', 'dirty': 'def'},
    )  # noqa: SLF001
    monkeypatch.setattr(module, 'load_cache_entries', lambda *args, **kwargs: {})  # noqa: SLF001
    monkeypatch.setattr(module, 'save_cache_entries', lambda **kwargs: saved.append(kwargs))  # noqa: SLF001
    monkeypatch.setattr(module, '_find_disallowed_compat_modules', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(module, 'emit_report', lambda *args, **kwargs: None)  # noqa: SLF001
    monkeypatch.setattr(
        module, '_scan_file', lambda *args, **kwargs: ([(1, 'import attrs')], False)
    )  # noqa: SLF001

    exit_code = module.run(
        ctx=None,
        paths=[Path('packages/pkg-demo/src/pkg_demo/protocols.py')],
        config_path='tooling.toml',
        config_section='scripts.checks.check_compat_imports',
        log_json=False,
    )

    assert exit_code == 1
    assert saved == []

    monkeypatch.setattr(module, '_scan_file', lambda *args, **kwargs: ([], False))  # noqa: SLF001

    exit_code = module.run(
        ctx=None,
        paths=[Path('packages/pkg-demo/src/pkg_demo/protocols.py')],
        config_path='tooling.toml',
        config_section='scripts.checks.check_compat_imports',
        log_json=False,
    )

    assert exit_code == 0
    assert len(saved) == 1
    assert saved[0]['entries'][module._cache_key([target])] == {
        'fingerprint': 'abc',
        'repo_state': {'head': 'abc', 'dirty': 'def'},
    }  # noqa: SLF001


def test_compute_fingerprint_tracks_package_pyproject(tmp_path: Path) -> None:
    package_dir = tmp_path / 'packages' / 'pkg-demo'
    target = _write(
        package_dir / 'src' / 'pkg_demo' / 'protocols.py',
        'from typing_extensions import Protocol\n',
    )
    _write_pyproject(package_dir, '  "typing-extensions>=4.0",')
    package_targets = [((package_dir / 'src').resolve(), package_dir.resolve())]

    first = module._compute_fingerprint(tmp_path, [target], package_targets)  # noqa: SLF001

    _write_pyproject(package_dir, '')

    second = module._compute_fingerprint(tmp_path, [target], package_targets)  # noqa: SLF001

    assert first is not None
    assert second is not None
    assert first != second


def test_run_reuses_directory_script_scope_for_all_child_files(
    tmp_path: Path,
    monkeypatch,
) -> None:
    script_dir = tmp_path / 'scripts'
    script_files = [script_dir / 'alpha.py', script_dir / 'beta.py']
    emitted = []
    is_script_calls = []
    scan_calls = []

    monkeypatch.setattr(module, 'apply_cli_options', lambda *args, **kwargs: None)  # noqa: SLF001
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_resolve_scan_targets',
        lambda _root, _paths: [script_dir],
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_iter_scan_targets',
        lambda _target: iter(script_files),
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_is_script_path',
        lambda path, _root: is_script_calls.append(path) or True,
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_scan_file',
        lambda path, *, is_script: scan_calls.append((path, is_script)) or ([], False),
    )  # noqa: SLF001
    monkeypatch.setattr(module, '_find_disallowed_compat_modules', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', emitted.append)

    exit_code = module.run(
        ctx=None,
        paths=None,
        config_path='tooling.toml',
        config_section='scripts.checks.check_compat_imports',
        log_json=False,
    )

    assert exit_code == 0
    assert is_script_calls == [script_dir]
    assert scan_calls == [
        (script_files[0], True),
        (script_files[1], True),
    ]
    assert emitted == ['Compat import check passed.']


def test_default_compat_scan_targets_all_repo_python_except_docs_conf() -> None:
    root = repo_root()
    all_python = {path.resolve() for path in iter_repo_paths_by_suffix(root, suffixes=['.py'])}

    targets = list(module.package_src_paths(root))  # noqa: SLF001
    for extra in module.EXTRA_PATHS:  # noqa: SLF001
        extra_path = root / extra
        if extra_path.exists():
            targets.append(extra_path)

    covered = set()
    for target in targets:
        for path in module._iter_python_files(target):  # noqa: SLF001
            covered.add(path.resolve())

    uncovered = {path.relative_to(root).as_posix() for path in sorted(all_python - covered)}

    assert uncovered == {'docs/conf.py'}
