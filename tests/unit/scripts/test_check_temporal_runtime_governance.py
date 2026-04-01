"""Tests for scripts.checks.check_temporal_runtime_governance."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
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


def test_check_forbidden_tokens_scopes_to_requested_paths(tmp_path: Path):
    _write(
        tmp_path / 'scripts' / 'maintenance' / 'bad.py',
        'legacy = "run_local_scheduler"\n',
    )
    _write(
        tmp_path / 'scripts' / 'maintenance' / 'safe.py',
        'value = "clean"\n',
    )

    issues = module._check_forbidden_tokens(  # noqa: SLF001
        tmp_path,
        [Path('scripts/maintenance/safe.py')],
    )

    assert issues == []


def test_main_emits_failure_report_when_runtime_governance_issues_are_found(
    monkeypatch, tmp_path: Path
):
    reports = []
    issues = ['forbidden_token:run_local_scheduler:scripts/maintenance/sample.py']

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_issues', lambda root, paths=None: issues)
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Temporal runtime governance',
        issues=issues,
        hint='keep Temporal-only runtime surfaces and block legacy local-scheduler residue',
    )
    assert kwargs['level'] == 'error'


def test_main_emits_success_when_runtime_governance_is_clean(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_issues', lambda root, paths=None: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Temporal runtime governance passed.']


def test_main_passes_requested_paths_to_issue_collection(monkeypatch, tmp_path: Path):
    captured = {}
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_collect(root, paths=None):  # noqa: ANN001
        captured['root'] = root
        captured['paths'] = list(paths or [])
        return []

    monkeypatch.setattr(module, '_collect_issues', _fake_collect)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main(['scripts/maintenance/safe.py'])

    assert exit_code == 0
    assert captured['root'] == tmp_path
    assert captured['paths'] == [Path('scripts/maintenance/safe.py')]
    assert messages == ['Temporal runtime governance passed.']
