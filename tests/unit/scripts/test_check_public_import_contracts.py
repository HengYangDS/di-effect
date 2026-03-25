"""Tests for scripts.checks.check_public_import_contracts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_public_import_contracts as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')
    return path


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


def test_scan_markdown_allows_non_forwarded_module_imports() -> None:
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

    assert issues == []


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


def test_collect_issues_scans_python_files_when_explicitly_targeted(tmp_path: Path) -> None:
    source = _write(
        tmp_path / 'demo.py',
        'from di_effect_core.result import Result\n',
    )

    issues = module._collect_issues(tmp_path, [source.as_posix()])  # noqa: SLF001

    assert len(issues) == 1
    assert 'demo.py:1:' in issues[0]
    assert 'from di_effect_core.result.base import Result' in issues[0]


def test_main_reports_contract_violations(tmp_path: Path, monkeypatch) -> None:
    _write(
        tmp_path / 'README.md',
        '```python\nfrom di_effect_core import Injector\n```\n',
    )
    emitted = []

    def emit_line(*values, **kwargs):
        emitted.append(' '.join(str(value) for value in values))

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, 'emit_line', emit_line)  # noqa: SLF001

    exit_code = module.main(['README.md'])

    assert exit_code == 1
    assert 'Public import contract violations detected:' in emitted[0]
    assert any('README.md:2:' in line for line in emitted)
    assert (
        emitted[-1]
        == 'Use canonical concrete-module imports; do not add package-root alias surfaces.'
    )
