"""Tests for the package-owned root-pyproject contract CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Optional

import pytest

import di_effect_tooling.repo.policy.checks.cli.layout.checks as module
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from tests._toml import write_toml_text_file
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import assert_failure_report
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_lines
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_reports
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import patch_declared_check

# ============================================================================
# Private Helpers
# ============================================================================


def _write_root_pyproject(
    tmp_path: Path,
    tool_uv: object,
    *,
    version: str = '0.1.0',
    canonical_version: Optional[str] = None,
) -> None:
    """Write one root pyproject with the provided ``[tool.uv]`` payload."""
    payload = {'project': {'name': 'demo', 'version': version}}
    if tool_uv is not None:
        payload['tool'] = {'uv': tool_uv}
    write_toml_mapping(tmp_path / 'pyproject.toml', payload)
    (tmp_path / '.config' / 'tooling' / 'repo').mkdir(parents=True, exist_ok=True)
    write_toml_mapping(
        tmp_path / '.config' / 'tooling' / 'repo' / 'package_metadata.toml',
        {
            'defaults': {'canonical_package': 'di-effect-core'},
            'package': [
                {
                    'name': 'di-effect-core',
                    'track': 'shared',
                    'role': 'kernel',
                    'disposition': 'keep',
                    'reason': 'test',
                }
            ],
        },
    )
    (tmp_path / 'packages' / 'di-effect-core').mkdir(parents=True, exist_ok=True)
    write_toml_mapping(
        tmp_path / 'packages' / 'di-effect-core' / 'pyproject.toml',
        {
            'project': {
                'name': 'di-effect-core',
                'version': canonical_version if canonical_version is not None else version,
            }
        },
    )


def _patch_repo_root(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Point the declarative CLI check at one temporary repo root."""
    patch_declared_check(
        monkeypatch,
        module,
        'ROOT_PYPROJECT_CHECK',
        entrypoint_attr='root_pyproject_main',
        resolve_root=lambda: tmp_path,
    )


def _report_module() -> object:
    return SimpleNamespace(main=module.ROOT_PYPROJECT_CHECK)


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_reports_missing_tool_uv_table(tmp_path: Path) -> None:
    _write_root_pyproject(tmp_path, None)

    issues = module.collect_root_pyproject_contract_issues(tmp_path)

    assert issues == ['missing [tool.uv] table']


def test_collect_issues_reports_non_false_uv_flags(tmp_path: Path) -> None:
    _write_root_pyproject(tmp_path, {'package': True})

    issues = module.collect_root_pyproject_contract_issues(tmp_path)

    assert issues == [
        'tool.uv.package: expected false, got True',
        'tool.uv.managed: expected false, got None',
    ]


def test_collect_issues_reports_root_version_mirror_drift(tmp_path: Path) -> None:
    _write_root_pyproject(
        tmp_path, {'package': False, 'managed': False}, version='0.1.0', canonical_version='0.2.0'
    )

    issues = module.collect_root_pyproject_contract_issues(tmp_path)

    assert issues == [
        "project.version: expected canonical package version '0.2.0', got '0.1.0'",
    ]


def test_main_emits_failure_report_for_root_pyproject_contract_drift(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    _write_root_pyproject(tmp_path, {'package': False, 'managed': True})

    _patch_repo_root(monkeypatch, tmp_path)

    exit_code = module.root_pyproject_main([])

    assert exit_code == 1
    assert_failure_report(
        reports,
        _report_module(),
        [
            'tool.uv.managed: expected false, got True',
        ],
    )


def test_main_emits_error_when_root_pyproject_is_invalid(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)
    write_toml_text_file(tmp_path / 'pyproject.toml', '[tool.uv\n')

    _patch_repo_root(monkeypatch, tmp_path)

    exit_code = module.root_pyproject_main([])

    assert exit_code == 2
    assert len(messages) == 1
    assert messages[0].startswith('Root pyproject contract error: pyproject.toml: ')


def test_main_emits_success_when_root_pyproject_contract_holds(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_lines(monkeypatch)
    _write_root_pyproject(tmp_path, {'package': False, 'managed': False})

    _patch_repo_root(monkeypatch, tmp_path)

    exit_code = module.root_pyproject_main([])

    assert exit_code == 0
    assert messages == [
        'Root pyproject contract passed: root pyproject keeps uv project mode disabled and mirrors canonical package version.'
    ]
