"""Tests for the portability import CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.reporting.output as output_module
import di_effect_tooling.repo.policy.checks.cli.imports.portability as module
import di_effect_tooling.repo.python_portability.imports.report as report_module
import di_effect_tooling.repo.python_portability.imports.runtime as runtime_module
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_lines
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_reports

# ============================================================================
# Test Data
# ============================================================================

CHECK_ENTRYPOINT = Path('packages/di-effect-tooling/src/di_effect_tooling/repo/commands/check.py')
SAFE_TARGET = Path('packages/pkg-demo/src/pkg_demo/safe.py')
BAD_TARGET = Path('packages/pkg-demo/src/pkg_demo/bad.py')

# ============================================================================
# Tests
# ============================================================================


def test_run_emits_cache_skip(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_entrypoint_script_path', lambda: tmp_path / CHECK_ENTRYPOINT)
    monkeypatch.setattr(
        module,
        'collect_portability_import_check_result',
        lambda root, paths, *, script_path: runtime_module.PortabilityImportCheckResult(  # noqa: ARG005
            violations=(),
            disallowed_portability_module_paths=(),
            dependency_violations=(),
            targets=(tmp_path / SAFE_TARGET,),
            cache_hit=True,
            cache_path=tmp_path / 'cache.json',
            cache_entries={'portability_imports': {'fingerprint': 'abc'}},
            fingerprint='abc',
        ),
    )

    exit_code = module._run_portability_import_check(TestNamespace(paths=None))  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Portability import check skipped: cache hit.']


def test_run_emits_failure_report(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    reports = capture_reports(monkeypatch)
    violation = (tmp_path / BAD_TARGET, 1, 'import attrs')
    dependency = tmp_path / 'packages' / 'pkg-demo' / 'pyproject.toml'

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_entrypoint_script_path', lambda: tmp_path / CHECK_ENTRYPOINT)
    monkeypatch.setattr(
        module,
        'collect_portability_import_check_result',
        lambda root, paths, *, script_path: runtime_module.PortabilityImportCheckResult(  # noqa: ARG005
            violations=(violation,),
            disallowed_portability_module_paths=(),
            dependency_violations=(dependency,),
            targets=(tmp_path / BAD_TARGET,),
        ),
    )
    exit_code = module._run_portability_import_check(TestNamespace(paths=None))  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            report_module.render_failure_report(
                tmp_path,
                violations=(violation,),
                disallowed_portability_module_paths=(),
                dependency_violations=(dependency,),
            ),
            {
                'level': 'error',
                'report_type': 'portability_imports',
                'report_title': report_module.CHECK_TITLE,
                'report_sections': report_module.build_failure_report_sections(
                    tmp_path,
                    violations=(violation,),
                    disallowed_portability_module_paths=(),
                    dependency_violations=(dependency,),
                ),
            },
        )
    ]


def test_run_emits_success_and_persists_clean_result(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)
    persisted = []
    result = runtime_module.PortabilityImportCheckResult(
        violations=(),
        disallowed_portability_module_paths=(),
        dependency_violations=(),
        targets=(tmp_path / SAFE_TARGET,),
        cache_path=tmp_path / 'cache.json',
        cache_entries={},
        fingerprint='abc',
    )

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_entrypoint_script_path', lambda: tmp_path / CHECK_ENTRYPOINT)
    monkeypatch.setattr(
        module,
        'collect_portability_import_check_result',
        lambda root, paths, *, script_path: result,  # noqa: ARG005
    )
    monkeypatch.setattr(module, 'persist_portability_import_check_result', persisted.append)

    exit_code = module._run_portability_import_check(TestNamespace(paths=None))  # noqa: SLF001

    assert exit_code == 0
    assert persisted == [result]
    assert messages == ['Portability import check passed.']
