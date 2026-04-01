"""Tests for scripts.maintenance.audit_process_lifecycle."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.maintenance import audit_process_lifecycle as audit

# ============================================================================
# Tests
# ============================================================================


def test_scan_line_marks_unmanaged_detached_spawn_high():
    rows = audit._scan_line(  # noqa: SLF001
        rel_path='scripts/demo_background.py',
        line_no=12,
        line='flags = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP',
        managed=False,
    )
    assert rows
    assert rows[0]['signal'] == 'detached_spawn'
    assert rows[0]['severity'] == 'high'


def test_scan_line_marks_managed_detached_spawn_info():
    rows = audit._scan_line(  # noqa: SLF001
        rel_path='scripts/maintenance/manage_temporal_schedules.py',
        line_no=88,
        line='kwargs["creationflags"] = DETACHED_PROCESS',
        managed=True,
    )
    assert rows
    assert rows[0]['signal'] == 'detached_spawn'
    assert rows[0]['severity'] == 'info'


def test_scan_line_downgrades_detached_spawn_for_tests_scope():
    rows = audit._scan_line(  # noqa: SLF001
        rel_path='tests/unit/scripts/test_audit_process_lifecycle.py',
        line_no=20,
        line='line = "DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP"',
        managed=False,
    )
    assert rows
    assert rows[0]['signal'] == 'detached_spawn'
    assert rows[0]['severity'] == 'medium'


def test_run_strict_fails_when_unmanaged_high(monkeypatch, tmp_path):
    monkeypatch.setattr(audit, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        audit,
        '_scan_repo',
        lambda **_kwargs: [
            {
                'path': 'scripts/demo_background.py',
                'line': 5,
                'signal': 'detached_spawn',
                'severity': 'high',
                'managed': False,
                'description': 'Detached/background spawn primitive detected.',
                'recommendation': 'Introduce explicit lifecycle manager (start/stop/status) with lock + heartbeat.',
            }
        ],
    )
    args = SimpleNamespace(
        paths=None,
        output_json_path='var/artifacts/autonomy/process_lifecycle_audit.json',
        output_markdown_path='var/artifacts/autonomy/process_lifecycle_audit.md',
        include_tests=False,
        strict=True,
    )
    code = audit._run(args)  # noqa: SLF001
    assert code == 1


def test_defaults_include_tests_for_full_framework_scope():
    assert audit._DEFAULTS.include_tests is True  # noqa: SLF001


def test_scan_repo_respects_explicit_paths(tmp_path):
    script_path = tmp_path / 'scripts' / 'demo_background.py'
    package_path = tmp_path / 'packages' / 'demo.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    package_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text('flags = DETACHED_PROCESS\n', encoding='utf-8')
    package_path.write_text('flags = DETACHED_PROCESS\n', encoding='utf-8')

    findings = audit._scan_repo(  # noqa: SLF001
        root=tmp_path,
        include_tests=True,
        paths=[Path('scripts/demo_background.py')],
    )

    assert findings
    assert {row['path'] for row in findings} == {'scripts/demo_background.py'}
