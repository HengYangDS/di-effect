"""Tests for scripts.checks.check_compat_imports."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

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


def test_scan_file_uses_single_ast_walk_without_inline_scripts(
    tmp_path: Path,
    monkeypatch,
) -> None:
    path = _write(
        tmp_path / 'demo.py',
        'import typing as t\n\nVALUE = t.Protocol\n',
    )
    original_walk = module.ast.walk
    calls = []

    def _recording_walk(node):  # noqa: ANN001
        calls.append(type(node).__name__)
        return original_walk(node)

    monkeypatch.setattr(module.ast, 'walk', _recording_walk)  # noqa: SLF001

    hits, uses_typing_extensions = module._scan_file(path, is_script=False)  # noqa: SLF001

    assert uses_typing_extensions is False
    assert hits == [(3, 'VALUE = t.Protocol')]
    assert len(calls) == 1


def test_package_declares_typing_extensions_dependency(tmp_path: Path) -> None:
    package_dir = tmp_path / 'packages' / 'pkg-demo'
    _write_pyproject(package_dir, '  "typing-extensions>=4.0",')

    assert module._package_declares_dependency(package_dir, 'typing-extensions')  # noqa: SLF001


def test_collect_policy_drift_issues_reports_missing_compat_import_coverage(monkeypatch) -> None:
    monkeypatch.setattr(
        module,
        'COMPAT_CAPABILITY_AUTHORITIES',
        [
            SimpleNamespace(
                name='compat.cache',
                authority_kind='compat',
                canonical_module='di_effect_compat.cache',
                import_policy=SimpleNamespace(
                    disallowed_runtime_modules=(),
                    disallowed_stdlib_module_symbols=(('functools', 'cache'),),
                    disallowed_backports=(),
                    disallowed_stdlib=(),
                    script_toml_modules=(),
                ),
            )
        ],
    )
    monkeypatch.setattr(module, 'DISALLOWED_STDLIB_MODULE_SYMBOLS', ())

    issues = module._collect_policy_drift_issues()  # noqa: SLF001

    assert issues == [
        'compat_import_policy_drift:compat.cache: missing '
        'disallowed_stdlib_module_symbols entry functools:cache'
    ]


def test_collect_policy_drift_issues_reports_missing_same_name_disallowed_module(
    monkeypatch,
) -> None:
    monkeypatch.setattr(
        module,
        'COMPAT_CAPABILITY_AUTHORITIES',
        [
            SimpleNamespace(
                name='stdlib.graphlib',
                authority_kind='stdlib_same_name',
                canonical_module='graphlib',
                import_policy=SimpleNamespace(
                    disallowed_runtime_modules=(),
                    disallowed_stdlib_module_symbols=(),
                    disallowed_backports=(),
                    disallowed_stdlib=(),
                    script_toml_modules=(),
                ),
            )
        ],
    )
    monkeypatch.setattr(module, 'DISALLOWED_MODULES', set())

    issues = module._collect_policy_drift_issues()  # noqa: SLF001

    assert issues == [
        'compat_import_policy_drift:stdlib.graphlib: missing disallowed_modules entry graphlib'
    ]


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

    exit_code = module.main()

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

    exit_code = module.main()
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

    exit_code = module.main()
    report, kwargs = reports[0]

    assert exit_code == 1
    assert kwargs == {'level': 'error'}
    assert 'Import violations' in report
    assert 'conftest.py:1: import attrs' in report.replace('\\', '/')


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

    exit_code = module.main()

    assert exit_code == 0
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
