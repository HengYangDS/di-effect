"""Tests for backup/residual artifact cleanup gates."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.process.control_plane_env as control_plane_env
import di_effect_tooling.repo.policy.checks.cli.artifacts.backup_residue as module
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


@pytest.fixture(autouse=True)
def _clear_policy_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv('DI_EFFECT_POLICY_MODE', raising=False)


def test_collect_root_issues_cleans_disposable_var_runtime_residue(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Runtime residue gate removes disposable var roots while preserving live state."""
    (tmp_path / 'packages' / 'demo' / '__pycache__').mkdir(parents=True)
    (tmp_path / 'var' / 'benchmarks').mkdir(parents=True)
    (tmp_path / 'var' / 'cache' / 'pytest_cache').mkdir(parents=True)
    (tmp_path / 'var' / 'cache' / 'pytest_cache' / 'nodeids').write_text('', encoding='utf-8')
    (tmp_path / 'var' / 'reports' / 'tests').mkdir(parents=True)
    (tmp_path / 'var' / 'reports' / 'tests' / '.coverage').write_text('', encoding='utf-8')
    (tmp_path / 'var' / 'tmp' / 'pytest').mkdir(parents=True)
    (tmp_path / 'var' / 'tmp' / 'pytest' / 'state.json').write_text('{}', encoding='utf-8')
    (tmp_path / 'var' / 'system').mkdir(parents=True)
    (tmp_path / 'var' / 'tools' / 'control_plane').mkdir(parents=True)
    (tmp_path / 'var' / 'venvs' / 'mcp').mkdir(parents=True)

    monkeypatch.setattr(module, '_tracked_paths', lambda _root: [])  # noqa: SLF001

    assert module._collect_root_issues(tmp_path) == []  # noqa: SLF001
    assert not (tmp_path / 'packages' / 'demo' / '__pycache__').exists()
    assert not (tmp_path / 'var' / 'benchmarks').exists()
    assert not (tmp_path / 'var' / 'cache').exists()
    assert not (tmp_path / 'var' / 'reports').exists()
    assert not (tmp_path / 'var' / 'tmp').exists()
    assert (tmp_path / 'var' / 'system').is_dir()
    assert (tmp_path / 'var' / 'tools' / 'control_plane').is_dir()
    assert (tmp_path / 'var' / 'venvs' / 'mcp').is_dir()


