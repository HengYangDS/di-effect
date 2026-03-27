"""Tests for scripts.maintenance.generate_governance_weekly_report."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

from scripts.maintenance import generate_governance_weekly_report as module

# ============================================================================
# Tests
# ============================================================================


def test_directory_hotspots_sorts_by_violations_then_files():
    hotspots = module._directory_hotspots(  # noqa: SLF001
        {
            'directories': {
                'a': {'violations': 1, 'violating_files': 2, 'sectioned_files': 10},
                'b': {'violations': 3, 'violating_files': 1, 'sectioned_files': 4},
                'c': {'violations': 3, 'violating_files': 5, 'sectioned_files': 6},
            }
        },
        limit=2,
    )
    assert [row['directory'] for row in hotspots] == ['c', 'b']


def test_build_weekly_payload_computes_delta():
    payload = module._build_weekly_payload(  # noqa: SLF001
        {
            'summary': {
                'files': 100,
                'sectioned_files': 90,
                'violating_files': 5,
                'violations': 7,
            },
            'trend': {'has_regression': True},
            'directories': {},
        },
        generated_at='2026-03-05T00:00:00+00:00',
        gate_exit_code=0,
        hotspot_limit=10,
        previous={'violations': 3, 'violating_files': 2},
        quality_snapshot={
            'uncovered_check_script_count': 2,
            'uncovered_run_script_count': 10,
            'tool_stack_count': 17,
            'primary_tool_stack_count': 3,
            'exploratory_tool_stack_count': 3,
            'default_enabled_tool_stack_count': 3,
            'launchable_tool_stack_count': 17,
            'delta_launchable_tool_stack_count': 0,
            'launcher_coverage_pct': 100.0,
            'compose_launcher_tool_stack_count': 13,
            'delegated_launcher_tool_stack_count': 4,
            'multi_variant_tool_stack_count': 2,
            'readme_only_tool_stack_count': 0,
            'runtime_surface_complete': True,
            'within_threshold': True,
        },
    )
    assert payload['delta']['violations'] == 4
    assert payload['delta']['violating_files'] == 3
    assert payload['quality_inventory']['within_threshold'] is True
    assert payload['quality_inventory']['tool_stack_count'] == 17


def test_render_markdown_includes_snapshot_table():
    markdown = module._render_markdown(  # noqa: SLF001
        {
            'generated_at_utc': '2026-03-05T00:00:00+00:00',
            'gate_exit_code': 0,
            'summary': {'files': 10, 'sectioned_files': 8, 'violating_files': 1, 'violations': 2},
            'trend': {'has_regression': False},
            'delta': {'violations': 1, 'violating_files': 0},
            'hotspots': [],
            'quality_inventory': {
                'uncovered_check_script_count': 2,
                'delta_uncovered_check_script_count': -1,
                'uncovered_run_script_count': 10,
                'delta_uncovered_run_script_count': 1,
                'tool_stack_count': 17,
                'primary_tool_stack_count': 3,
                'exploratory_tool_stack_count': 3,
                'default_enabled_tool_stack_count': 3,
                'launchable_tool_stack_count': 17,
                'delta_launchable_tool_stack_count': 0,
                'launcher_coverage_pct': 100.0,
                'compose_launcher_tool_stack_count': 13,
                'delegated_launcher_tool_stack_count': 4,
                'multi_variant_tool_stack_count': 2,
                'readme_only_tool_stack_count': 0,
                'runtime_surface_complete': True,
                'within_threshold': True,
            },
        }
    )
    assert '| Files scanned | 10 |' in markdown
    assert '## Quality Tooling Trend' in markdown
    assert '| Tool stacks tracked | 17 |' in markdown
    assert '| Launchable tool stacks | 17 |' in markdown
    assert '| Runtime surface complete | yes |' in markdown


def test_run_section_governance_omits_baseline_flag_when_unconfigured(monkeypatch, tmp_path):
    captured = {}

    def _fake_run_command(command, cwd):  # noqa: ANN001
        captured['command'] = list(command)
        captured['cwd'] = cwd
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(module, 'run_command', _fake_run_command)

    code = module._run_section_governance(  # noqa: SLF001
        root=tmp_path,
        atlas_path=tmp_path / 'atlas.json',
        baseline_path=None,
        section_config=tmp_path / 'section_governance.toml',
        changed_only=False,
        base=None,
        head=None,
    )

    assert code == 0
    assert captured['cwd'] == tmp_path
    assert '--trend-baseline' not in captured['command']
