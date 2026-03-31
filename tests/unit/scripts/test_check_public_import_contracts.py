"""Tests for scripts.checks.check_public_import_contracts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_public_import_contracts as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')
    return path


def _write_module(root: Path, package: str, module_name: str, content: str) -> Path:
    src_root = root / 'packages' / package / 'src'
    module_file = src_root.joinpath(*module_name.split('.')).with_suffix('.py')
    module_file.parent.mkdir(parents=True, exist_ok=True)
    package_parts = module_name.split('.')[:-1]
    for index in range(len(package_parts)):
        package_dir = src_root.joinpath(*package_parts[: index + 1])
        init_file = package_dir / '__init__.py'
        if not init_file.exists():
            init_file.write_text('__all__ = []\n', encoding='utf-8')
    module_file.write_text(content, encoding='utf-8')
    return module_file


def _write_package_init(root: Path, package: str, module_name: str, content: str) -> Path:
    src_root = root / 'packages' / package / 'src'
    init_file = src_root.joinpath(*module_name.split('.'), '__init__.py')
    init_file.parent.mkdir(parents=True, exist_ok=True)
    init_file.write_text(content, encoding='utf-8')
    return init_file


def _deprecated_contract(
    *,
    legacy_module: str = 'di_effect_demo.legacy_utils',
    canonical_module: str = 'di_effect_demo.subject',
    allowed_paths=(),
):
    return module.DeprecatedCompatibilityImport(
        legacy_module=legacy_module,
        canonical_module=canonical_module,
        allowed_paths=tuple(allowed_paths),
    )


# ============================================================================
# Tests
# ============================================================================


def test_scan_markdown_flags_package_root_symbol_forwarding() -> None:
    issues = module._scan_markdown(  # noqa: SLF001
        'README.md',
        '```python\nfrom di_effect_core import Injector\n```\n',
    )

    assert len(issues) == 1
    assert 'README.md:2:' in issues[0]
    assert 'from di_effect_core.injector.core import Injector' in issues[0]


def test_scan_markdown_flags_multiple_package_root_symbol_forwarding() -> None:
    issues = module._scan_markdown(  # noqa: SLF001
        'README.md',
        '```python\nfrom di_effect_data import StepSpec, pipeline\n```\n',
    )

    assert len(issues) == 2
    assert all('README.md:2:' in issue for issue in issues)
    assert any(
        'from di_effect_data.pipeline.spec.core import StepSpec' in issue for issue in issues
    )
    assert any('from di_effect_data.pipeline.steps import pipeline' in issue for issue in issues)


def test_scan_markdown_flags_nested_exception_namespace_forwarding() -> None:
    issues = module._scan_markdown(  # noqa: SLF001
        'README.md',
        '```python\nfrom di_effect_core.exceptions import DependencyCycleError\n```\n',
    )

    assert len(issues) == 1
    assert 'README.md:2:' in issues[0]
    assert 'from di_effect_core.exceptions.cycle import DependencyCycleError' in issues[0]


def test_scan_markdown_flags_top_level_package_child_module_imports() -> None:
    issues = module._scan_markdown(  # noqa: SLF001
        'README.md',
        '\n'.join(
            [
                '```python',
                'from di_effect_core import constants',
                'from di_effect_core.markers import kinds',
                '```',
                '',
            ]
        ),
    )

    assert len(issues) == 2
    assert 'README.md:2:' in issues[0]
    assert 'import di_effect_core.constants as constants' in issues[0]
    assert 'README.md:3:' in issues[1]
    assert 'import di_effect_core.markers.kinds as kinds' in issues[1]


def test_scan_markdown_flags_top_level_package_child_module_imports_with_alias(
    tmp_path: Path,
) -> None:
    _write_module(
        tmp_path,
        'di-effect-demo',
        'di_effect_demo.adapters',
        '__all__ = []\n',
    )

    issues = module._scan_markdown(  # noqa: SLF001
        'README.md',
        '```python\nfrom di_effect_demo import adapters as adapters_module\n```\n',
        tmp_path,
    )

    assert len(issues) == 1
    assert 'README.md:2:' in issues[0]
    assert 'import di_effect_demo.adapters as adapters_module' in issues[0]


def test_scan_markdown_allows_negative_example_context() -> None:
    issues = module._scan_markdown(  # noqa: SLF001
        'README.md',
        '\n'.join(
            [
                '```python',
                '# wrong: package root does not forward Injector',
                'from di_effect_core import Injector',
                '```',
                '',
            ]
        ),
    )

    assert issues == []


def test_scan_markdown_flags_deprecated_from_import_module(monkeypatch) -> None:
    monkeypatch.setattr(
        module,
        'DEPRECATED_COMPATIBILITY_IMPORTS',
        {'di_effect_demo.legacy_utils': _deprecated_contract()},
    )

    issues = module._scan_markdown(  # noqa: SLF001
        'README.md',
        '```python\nfrom di_effect_demo.legacy_utils import parse_row\n```\n',
    )

    assert issues == [
        'README.md:2: deprecated compatibility import `di_effect_demo.legacy_utils` must use `from di_effect_demo.subject import parse_row`'
    ]


def test_scan_markdown_flags_deprecated_import_module(monkeypatch) -> None:
    monkeypatch.setattr(
        module,
        'DEPRECATED_COMPATIBILITY_IMPORTS',
        {'di_effect_demo.legacy_utils': _deprecated_contract()},
    )

    issues = module._scan_markdown(  # noqa: SLF001
        'README.md',
        '```python\nimport di_effect_demo.legacy_utils as legacy_utils\n```\n',
    )

    assert issues == [
        'README.md:2: deprecated compatibility import `di_effect_demo.legacy_utils` must use `import di_effect_demo.subject as legacy_utils`'
    ]


def test_collect_issues_flags_dynamic_deprecated_import(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(
        module,
        'DEPRECATED_COMPATIBILITY_IMPORTS',
        {'di_effect_demo.legacy_utils': _deprecated_contract()},
    )
    source = _write(
        tmp_path / 'demo.py',
        "legacy_utils = importlib.import_module('di_effect_demo.legacy_utils')\n",
    )

    issues = module._collect_issues(tmp_path, [source.as_posix()])  # noqa: SLF001

    assert issues == [
        "demo.py:1: deprecated compatibility import `di_effect_demo.legacy_utils` must use `importlib.import_module('di_effect_demo.subject')`"
    ]


def test_collect_issues_allows_allowlisted_dynamic_deprecated_import(
    monkeypatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        module,
        'DEPRECATED_COMPATIBILITY_IMPORTS',
        {
            'di_effect_demo.legacy_utils': _deprecated_contract(allowed_paths=('demo.py',)),
        },
    )
    source = _write(
        tmp_path / 'demo.py',
        "legacy_utils = importlib.import_module('di_effect_demo.legacy_utils')\n",
    )

    issues = module._collect_issues(tmp_path, [source.as_posix()])  # noqa: SLF001

    assert issues == []


def test_collect_issues_flags_stale_allowlisted_deprecated_import_path(
    monkeypatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        module,
        'DEPRECATED_COMPATIBILITY_IMPORTS',
        {
            'di_effect_demo.legacy_utils': _deprecated_contract(
                allowed_paths=('tests/test_demo.py',)
            ),
        },
    )
    _write(
        tmp_path / 'tests' / 'test_demo.py',
        'from di_effect_demo.subject import parse_row\n',
    )

    issues = module._collect_issues(tmp_path, None)  # noqa: SLF001

    assert issues == [
        'tests/test_demo.py: allowlisted deprecated import path no longer imports `di_effect_demo.legacy_utils`; remove it from semantic identifier review allowlist'
    ]


def test_collect_issues_scans_python_files_when_explicitly_targeted(tmp_path: Path) -> None:
    source = _write(
        tmp_path / 'demo.py',
        'from di_effect_core.result import Result\n',
    )

    issues = module._collect_issues(tmp_path, [source.as_posix()])  # noqa: SLF001

    assert len(issues) == 1
    assert 'demo.py:1:' in issues[0]
    assert 'from di_effect_core.result.base import Result' in issues[0]


def test_collect_issues_flags_python_package_root_child_module_imports(tmp_path: Path) -> None:
    _write_module(
        tmp_path,
        'di-effect-demo',
        'di_effect_demo.constants',
        '__all__ = []\n',
    )
    source = _write(
        tmp_path / 'demo.py',
        'from di_effect_demo import constants\n',
    )

    issues = module._collect_issues(tmp_path, [source.as_posix()])  # noqa: SLF001

    assert len(issues) == 1
    assert 'demo.py:1:' in issues[0]
    assert 'import di_effect_demo.constants as constants' in issues[0]


def test_collect_issues_flags_docstring_only_boundary_subpackage_child_module_imports(
    tmp_path: Path,
) -> None:
    _write_package_init(
        tmp_path,
        'di-effect-demo',
        'di_effect_demo.boundary',
        '"""Boundary-only subpackage."""\n',
    )
    _write_module(
        tmp_path,
        'di-effect-demo',
        'di_effect_demo.boundary.adapters',
        '__all__ = []\n',
    )
    source = _write(
        tmp_path / 'demo.py',
        'from di_effect_demo.boundary import adapters as boundary_adapters\n',
    )

    issues = module._collect_issues(tmp_path, [source.as_posix()])  # noqa: SLF001

    assert len(issues) == 1
    assert 'demo.py:1:' in issues[0]
    assert 'import di_effect_demo.boundary.adapters as boundary_adapters' in issues[0]


def test_collect_issues_allows_exempt_boundary_subpackage(tmp_path: Path, monkeypatch) -> None:
    init_path = _write_package_init(
        tmp_path,
        'di-effect-demo',
        'di_effect_demo.facade',
        '"""Approved facade subpackage."""\n',
    )
    _write_module(
        tmp_path,
        'di-effect-demo',
        'di_effect_demo.facade.adapters',
        '__all__ = []\n',
    )
    source = _write(
        tmp_path / 'demo.py',
        'from di_effect_demo.facade import adapters as facade_adapters\n',
    )
    rel_init = init_path.relative_to(tmp_path).as_posix()
    monkeypatch.setattr(
        module,
        'is_package_init_boundary_exempt',
        lambda rel_path: rel_path == rel_init,
    )

    issues = module._collect_issues(tmp_path, [source.as_posix()])  # noqa: SLF001

    assert issues == []


def test_main_reports_contract_violations(tmp_path: Path, monkeypatch) -> None:
    _write(
        tmp_path / 'README.md',
        '```python\nfrom di_effect_core import Injector\n```\n',
    )
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main(['README.md'])

    assert exit_code == 1
    assert len(reports) == 1
    rendered, kwargs = reports[0]
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Public import contract'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']
    assert 'README.md:2:' in rendered
    assert 'use canonical concrete-module imports' in rendered.lower()


def test_main_emits_failure_report_for_contract_violations(monkeypatch, tmp_path: Path) -> None:
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda _root, _paths: ['README.md:2: public symbol `Injector` must use canonical import'],
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main(['README.md'])

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Public import contract',
        issues=['README.md:2: public symbol `Injector` must use canonical import'],
        hint='use canonical concrete-module imports; do not add package-root alias surfaces',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Public import contract'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_main_emits_success_when_contracts_are_clean(monkeypatch, tmp_path: Path) -> None:
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_collect_issues', lambda _root, _paths: [])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main(['README.md'])

    assert exit_code == 0
    assert messages == ['Public import contract passed.']
