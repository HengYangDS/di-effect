"""Tests for scripts._internal.opportunity_engine."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts._internal import opportunity_engine

# ============================================================================
# Tests
# ============================================================================


def test_run_command_specs_records_and_returns_first_required_failure(monkeypatch, tmp_path):
    exit_codes = [0, 3, 1]

    def _fake_run(_label, _command, cwd):  # noqa: ANN001
        assert cwd == tmp_path
        return exit_codes.pop(0)

    monkeypatch.setattr(opportunity_engine, 'run_labeled_command', _fake_run)
    specs = [
        opportunity_engine.CommandSpec('a', ['a'], True),
        opportunity_engine.CommandSpec('b', ['b'], True),
        opportunity_engine.CommandSpec('c', ['c'], False),
    ]
    records, code = opportunity_engine._run_command_specs(root=tmp_path, specs=specs)  # noqa: SLF001
    assert len(records) == 3
    assert code == 3
    assert records[1]['exit_code'] == 3


def test_execute_opportunity_cycle_applies_checks_and_fail_on_unfixed(monkeypatch, tmp_path):
    monkeypatch.setattr(opportunity_engine, 'run_labeled_command', lambda *_args, **_kwargs: 0)
    snapshots = [{'totals': {'remaining': 2}}, {'totals': {'remaining': 1}}]

    def _detector(_scope, _root):  # noqa: ANN001
        return snapshots.pop(0)

    def _actions(_detected):  # noqa: ANN001
        return [opportunity_engine.CommandSpec('apply', ['apply'])]

    def _checks(_detected):  # noqa: ANN001
        return [opportunity_engine.CommandSpec('check', ['check'])]

    payload = opportunity_engine._execute_opportunity_cycle(  # noqa: SLF001
        root=tmp_path,
        scope=[Path('README.md')],
        detector=_detector,
        build_actions=_actions,
        build_checks=_checks,
        count_remaining=lambda p: int(p['totals']['remaining']),
        apply=True,
        checks=True,
        fail_on_unfixed=True,
    )
    assert payload['summary']['remaining_opportunities'] == 1
    assert payload['summary']['exit_code'] == 2
    assert payload['summary']['status'] == 'failed'
    assert len(payload['actions']) == 1
    assert len(payload['checks_run']) == 1
