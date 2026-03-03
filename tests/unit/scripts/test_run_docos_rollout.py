"""Tests for scripts.run.run_docos_rollout helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.run import run_docos_rollout

# ============================================================================
# Tests
# ============================================================================


def test_batch_01_plan_skips_writing_in_check_mode(tmp_path: Path):
    context = {'root': tmp_path, 'mode': 'check'}
    note_path = tmp_path / 'changes' / '2026-03-03-docos-v2-rollout.md'
    code = run_docos_rollout._batch_01_plan(context)  # noqa: SLF001
    assert code == 0
    assert not note_path.exists()


def test_batch_01_plan_keeps_existing_note(tmp_path: Path):
    note_path = tmp_path / 'changes' / '2026-03-03-docos-v2-rollout.md'
    note_path.parent.mkdir(parents=True, exist_ok=True)
    note_path.write_text('existing\n', encoding='utf-8')
    context = {'root': tmp_path, 'mode': 'apply'}
    code = run_docos_rollout._batch_01_plan(context)  # noqa: SLF001
    assert code == 0
    assert note_path.read_text(encoding='utf-8') == 'existing\n'