def test_collect_root_issues_preserves_active_pytest_tmp_root(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Runtime residue cleanup must not remove active pytest basetemp roots."""
    (tmp_path / 'var' / 'cache' / 'pytest_cache').mkdir(parents=True)
    (tmp_path / 'var' / 'reports' / 'tests').mkdir(parents=True)
    (tmp_path / 'var' / 'tmp' / 'scratch').mkdir(parents=True)
    (tmp_path / 'var' / 'tmp' / 'scratch' / 'log.txt').write_text('', encoding='utf-8')
    active_run = tmp_path / 'var' / 'tmp' / 'pytest' / 'run-active'
    active_run.mkdir(parents=True)
    (active_run / 'worker.tmp').write_text('', encoding='utf-8')

    monkeypatch.setattr(module, '_tracked_paths', lambda _root: [])  # noqa: SLF001

    assert module._collect_root_issues(tmp_path) == []  # noqa: SLF001
    assert not (tmp_path / 'var' / 'cache').exists()
    assert not (tmp_path / 'var' / 'reports').exists()
    assert not (tmp_path / 'var' / 'tmp' / 'scratch').exists()
    assert (active_run / 'worker.tmp').is_file()


def test_collect_root_issues_preserves_active_test_report_dir(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Runtime cleanup must not remove the active test report and basetemp tree."""
    report_dir = tmp_path / 'var' / 'reports' / 'tests'
    basetemp = report_dir / 'pytest-temp' / 'runner' / 'run-active'
    basetemp.mkdir(parents=True)
    (basetemp / 'worker.tmp').write_text('', encoding='utf-8')
    (report_dir / '.coverage').write_text('', encoding='utf-8')
    (tmp_path / 'var' / 'reports' / 'quality').mkdir(parents=True)
    (tmp_path / 'var' / 'reports' / 'quality' / 'report.json').write_text('{}', encoding='utf-8')
    (tmp_path / 'var' / 'cache' / 'pytest_cache').mkdir(parents=True)

    monkeypatch.setenv('DI_EFFECT_TEST_REPORT_DIR', str(report_dir))
    monkeypatch.setattr(module, '_tracked_paths', lambda _root: [])  # noqa: SLF001

    assert module._collect_root_issues(tmp_path) == []  # noqa: SLF001
    assert (basetemp / 'worker.tmp').is_file()
    assert (report_dir / '.coverage').is_file()
    assert not (tmp_path / 'var' / 'reports' / 'quality').exists()
    assert not (tmp_path / 'var' / 'cache').exists()


def test_collect_root_issues_preserves_policy_runtime_cache_and_reports(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Policy runs must not discard caches needed by later gates in the same run."""
    cache_file = tmp_path / 'var' / 'cache' / 'quality' / 'mypy.json'
    cache_file.parent.mkdir(parents=True)
    cache_file.write_text('{}', encoding='utf-8')
    report_file = tmp_path / 'var' / 'reports' / 'quality' / 'policy-step-timings.jsonl'
    report_file.parent.mkdir(parents=True)
    report_file.write_text('{}\n', encoding='utf-8')
    tmp_file = tmp_path / 'var' / 'tmp' / 'scratch' / 'state.json'
    tmp_file.parent.mkdir(parents=True)
    tmp_file.write_text('{}', encoding='utf-8')

    monkeypatch.setenv('DI_EFFECT_POLICY_MODE', 'full')
    monkeypatch.setattr(module, '_tracked_paths', lambda _root: [])  # noqa: SLF001

    assert module._collect_root_issues(tmp_path) == []  # noqa: SLF001
    assert cache_file.is_file()
    assert report_file.is_file()
    assert not tmp_file.exists()


def test_collect_root_issues_preserves_bound_governance_facts_manifest(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Runtime cleanup must not remove the active governance-facts control plane."""
    manifest = tmp_path / 'var' / 'cache' / 'policy' / 'governance_facts' / 'scope.json'
    manifest.parent.mkdir(parents=True)
    manifest.write_text('{"schema_version":1,"paths":[]}', encoding='utf-8')
    other_cache = tmp_path / 'var' / 'cache' / 'pytest_cache'
    other_cache.mkdir(parents=True)
    (other_cache / 'nodeids').write_text('', encoding='utf-8')

    monkeypatch.setenv(
        control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV,
        'var/cache/policy/governance_facts/scope.json',
    )
    monkeypatch.setattr(module, '_tracked_paths', lambda _root: [])  # noqa: SLF001

    assert module._collect_root_issues(tmp_path) == []  # noqa: SLF001
    assert manifest.is_file()
    assert not other_cache.exists()


def test_collect_root_issues_preserves_bound_policy_scoped_targets(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Runtime cleanup must not remove active policy scoped-target files."""
    targets_file = (
        tmp_path / 'var' / 'cache' / 'policy' / 'scoped_targets' / 'docstring_coverage.txt'
    )
    targets_file.parent.mkdir(parents=True)
    targets_file.write_text('packages/demo/src/demo.py\n', encoding='utf-8')
    other_cache = tmp_path / 'var' / 'cache' / 'pytest_cache'
    other_cache.mkdir(parents=True)
    (other_cache / 'nodeids').write_text('', encoding='utf-8')

    monkeypatch.setenv(
        control_plane_env.POLICY_SCOPED_TARGETS_ENV,
        control_plane_env.encode_policy_scoped_target_paths(
            ['var/cache/policy/scoped_targets/docstring_coverage.txt']
        ),
    )
    monkeypatch.setattr(module, '_tracked_paths', lambda _root: [])  # noqa: SLF001

    assert module._collect_root_issues(tmp_path) == []  # noqa: SLF001
    assert targets_file.is_file()
    assert not other_cache.exists()


def test_collect_root_issues_reports_git_stash_residue(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(module, '_tracked_paths', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_git_stash_residue',
        lambda _root: ['stash@{0}: On dev: tmp-dev-governance-artifact-drift'],
    )

    assert module._collect_root_issues(tmp_path) == [  # noqa: SLF001
        'git stash residue detected: stash@{0}: On dev: tmp-dev-governance-artifact-drift'
    ]


def test_main_cleans_disposable_var_residue_created_during_check(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Normal check invocations close the loop on runtime residue they create."""

    def _run_check(argv: object) -> int:
        assert argv == ()
        (tmp_path / 'var' / 'cache' / 'pycache').mkdir(parents=True)
        (tmp_path / 'var' / 'cache' / 'pycache' / 'module.pyc').write_bytes(b'')
        (tmp_path / 'var' / 'reports' / 'quality').mkdir(parents=True)
        (tmp_path / 'var' / 'reports' / 'quality' / 'report.json').write_text(
            '{}', encoding='utf-8'
        )
        return 0

    monkeypatch.setattr(module, '_CHECK', TestNamespace(run=_run_check))
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    assert module.main(()) == 0
    assert not (tmp_path / 'var' / 'cache').exists()
    assert not (tmp_path / 'var' / 'reports').exists()


def test_main_help_does_not_cleanup_existing_var_state(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Help-mode should remain non-mutating."""
    (tmp_path / 'var' / 'cache').mkdir(parents=True)

    monkeypatch.setattr(module, '_CHECK', TestNamespace(run=lambda argv: 0))
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    assert module.main(('--help',)) == 0
    assert (tmp_path / 'var' / 'cache').is_dir()
