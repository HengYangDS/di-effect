"""Tests for scripts.maintenance.harden_collaboration."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.maintenance import harden_collaboration

# ============================================================================
# Helpers
# ============================================================================


def _repo_root() -> Path:
    """Return the repository root for current test file."""
    return Path(__file__).resolve().parents[3]


# ============================================================================
# Tests
# ============================================================================


def test_ensure_hosted_ci_ignores_reports_open_when_missing(tmp_path: Path):
    gitignore = tmp_path / '.gitignore'
    gitignore.write_text('*.pyc\n', encoding='utf-8')

    finding = harden_collaboration._ensure_hosted_ci_ignores(root=tmp_path, apply=False)  # noqa: SLF001

    assert finding['status'] == 'open'
    assert finding['fixable'] is True


def test_ensure_hosted_ci_ignores_applies_missing_entries(tmp_path: Path):
    gitignore = tmp_path / '.gitignore'
    gitignore.write_text('*.pyc\n', encoding='utf-8')

    finding = harden_collaboration._ensure_hosted_ci_ignores(root=tmp_path, apply=True)  # noqa: SLF001

    payload = gitignore.read_text(encoding='utf-8')
    assert finding['status'] == 'fixed'
    assert '/.github/workflows/ci.yml' in payload
    assert '/.gitlab-ci.yml' in payload


def test_check_command_drift_reports_open_without_apply(monkeypatch, tmp_path: Path):
    def _fake_run_repo_command(*, root: Path, command):  # noqa: ANN001
        return 1, '', 'out-of-date'

    monkeypatch.setattr(harden_collaboration, '_run_repo_command', _fake_run_repo_command)

    finding = harden_collaboration._check_command_drift(  # noqa: SLF001
        root=tmp_path,
        rule_id='cli_inventory_freshness',
        title='CLI inventory is in sync',
        check_command=['python', '-m', 'scripts.sync.sync_cli_inventory', '--check'],
        fix_command=['python', '-m', 'scripts.sync.sync_cli_inventory'],
        apply=False,
    )

    assert finding['status'] == 'open'
    assert finding['fixable'] is True


def test_check_command_drift_applies_fix(monkeypatch, tmp_path: Path):
    responses = [
        (1, '', 'out-of-date'),
        (0, 'updated', ''),
        (0, '', ''),
    ]

    def _fake_run_repo_command(*, root: Path, command):  # noqa: ANN001
        return responses.pop(0)

    monkeypatch.setattr(harden_collaboration, '_run_repo_command', _fake_run_repo_command)

    finding = harden_collaboration._check_command_drift(  # noqa: SLF001
        root=tmp_path,
        rule_id='cli_completions_freshness',
        title='CLI completion artifacts are up to date',
        check_command=['python', '-m', 'scripts.generate.generate_completions', '--check'],
        fix_command=['python', '-m', 'scripts.generate.generate_completions'],
        apply=True,
    )

    assert finding['status'] == 'fixed'


def test_ensure_pre_push_hook_reports_open_when_missing(tmp_path: Path):
    hooks_dir = tmp_path / '.githooks'
    hooks_dir.mkdir(parents=True, exist_ok=True)

    finding = harden_collaboration._ensure_pre_push_hook(root=tmp_path, apply=False)  # noqa: SLF001

    assert finding['status'] == 'open'
    assert finding['fixable'] is True


def test_ensure_pre_push_hook_applies_template(tmp_path: Path):
    hooks_dir = tmp_path / '.githooks'
    hooks_dir.mkdir(parents=True, exist_ok=True)

    finding = harden_collaboration._ensure_pre_push_hook(root=tmp_path, apply=True)  # noqa: SLF001

    payload = (hooks_dir / 'pre-push').read_text(encoding='utf-8')
    assert finding['status'] == 'fixed'
    assert (
        'from _pre_push_flow import _build_pre_push_steps as _build_pre_push_steps_impl' in payload
    )
    assert 'from _pre_push_execution import _run_named_step as _run_named_step_impl' in payload
    assert (
        'from _pre_push_execution import _run_parallel_named_steps as _run_parallel_named_steps_impl'
        in payload
    )
    assert "PRE_PUSH_STRICT_TEMPLATE_MARKER = '--check-hosted-templates'" in payload
    assert 'pre-push.lock' in payload
    assert 'scripts.run.run_ci_pipeline' not in payload


def test_ensure_pre_push_hook_accepts_current_tracked_hook():
    finding = harden_collaboration._ensure_pre_push_hook(  # noqa: SLF001
        root=_repo_root(),
        apply=False,
    )

    assert finding['status'] == 'pass'


def test_ensure_pre_push_hook_reports_contract_drift(tmp_path: Path):
    hook_path = tmp_path / '.githooks' / 'pre-push'
    hook_path.parent.mkdir(parents=True, exist_ok=True)
    hook_path.write_text('#!/usr/bin/env python\nprint("drift")\n', encoding='utf-8')

    finding = harden_collaboration._ensure_pre_push_hook(root=tmp_path, apply=False)  # noqa: SLF001

    assert finding['status'] == 'open'
    assert 'hook missing contract markers:' in str(finding['details'])
    assert 'step planner delegation' in str(finding['details'])


def test_ensure_opportunity_engine_contract_reports_open_without_apply(tmp_path: Path):
    engine = tmp_path / 'scripts' / 'maintenance' / 'opportunity_engine.py'
    docs = tmp_path / 'scripts' / 'maintenance' / 'auto_optimize_docs.py'
    engine.parent.mkdir(parents=True, exist_ok=True)
    docs.parent.mkdir(parents=True, exist_ok=True)
    engine.write_text(
        'def _run_command_specs():\n'
        '    return []\n'
        '\n'
        'def _execute_opportunity_cycle():\n'
        '    return {}\n',
        encoding='utf-8',
    )
    docs.write_text(
        'from scripts._internal.opportunity_engine import _execute_opportunity_cycle\n'
        '\n'
        'def run():\n'
        '    return _execute_opportunity_cycle()\n',
        encoding='utf-8',
    )

    finding = harden_collaboration._ensure_opportunity_engine_contract(  # noqa: SLF001
        root=tmp_path, apply=False
    )

    assert finding['status'] == 'open'
    assert finding['fixable'] is True
    assert 'missing public alias execute_opportunity_cycle = _execute_opportunity_cycle' in str(
        finding['details']
    )


def test_ensure_opportunity_engine_contract_applies_fix(tmp_path: Path):
    engine = tmp_path / 'scripts' / 'maintenance' / 'opportunity_engine.py'
    docs = tmp_path / 'scripts' / 'maintenance' / 'auto_optimize_docs.py'
    engine.parent.mkdir(parents=True, exist_ok=True)
    docs.parent.mkdir(parents=True, exist_ok=True)
    engine.write_text(
        'def _run_command_specs():\n'
        '    return []\n'
        '\n'
        'def _execute_opportunity_cycle():\n'
        '    return {}\n',
        encoding='utf-8',
    )
    docs.write_text(
        'from scripts._internal.opportunity_engine import _execute_opportunity_cycle\n'
        '\n'
        'def run():\n'
        '    return _execute_opportunity_cycle()\n',
        encoding='utf-8',
    )

    finding = harden_collaboration._ensure_opportunity_engine_contract(  # noqa: SLF001
        root=tmp_path, apply=True
    )

    engine_text = engine.read_text(encoding='utf-8')
    docs_text = docs.read_text(encoding='utf-8')
    assert finding['status'] == 'fixed'
    assert 'def _run_command_specs(' in engine_text
    assert 'def _execute_opportunity_cycle(' in engine_text
    assert 'def run_command_specs(' not in engine_text
    assert 'def execute_opportunity_cycle(' not in engine_text
    assert 'run_command_specs = _run_command_specs' in engine_text
    assert 'execute_opportunity_cycle = _execute_opportunity_cycle' in engine_text
    assert (
        'from scripts.maintenance.opportunity_engine import execute_opportunity_cycle' in docs_text
    )
    assert 'scripts._internal.opportunity_engine' not in docs_text
    assert 'return execute_opportunity_cycle()' in docs_text


def test_probe_opportunity_engine_rewrites_passes_when_stable(monkeypatch, tmp_path: Path):
    engine = tmp_path / 'scripts' / 'maintenance' / 'opportunity_engine.py'
    docs = tmp_path / 'scripts' / 'maintenance' / 'auto_optimize_docs.py'
    engine.parent.mkdir(parents=True, exist_ok=True)
    docs.parent.mkdir(parents=True, exist_ok=True)
    engine.write_text(
        'def _run_command_specs():\n'
        '    return []\n'
        '\n'
        'def _execute_opportunity_cycle():\n'
        '    return {}\n'
        '\n'
        'run_command_specs = _run_command_specs\n'
        'execute_opportunity_cycle = _execute_opportunity_cycle\n',
        encoding='utf-8',
    )
    docs.write_text(
        'from scripts.maintenance.opportunity_engine import execute_opportunity_cycle\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(
        harden_collaboration,
        'OPPORTUNITY_ENGINE_REWRITE_PROBES',
        (('probe_stable', ['python', '-m', 'noop']),),
    )
    monkeypatch.setattr(
        harden_collaboration,
        '_run_repo_command',
        lambda *, root, command: (0, '', ''),
    )

    finding = harden_collaboration._probe_opportunity_engine_rewrites(  # noqa: SLF001
        root=tmp_path, apply=False
    )

    assert finding['status'] == 'pass'
    assert 'probe_stable' in str(finding['details'])


def test_probe_opportunity_engine_rewrites_reports_open_without_apply(monkeypatch, tmp_path: Path):
    engine = tmp_path / 'scripts' / 'maintenance' / 'opportunity_engine.py'
    docs = tmp_path / 'scripts' / 'maintenance' / 'auto_optimize_docs.py'
    engine.parent.mkdir(parents=True, exist_ok=True)
    docs.parent.mkdir(parents=True, exist_ok=True)
    engine.write_text(
        'def _run_command_specs():\n'
        '    return []\n'
        '\n'
        'def _execute_opportunity_cycle():\n'
        '    return {}\n'
        '\n'
        'run_command_specs = _run_command_specs\n'
        'execute_opportunity_cycle = _execute_opportunity_cycle\n',
        encoding='utf-8',
    )
    docs.write_text(
        'from scripts.maintenance.opportunity_engine import execute_opportunity_cycle\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(
        harden_collaboration,
        'OPPORTUNITY_ENGINE_REWRITE_PROBES',
        (('probe_drift', ['python', '-m', 'noop']),),
    )

    def _fake_run_repo_command(*, root: Path, command):  # noqa: ANN001
        _ = root, command
        engine.write_text(
            engine.read_text(encoding='utf-8')
            + '\n\ndef execute_opportunity_cycle():\n    return {}\n',
            encoding='utf-8',
        )
        return 0, '', ''

    monkeypatch.setattr(harden_collaboration, '_run_repo_command', _fake_run_repo_command)

    finding = harden_collaboration._probe_opportunity_engine_rewrites(  # noqa: SLF001
        root=tmp_path, apply=False
    )

    assert finding['status'] == 'open'
    assert finding['fixable'] is True
    assert 'drift detected:' in str(finding['details'])


def test_probe_opportunity_engine_rewrites_applies_contract_fix(monkeypatch, tmp_path: Path):
    engine = tmp_path / 'scripts' / 'maintenance' / 'opportunity_engine.py'
    docs = tmp_path / 'scripts' / 'maintenance' / 'auto_optimize_docs.py'
    engine.parent.mkdir(parents=True, exist_ok=True)
    docs.parent.mkdir(parents=True, exist_ok=True)
    engine.write_text(
        'def _run_command_specs():\n'
        '    return []\n'
        '\n'
        'def _execute_opportunity_cycle():\n'
        '    return {}\n'
        '\n'
        'run_command_specs = _run_command_specs\n'
        'execute_opportunity_cycle = _execute_opportunity_cycle\n',
        encoding='utf-8',
    )
    docs.write_text(
        'from scripts.maintenance.opportunity_engine import execute_opportunity_cycle\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(
        harden_collaboration,
        'OPPORTUNITY_ENGINE_REWRITE_PROBES',
        (('probe_repair', ['python', '-m', 'noop']),),
    )

    def _fake_run_repo_command(*, root: Path, command):  # noqa: ANN001
        _ = root, command
        engine.write_text(
            engine.read_text(encoding='utf-8')
            + '\n\ndef execute_opportunity_cycle():\n    return {}\n',
            encoding='utf-8',
        )
        return 0, '', ''

    monkeypatch.setattr(harden_collaboration, '_run_repo_command', _fake_run_repo_command)

    finding = harden_collaboration._probe_opportunity_engine_rewrites(  # noqa: SLF001
        root=tmp_path, apply=True
    )

    assert finding['status'] == 'fixed'
    assert 'def execute_opportunity_cycle(' not in engine.read_text(encoding='utf-8')
    assert 'execute_opportunity_cycle = _execute_opportunity_cycle' in engine.read_text(
        encoding='utf-8'
    )
    assert (
        'from scripts.maintenance.opportunity_engine import execute_opportunity_cycle'
        in docs.read_text(encoding='utf-8')
    )


def test_probe_opportunity_engine_rewrites_skips_when_scope_is_irrelevant(
    monkeypatch, tmp_path: Path
):
    manifest = tmp_path / 'var' / 'tools' / 'autonomous' / 'cache' / 'changed.txt'
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text('packages/di-effect-core/src/di_effect_core/demo.py\n', encoding='utf-8')
    monkeypatch.setenv(
        harden_collaboration.CHANGED_FILES_MANIFEST_ENV,  # noqa: SLF001
        manifest.relative_to(tmp_path).as_posix(),
    )
    monkeypatch.setattr(
        harden_collaboration,
        '_run_repo_command',
        lambda **_kwargs: (_ for _ in ()).throw(AssertionError('probe should be skipped')),
    )

    finding = harden_collaboration._probe_opportunity_engine_rewrites(  # noqa: SLF001
        root=tmp_path, apply=False
    )

    assert finding['status'] == 'pass'
    assert 'scope skip:' in str(finding['details'])
