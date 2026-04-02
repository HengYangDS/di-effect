"""Tests for .githooks/_hook/steps.py helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
from pathlib import Path

# ============================================================================
# Helpers
# ============================================================================


def _load_hook_steps_module():
    root = Path(__file__).resolve().parents[3]
    script_path = root / '.githooks' / '_hook' / 'steps.py'
    spec = importlib.util.spec_from_file_location('hook_steps', script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f'Unable to load hook steps module at {script_path}')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


hook_steps = _load_hook_steps_module()

# ============================================================================
# Tests
# ============================================================================


def test_emit_execution_plan_reports_groups_and_skip_reasons():
    events = []
    steps = [
        hook_steps.build_hook_step(  # noqa: SLF001
            label='root artifact heal',
            group='fix',
            enabled=False,
            detail='fresh cache',
        ),
        hook_steps.build_hook_step(  # noqa: SLF001
            label='pre-commit hook stage',
            group='semantic',
            enabled=True,
            detail='staged scope present',
        ),
    ]

    hook_steps.emit_execution_plan('pre-commit', steps, emit=events.append)  # noqa: SLF001

    output = ''.join(events)
    assert '[pre-commit] execution order: fix -> structural -> semantic -> integration' in output
    assert '[pre-commit][fix] root artifact heal: skipped (fresh cache).' in output
    assert '[pre-commit][structural] no configured steps.' in output
    assert '[pre-commit][semantic] pre-commit hook stage: enabled (staged scope present).' in output
    assert '[pre-commit][integration] no configured steps.' in output


def test_runnable_group_steps_filters_disabled_steps():
    steps = [
        hook_steps.build_hook_step(  # noqa: SLF001
            label='a',
            group='fix',
            enabled=False,
            detail='skip',
        ),
        hook_steps.build_hook_step(  # noqa: SLF001
            label='b',
            group='semantic',
            enabled=True,
            detail='run',
        ),
    ]

    grouped = hook_steps.runnable_group_steps(steps)  # noqa: SLF001

    assert grouped['fix'] == []
    assert [step['label'] for step in grouped['semantic']] == ['b']
