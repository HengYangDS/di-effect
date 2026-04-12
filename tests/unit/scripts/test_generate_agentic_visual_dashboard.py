"""Tests for scripts.maintenance.generate_agentic_visual_dashboard."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.maintenance import generate_agentic_visual_dashboard as module
from tests._json import load_json_mapping_file
from tests._json import write_jsonl_documents_file

# ============================================================================
# Tests
# ============================================================================


def test_parse_front_matter_extracts_flat_fields():
    text = '\n'.join(
        [
            '---',
            'id: SPEC-001',
            'status: Approved',
            'owner: platform',
            'summary: Keep dashboard read-only',
            'nested:',
            '  child: ignored',
            '---',
            '# Body',
        ]
    )

    parsed = module._parse_front_matter(text)  # noqa: SLF001
    assert parsed['id'] == 'SPEC-001'
    assert parsed['status'] == 'Approved'
    assert parsed['owner'] == 'platform'
    assert parsed['summary'] == 'Keep dashboard read-only'
    assert 'child' not in parsed


def test_parse_front_matter_rejects_utf8_bom():
    text = '\n'.join(
        [
            '\ufeff---',
            'id: SPEC-001',
            '---',
        ]
    )

    with pytest.raises(UnicodeDecodeError, match='UTF-8 BOM'):
        module._parse_front_matter(text)  # noqa: SLF001


def test_build_task_state_projects_event_history():
    events = [
        {
            'type': 'kernel.chronicle',
            'entry_kind': 'transition',
            'recorded_at_utc': '2026-03-10T00:00:00Z',
            'payload': {
                'type': 'task.add',
                'task_id': 'TASK-1',
                'title': 'Create visualizer',
                'status': 'next',
                'priority': 1,
            },
        },
        {
            'type': 'kernel.chronicle',
            'entry_kind': 'transition',
            'recorded_at_utc': '2026-03-10T01:00:00Z',
            'payload': {
                'type': 'claim',
                'task_id': 'TASK-1',
                'agent': 'agent-a',
                'owner': 'alice',
                'priority': '3',
                'scope': 'docs',
            },
        },
        {
            'type': 'task.update',
            'task_id': 'TASK-1',
            'goal': 'Produce static read-only dashboard',
            'status': 'in_progress',
            'priority': '5',
            'ts': '2026-03-10T02:00:00Z',
        },
        {
            'type': 'release',
            'task_id': 'TASK-1',
            'status': 'done',
            'agent': 'agent-b',
            'ts': '2026-03-10T03:00:00Z',
        },
        {
            'type': 'ignore.me',
            'task_id': 'TASK-2',
            'status': 'blocked',
        },
    ]

    task_map = module._build_task_state(events)  # noqa: SLF001
    assert list(task_map.keys()) == ['TASK-1']
    task = task_map['TASK-1']
    assert task['title'] == 'Create visualizer'
    assert task['status'] == 'done'
    assert task['priority'] == 5
    assert task['responsible_agent_id'] == 'alice'
    assert task['scope'] == 'docs'
    assert task['goal'] == 'Produce static read-only dashboard'
    assert task['last_agent'] == 'agent-b'
    assert task['updated'] == '2026-03-10T03:00:00Z'


def test_build_feature_workspaces_payload_discovers_workspace_and_worktree(tmp_path: Path):
    root_feature = tmp_path / 'kitty-specs' / 'feature-root'
    root_feature.mkdir(parents=True, exist_ok=True)
    (root_feature / 'spec.md').write_text('# Spec\n', encoding='utf-8')
    (root_feature / 'plan.md').write_text('# Plan\n', encoding='utf-8')
    (root_feature / 'tasks.md').write_text('# Tasks\n', encoding='utf-8')

    workspace = tmp_path / 'var' / 'tools' / 'feature-workspace-dashboard'
    nested_feature = workspace / '.worktrees' / 'ws-1' / 'kitty-specs' / 'feature-ws'
    nested_feature.mkdir(parents=True, exist_ok=True)
    (nested_feature / 'spec.md').write_text('# Spec\n', encoding='utf-8')

    payload = module._build_feature_workspaces_payload(  # noqa: SLF001
        tmp_path,
        workspace=workspace,
        max_features=20,
    )
    assert payload['totals']['features'] == 2
    assert payload['totals']['stage_counts']['tasks'] == 1
    assert payload['totals']['stage_counts']['spec'] == 1

    roots_scanned = set(payload['roots_scanned'])
    assert (tmp_path / 'kitty-specs').as_posix() in roots_scanned
    assert (workspace / '.worktrees' / 'ws-1' / 'kitty-specs').as_posix() in roots_scanned


def test_render_html_escapes_cells_and_contains_sections():
    payload = {
        'generated_at_utc': '2026-03-11T00:00:00Z',
        'open_spec': {
            'totals': {'documents': 1, 'status_counts': {'approved': 1}},
            'documents': [
                {
                    'path': 'openspec/specs/demo/spec.md',
                    'status': 'approved',
                    'responsible_agent_id': 'alice',
                    'date': '2026-03-11',
                    'summary': '<script>alert(1)</script>',
                }
            ],
        },
        'runtime_tasks': {
            'totals': {'tasks': 1, 'events': 2, 'status_counts': {'done': 1}},
            'tasks': [
                {
                    'id': 'TASK-1',
                    'status': 'done',
                    'priority': 5,
                    'responsible_agent_id': 'alice',
                    'last_agent': 'agent-b',
                    'title': 'Create visualizer',
                }
            ],
        },
        'feature_workspaces': {
            'totals': {'features': 1, 'stage_counts': {'tasks': 1}},
            'roots_scanned': ['var/tools/feature-workspace-dashboard/kitty-specs'],
            'features': [
                {
                    'feature_id': 'feature-1',
                    'stage': 'tasks',
                    'has_spec': True,
                    'has_plan': True,
                    'has_tasks': True,
                    'path': 'kitty-specs/feature-1',
                }
            ],
        },
    }

    html = module._render_html(payload)  # noqa: SLF001
    assert 'OpenSpec Documents' in html
    assert 'Runtime Task State' in html
    assert 'Responsible Agent' in html
    assert 'Feature Workspaces' in html
    assert '&lt;script&gt;alert(1)&lt;/script&gt;' in html


def test_run_writes_json_and_html_outputs(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'utc_now', lambda: '2026-03-11T00:00:00Z')

    docs_dir = tmp_path / 'openspec' / 'specs' / 'demo'
    docs_dir.mkdir(parents=True, exist_ok=True)
    (docs_dir / 'spec.md').write_text(
        '\n'.join(
            [
                '---',
                'id: SPEC-42',
                'status: approved',
                'owner: platform',
                'summary: test dashboard output',
                '---',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'transition',
                'event_type': 'task.add',
                'task_id': 'TASK-42',
                'title': 'Build visualizer',
                'status': 'next',
                'priority': 4,
                'recorded_at_utc': '2026-03-11T00:01:00Z',
            }
        ],
        ensure_ascii=True,
    )

    args = SimpleNamespace(
        output_json=Path('var/artifacts/agentic/visualizer/dashboard.json'),
        output_html=Path('var/artifacts/agentic/visualizer/index.html'),
        chronicle_path=Path('var/system/chronicle.jsonl'),
        evidence_root=Path('var/evidence'),
        workflow_summary_name='agentic-workflow-summary.json',
        feature_workspace=Path('var/tools/feature-workspace-dashboard'),
        max_docs=20,
        max_tasks=20,
        max_features=20,
        max_recent_events=20,
        max_workflow_summaries=10,
    )

    exit_code = module._run(args)  # noqa: SLF001
    assert exit_code == 0

    output_json = tmp_path / 'var' / 'artifacts' / 'agentic' / 'visualizer' / 'dashboard.json'
    output_html = tmp_path / 'var' / 'artifacts' / 'agentic' / 'visualizer' / 'index.html'
    assert output_json.is_file()
    assert output_html.is_file()

    payload = load_json_mapping_file(output_json)
    assert payload['generated_at_utc'] == '2026-03-11T00:00:00Z'
    assert payload['open_spec']['totals']['documents'] == 1
    assert payload['runtime_tasks']['chronicle_path'] == 'var/system/chronicle.jsonl'
    assert payload['runtime_tasks']['totals']['tasks'] == 1
    assert payload['feature_workspaces']['totals']['features'] == 0
