"""Tests for scripts.maintenance.plan_ty_debt_waves."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.maintenance import plan_ty_debt_waves as module

# ============================================================================
# Tests
# ============================================================================


def test_build_wave_plan_groups_top_package_rules(tmp_path: Path):
    diagnostics = [
        {'path': 'packages/a/src/a.py', 'severity': 'error', 'rule': 'r1'},
        {'path': 'packages/a/src/b.py', 'severity': 'error', 'rule': 'r1'},
        {'path': 'packages/b/src/c.py', 'severity': 'error', 'rule': 'r2'},
        {'path': 'packages/b/src/d.py', 'severity': 'warning', 'rule': 'r2'},
        {'path': 'packages/c/src/e.py', 'severity': 'error', 'rule': 'r3'},
    ]
    payload = module._build_wave_plan(  # noqa: SLF001
        diagnostics,
        baseline_path=tmp_path / 'rules' / 'lint' / 'baselines' / 'ty-baseline.json',
        root=tmp_path,
        wave_target=2,
        max_waves=2,
    )
    assert payload['total_diagnostics'] == 5
    assert payload['recommended_waves'] >= 2
    first_wave = payload['waves'][0]
    assert first_wave['estimated_diagnostics'] >= 2
    assert any(row['rule'] == 'r1' for row in first_wave['focus'])


def test_render_markdown_contains_wave_headers():
    report = {
        'baseline_path': 'rules/lint/baselines/ty-baseline.json',
        'total_diagnostics': 3,
        'wave_target_diagnostics': 2,
        'recommended_waves': 2,
        'top_packages': [{'name': 'a', 'count': 2}],
        'top_rules': [{'name': 'r1', 'count': 2}],
        'waves': [
            {
                'wave': 1,
                'estimated_diagnostics': 2,
                'focus_packages': ['a'],
                'focus_rules': ['r1'],
                'focus': [{'package': 'a', 'rule': 'r1', 'count': 2}],
            },
            {
                'wave': 2,
                'overflow': True,
                'estimated_diagnostics': 1,
                'focus_packages': ['b'],
                'focus_rules': ['r2'],
                'focus': [{'package': 'b', 'rule': 'r2', 'count': 1}],
            },
        ],
    }
    rendered = module._render_markdown(report)  # noqa: SLF001
    assert '## Waves' in rendered
    assert '### Wave 1' in rendered
    assert '### Wave 2 (overflow)' in rendered


def test_check_outputs_detects_outdated_files(tmp_path: Path):
    json_path = tmp_path / 'plan.json'
    md_path = tmp_path / 'plan.md'
    json_path.write_text('{"ok": true}\n', encoding='utf-8')
    md_path.write_text('# ok\n', encoding='utf-8')

    ok = module._check_outputs(  # noqa: SLF001
        json_path=json_path,
        expected_json='{"ok": true}\n',
        md_path=md_path,
        expected_md='# ok\n',
    )
    assert ok == 0

    mismatch = module._check_outputs(  # noqa: SLF001
        json_path=json_path,
        expected_json='{"ok": false}\n',
        md_path=md_path,
        expected_md='# ok\n',
    )
    assert mismatch == 1
