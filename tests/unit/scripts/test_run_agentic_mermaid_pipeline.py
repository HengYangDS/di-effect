"""Tests for scripts.run.run_agentic_mermaid_pipeline."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.run import run_agentic_mermaid_pipeline
from tests._json import write_json_document_file

# ============================================================================
# Tests
# ============================================================================


def test_build_override_plan_respects_global_renderer():
    manifest = {
        'entries': {
            'a.svg': {
                'source_file': 'docs/a.md',
                'block_index': 1,
                'selected_renderer': 'dagre',
            },
            'b.svg': {
                'source_file': 'docs/a.md',
                'block_index': 2,
                'selected_renderer': 'elk',
            },
            'c.svg': {
                'source_file': '',
                'block_index': 1,
                'selected_renderer': 'elk',
            },
        }
    }
    plan, summary = run_agentic_mermaid_pipeline._build_override_plan(  # noqa: SLF001
        manifest=manifest,
        global_renderer='elk',
        repo=Path.cwd(),
        scope=[Path.cwd()],
    )
    assert plan == {'docs/a.md': {1: 'dagre', 2: ''}}
    assert summary['entries_total'] == 2
    assert summary['entries_skipped'] == 1
    assert summary['entries_out_of_scope'] == 0
    assert summary['files_targeted'] == 1


def test_build_override_plan_filters_scope(tmp_path):
    repo = tmp_path
    manifest = {
        'entries': {
            'a.svg': {
                'source_file': 'docs/a.md',
                'block_index': 1,
                'selected_renderer': 'dagre',
            },
            'b.svg': {
                'source_file': 'examples/b.md',
                'block_index': 1,
                'selected_renderer': 'dagre',
            },
        }
    }
    plan, summary = run_agentic_mermaid_pipeline._build_override_plan(  # noqa: SLF001
        manifest=manifest,
        global_renderer='elk',
        repo=repo,
        scope=[repo / 'docs'],
    )
    assert plan == {'docs/a.md': {1: 'dagre'}}
    assert summary['entries_total'] == 1
    assert summary['entries_out_of_scope'] == 1


def test_build_layout_boost_plan_collects_hotspots():
    manifest = {
        'entries': {
            'a.svg': {
                'source_file': 'docs/a.md',
                'block_index': 1,
                'selected_renderer': 'elk',
                'elk': {'overlaps': 0, 'crossings': 1, 'edge_node_hits': 1},
            },
            'b.svg': {
                'source_file': 'docs/a.md',
                'block_index': 2,
                'selected_renderer': 'dagre',
                'dagre': {'overlaps': 0, 'crossings': 0, 'edge_node_hits': 0},
            },
            'c.svg': {
                'source_file': '',
                'block_index': 1,
                'selected_renderer': 'elk',
                'elk': {'overlaps': 1, 'crossings': 0, 'edge_node_hits': 0},
            },
        }
    }
    plan, summary = run_agentic_mermaid_pipeline._build_layout_boost_plan(  # noqa: SLF001
        manifest=manifest,
        repo=Path.cwd(),
        scope=[Path.cwd()],
    )
    assert plan == {'docs/a.md': {1}}
    assert summary['entries_hotspots'] == 1
    assert summary['entries_skipped'] == 1
    assert summary['blocks_targeted'] == 1
    assert summary['files_targeted'] == 1


def test_extract_mermaid_blocks_returns_block_indexes():
    lines = [
        '# Title',
        '```mermaid',
        'flowchart LR',
        'A --> B',
        '```',
        '',
        '```mermaid',
        'flowchart TB',
        'X --> Y',
        '```',
    ]
    blocks = run_agentic_mermaid_pipeline._extract_mermaid_blocks(lines)  # noqa: SLF001
    assert [item['index'] for item in blocks] == [1, 2]
    assert blocks[0]['start_line'] == 3
    assert blocks[1]['start_line'] == 8


def test_update_block_renderer_inserts_init_line_for_override():
    new_lines, changed, warning = run_agentic_mermaid_pipeline._update_block_renderer(  # noqa: SLF001
        content_lines=['flowchart LR', 'A --> B'],
        desired_override='dagre',
        global_renderer='elk',
    )
    assert changed is True
    assert warning == ''
    assert new_lines[0].startswith('%%{init:')
    assert 'defaultRenderer' in new_lines[0]
    assert 'dagre' in new_lines[0]


def test_update_block_renderer_clears_redundant_override():
    content = [
        '%%{init: {"flowchart": {"defaultRenderer": "dagre"}}}%%',
        'flowchart LR',
        'A --> B',
    ]
    new_lines, changed, warning = run_agentic_mermaid_pipeline._update_block_renderer(  # noqa: SLF001
        content_lines=content,
        desired_override='',
        global_renderer='elk',
    )
    assert changed is True
    assert warning == ''
    assert 'defaultRenderer' not in '\n'.join(new_lines)
    assert new_lines[0] == 'flowchart LR'


def test_update_block_renderer_warns_on_invalid_init_json():
    content = [
        '%%{init: {"flowchart": invalid_json}}%%',
        'flowchart LR',
        'A --> B',
    ]
    new_lines, changed, warning = run_agentic_mermaid_pipeline._update_block_renderer(  # noqa: SLF001
        content_lines=content,
        desired_override='dagre',
        global_renderer='elk',
    )
    assert changed is False
    assert warning != ''
    assert new_lines == content


def test_update_block_renderer_adds_spacing_boost_without_renderer_override():
    new_lines, changed, warning = run_agentic_mermaid_pipeline._update_block_renderer(  # noqa: SLF001
        content_lines=['flowchart LR', 'A --> B'],
        desired_override='',
        global_renderer='elk',
        apply_layout_boost=True,
    )
    assert changed is True
    assert warning == ''
    assert new_lines[0].startswith('%%{init:')
    assert 'nodeSpacing' in new_lines[0]
    assert 'rankSpacing' in new_lines[0]
    assert 'padding' in new_lines[0]
    assert 'defaultRenderer' not in new_lines[0]


def test_apply_file_overrides_writes_changes_when_apply_true(tmp_path):
    md_path = tmp_path / 'docs/a.md'
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(
        '\n'.join(
            [
                '# A',
                '',
                '```mermaid',
                'flowchart LR',
                'A --> B',
                '```',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    result = run_agentic_mermaid_pipeline._apply_file_overrides(  # noqa: SLF001
        path=md_path,
        rel_path='docs/a.md',
        block_plan={1: 'dagre'},
        apply=True,
        global_renderer='elk',
    )
    assert result['changed'] is True
    assert result['blocks_changed'] == 1
    content = md_path.read_text(encoding='utf-8')
    assert 'defaultRenderer' in content
    assert 'dagre' in content


def test_apply_file_overrides_applies_layout_boost(tmp_path):
    md_path = tmp_path / 'docs/a.md'
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(
        '\n'.join(
            [
                '# A',
                '',
                '```mermaid',
                'flowchart LR',
                'A --> B',
                '```',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    result = run_agentic_mermaid_pipeline._apply_file_overrides(  # noqa: SLF001
        path=md_path,
        rel_path='docs/a.md',
        block_plan={1: ''},
        layout_boost_blocks={1},
        apply=True,
        global_renderer='elk',
    )
    assert result['changed'] is True
    assert result['blocks_changed'] == 1
    content = md_path.read_text(encoding='utf-8')
    assert 'nodeSpacing' in content
    assert 'rankSpacing' in content
    assert 'padding' in content


def test_read_global_renderer_reads_mermaid_config(tmp_path):
    cfg = tmp_path / 'mermaid.json'
    write_json_document_file(cfg, {'flowchart': {'defaultRenderer': 'elk'}}, indent=None)
    renderer = run_agentic_mermaid_pipeline._read_global_renderer(cfg)  # noqa: SLF001
    assert renderer == 'elk'


def test_evaluate_quality_gate_fails_when_pending_in_dry_run():
    exit_code, summary = run_agentic_mermaid_pipeline._evaluate_quality_gate(  # noqa: SLF001
        apply=False,
        fail_on_pending=True,
        max_warnings=0,
        max_workflow_seconds=None,
        workflow_seconds=0.1,
        apply_result={
            'blocks_changed': 2,
            'changed_files': ['docs/a.md'],
            'warnings': [],
        },
    )
    assert exit_code == 1
    assert summary['passed'] is False
    assert 'pending_blocks' in summary['failed_rules']
    assert summary['pending_blocks'] == 2


def test_evaluate_quality_gate_ignores_pending_after_apply():
    exit_code, summary = run_agentic_mermaid_pipeline._evaluate_quality_gate(  # noqa: SLF001
        apply=True,
        fail_on_pending=True,
        max_warnings=0,
        max_workflow_seconds=None,
        workflow_seconds=0.1,
        apply_result={
            'blocks_changed': 3,
            'changed_files': ['docs/a.md'],
            'warnings': [],
        },
    )
    assert exit_code == 0
    assert summary['passed'] is True
    assert summary['pending_blocks'] == 0
    assert summary['pending_files'] == 0


def test_evaluate_quality_gate_fails_when_warnings_exceed_cap():
    exit_code, summary = run_agentic_mermaid_pipeline._evaluate_quality_gate(  # noqa: SLF001
        apply=False,
        fail_on_pending=False,
        max_warnings=1,
        max_workflow_seconds=None,
        workflow_seconds=0.1,
        apply_result={
            'blocks_changed': 0,
            'changed_files': [],
            'warnings': ['w1', 'w2'],
        },
    )
    assert exit_code == 1
    assert summary['passed'] is False
    assert summary['failed_rules'] == ['warnings']
    assert summary['warnings'] == 2


def test_evaluate_quality_gate_fails_when_workflow_time_exceeds_cap():
    exit_code, summary = run_agentic_mermaid_pipeline._evaluate_quality_gate(  # noqa: SLF001
        apply=False,
        fail_on_pending=False,
        max_warnings=0,
        max_workflow_seconds=1.0,
        workflow_seconds=1.25,
        apply_result={
            'blocks_changed': 0,
            'changed_files': [],
            'warnings': [],
        },
    )
    assert exit_code == 1
    assert summary['passed'] is False
    assert summary['failed_rules'] == ['workflow_seconds']
    assert summary['workflow_seconds'] == 1.25
    assert summary['max_workflow_seconds'] == 1.0


def test_build_workflow_command_includes_skip_likec4_when_enabled():
    command = run_agentic_mermaid_pipeline._build_workflow_command(  # noqa: SLF001
        compare_root=Path('.'),
        manifest_path=Path('var/artifacts/docs/diagram-design/replacement_manifest.json'),
        workflow_report_path=Path('var/artifacts/docs/diagram-design/report.json'),
        compare_cache=False,
        workflow_skip_likec4=True,
        scope=[Path('docs/README.md')],
    )
    assert '--skip-likec4' in command
    assert '--no-compare-cache' in command


def test_round_seconds_bounds_and_rounds():
    assert run_agentic_mermaid_pipeline._round_seconds(-2.0) == 0.0  # noqa: SLF001
    assert run_agentic_mermaid_pipeline._round_seconds(1.23456) == 1.235  # noqa: SLF001
