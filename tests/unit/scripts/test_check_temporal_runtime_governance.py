"""Tests for scripts.checks.check_temporal_runtime_governance."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_temporal_runtime_governance as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    """Write UTF-8 test fixture content."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_check_forbidden_files_detects_legacy_residue(tmp_path: Path):
    _write(tmp_path / 'scripts' / 'maintenance' / 'manage_local_scheduler.py', 'x = 1\n')
    issues = module._check_forbidden_files(tmp_path)  # noqa: SLF001
    assert 'forbidden_file_present: scripts/maintenance/manage_local_scheduler.py' in issues


def test_check_forbidden_tokens_flags_non_allowlisted_token(tmp_path: Path):
    _write(
        tmp_path / 'scripts' / 'maintenance' / 'sample.py',
        'legacy = "run_local_scheduler"\n',
    )
    issues = module._check_forbidden_tokens(tmp_path)  # noqa: SLF001
    assert 'forbidden_token:run_local_scheduler:scripts/maintenance/sample.py' in issues


def test_check_forbidden_tokens_skips_checker_sources(tmp_path: Path):
    _write(
        tmp_path / 'scripts' / 'checks' / 'check_temporal_runtime_governance.py',
        'legacy = "run_local_scheduler"\n',
    )
    _write(
        tmp_path / 'tests' / 'unit' / 'scripts' / 'test_check_temporal_runtime_governance.py',
        'legacy = "run_local_scheduler"\n',
    )
    issues = module._check_forbidden_tokens(tmp_path)  # noqa: SLF001
    assert issues == []


def test_check_autonomy_compose_healthcheck_enforces_temporal_doctor(tmp_path: Path):
    _write(
        tmp_path / 'tools' / 'autonomy' / 'docker-compose.autonomy-dev.yml',
        'healthcheck: scripts.maintenance.manage_local_scheduler\n',
    )
    issues = module._check_autonomy_compose_healthcheck(tmp_path)  # noqa: SLF001
    assert 'runtime_healthcheck_not_temporal_doctor' in issues
    assert 'runtime_healthcheck_references_legacy_scheduler_manager' in issues


def test_check_dependencies_flags_apscheduler_token(tmp_path: Path):
    _write(
        tmp_path / 'packages' / 'di-effect-tooling' / 'pyproject.toml',
        '[project]\nname = "di-effect-tooling"\n',
    )
    _write(
        tmp_path / '.config' / 'requirements' / 'requirements-dev.txt',
        'apscheduler==3.10.0\n',
    )
    _write(
        tmp_path / '.config' / 'requirements' / 'requirements-dev.lock',
        '# lock\n',
    )
    issues = module._check_dependencies(tmp_path)  # noqa: SLF001
    assert (
        'forbidden_dependency_token:apscheduler:.config/requirements/requirements-dev.txt' in issues
    )


def test_collect_issues_passes_for_temporal_only_layout(tmp_path: Path):
    _write(
        tmp_path / 'tools' / 'autonomy' / 'docker-compose.autonomy-dev.yml',
        'healthcheck: scripts.maintenance.manage_temporal_schedules doctor\n',
    )
    _write(
        tmp_path / 'packages' / 'di-effect-tooling' / 'pyproject.toml',
        '[project]\nname = "di-effect-tooling"\n',
    )
    _write(
        tmp_path / '.config' / 'requirements' / 'requirements-dev.txt',
        '# requirements\n',
    )
    _write(
        tmp_path / '.config' / 'requirements' / 'requirements-dev.lock',
        '# lock\n',
    )
    _write(tmp_path / 'scripts' / 'maintenance' / 'manage_autonomy_runtime.py', 'x = 1\n')
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert issues == []
