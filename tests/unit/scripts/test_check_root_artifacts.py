"""Tests for scripts.checks.check_root_artifacts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_root_artifacts

# ============================================================================
# Tests
# ============================================================================


def test_collect_root_artifacts_flags_root_sqlite_and_placeholder_names(tmp_path: Path):
    (tmp_path / 'cache.db').write_text('', encoding='utf-8')
    (tmp_path / '${MEMORY_DB_PATH}-wal').write_text('', encoding='utf-8')
    offenders = check_root_artifacts._collect_root_artifacts(tmp_path)  # noqa: SLF001
    offender_names = sorted(path.name for path in offenders)
    assert 'cache.db' in offender_names
    assert '${MEMORY_DB_PATH}-wal' in offender_names


def test_collect_root_artifacts_ignores_nested_sqlite_files(tmp_path: Path):
    nested = tmp_path / 'var' / 'tools' / 'mcp' / 'memory'
    nested.mkdir(parents=True)
    (nested / 'memory.db').write_text('', encoding='utf-8')
    offenders = check_root_artifacts._collect_root_artifacts(tmp_path)  # noqa: SLF001
    assert offenders == []


def test_collect_root_artifacts_flags_preserve_first_ide_shelf(tmp_path: Path):
    shelf_dir = tmp_path / '.idea' / 'shelf'
    shelf_dir.mkdir(parents=True)
    offenders = check_root_artifacts._collect_root_artifacts(tmp_path)  # noqa: SLF001
    assert offenders == [shelf_dir]


def test_split_offenders_defers_locked_memory_placeholder(monkeypatch, tmp_path: Path):
    placeholder = tmp_path / '${MEMORY_DB_PATH}-wal'
    placeholder.write_text('', encoding='utf-8')
    sqlite = tmp_path / 'cache.db'
    sqlite.write_text('', encoding='utf-8')

    monkeypatch.setattr(
        check_root_artifacts,
        '_is_locked_memory_placeholder',
        lambda path: 'MEMORY_DB_PATH' in path.name,
    )
    hard_fail, deferred = check_root_artifacts._split_offenders([placeholder, sqlite])  # noqa: SLF001
    assert [path.name for path in deferred] == ['${MEMORY_DB_PATH}-wal']
    assert [path.name for path in hard_fail] == ['cache.db']


def test_split_offenders_cleans_transient_sitecustomize_root_pycache(tmp_path: Path):
    pycache_dir = tmp_path / '__pycache__'
    pycache_dir.mkdir()
    (pycache_dir / 'sitecustomize.cpython-312.pyc').write_bytes(b'pyc')

    hard_fail, deferred = check_root_artifacts._split_offenders([pycache_dir])  # noqa: SLF001

    assert hard_fail == []
    assert deferred == []
    assert not pycache_dir.exists()


def test_split_offenders_defers_transient_sitecustomize_root_pycache_when_cleanup_fails(
    monkeypatch,
    tmp_path: Path,
):
    pycache_dir = tmp_path / '__pycache__'
    pycache_dir.mkdir()
    (pycache_dir / 'sitecustomize.cpython-312.pyc').write_bytes(b'pyc')

    monkeypatch.setattr(
        check_root_artifacts,
        '_cleanup_transient_root_pycache',
        lambda path: False,
    )
    hard_fail, deferred = check_root_artifacts._split_offenders([pycache_dir])  # noqa: SLF001

    assert hard_fail == []
    assert deferred == [pycache_dir]


def test_split_offenders_keeps_non_transient_root_pycache_as_hard_fail(tmp_path: Path):
    pycache_dir = tmp_path / '__pycache__'
    pycache_dir.mkdir()
    (pycache_dir / 'unexpected.pyc').write_bytes(b'pyc')

    hard_fail, deferred = check_root_artifacts._split_offenders([pycache_dir])  # noqa: SLF001

    assert hard_fail == [pycache_dir]
    assert deferred == []


def test_main_emits_failure_report_for_root_artifacts(monkeypatch, tmp_path: Path):
    reports = []
    sqlite = tmp_path / 'cache.db'
    sqlite.write_text('', encoding='utf-8')

    monkeypatch.setattr(check_root_artifacts, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        check_root_artifacts,
        '_collect_root_artifacts',
        lambda _root: [sqlite],
    )  # noqa: SLF001
    monkeypatch.setattr(
        check_root_artifacts,
        '_split_offenders',
        lambda offenders: (offenders, []),
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = check_root_artifacts.main()

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Root artifact check',
        issues=['cache.db'],
        hint='use var/ and RUN-51 to clean root artifacts',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'


def test_main_emits_preserve_first_hint_for_hidden_ide_state(monkeypatch, tmp_path: Path):
    reports = []
    shelf_dir = tmp_path / '.idea' / 'shelf'
    shelf_dir.mkdir(parents=True)

    monkeypatch.setattr(check_root_artifacts, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        check_root_artifacts,
        '_collect_root_artifacts',
        lambda _root: [shelf_dir],
    )  # noqa: SLF001
    monkeypatch.setattr(
        check_root_artifacts,
        '_split_offenders',
        lambda offenders: (offenders, []),
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = check_root_artifacts.main()

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Root artifact check',
        issues=['.idea/shelf'],
        hint=(
            'preserve hidden IDE state first: run '
            '`python -m scripts.git.recover_ide_shelf` to archive/apply .idea/shelf into '
            'the correct task worktree, then delete it explicitly; RUN-51 skips '
            'preserve-first artifacts'
        ),
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'


def test_main_emits_notice_for_deferred_root_artifacts(monkeypatch, tmp_path: Path):
    messages = []
    deferred = tmp_path / '__pycache__'
    deferred.mkdir()

    monkeypatch.setattr(check_root_artifacts, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        check_root_artifacts,
        '_collect_root_artifacts',
        lambda _root: [deferred],
    )  # noqa: SLF001
    monkeypatch.setattr(
        check_root_artifacts,
        '_split_offenders',
        lambda offenders: ([], offenders),
    )  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_root_artifacts.main()

    assert exit_code == 0
    assert messages == [
        'Root artifact check notice: {0}.'.format(
            check_root_artifacts._deferred_notice([deferred], tmp_path)  # noqa: SLF001
        )
    ]


def test_main_emits_success_when_root_is_clean(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(check_root_artifacts, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        check_root_artifacts,
        '_collect_root_artifacts',
        lambda _root: [],
    )  # noqa: SLF001
    monkeypatch.setattr(
        check_root_artifacts,
        '_split_offenders',
        lambda offenders: ([], []),
    )  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_root_artifacts.main()

    assert exit_code == 0
    assert messages == ['Root artifact check passed.']
