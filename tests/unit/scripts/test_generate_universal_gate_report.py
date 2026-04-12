"""Tests for scripts.maintenance.generate_universal_gate_report."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.maintenance import generate_universal_gate_report as module
from tests._json import load_json_mapping_file
from tests._json import write_jsonl_documents_file

# ============================================================================
# Tests
# ============================================================================


def test_build_summary_payload_aggregates_runs_and_plan_frequencies():
    payload = module._build_summary_payload(  # noqa: SLF001
        [
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'run',
                'stage': 'commit',
                'source': 'hook_pre_commit',
                'status': 'success',
                'path_count': 2,
                'subject_count': 1,
                'claim_count': 1,
                'proof_set_count': 2,
            },
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'run',
                'stage': 'ci_fast',
                'source': 'ci_pipeline',
                'status': 'failed',
                'reason': 'changed_path_resolution_failed',
                'path_count': 0,
                'subject_count': 0,
                'claim_count': 0,
                'proof_set_count': 0,
            },
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'plan',
                'stage': 'commit',
                'source': 'hook_pre_commit',
                'pivot_ids': ['repo.proof'],
                'transition_reuse_decisions': ['reuse'],
                'compaction_required': False,
                'claim_ids': ['proof-fabric'],
                'principle_ids': ['proof-first-quality'],
                'proof_set_ids': ['spec-deltas', 'type-fast'],
                'projection_ids': ['quality-inventory'],
                'construction_set_ids': [],
            },
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'plan',
                'stage': 'ci_fast',
                'source': 'ci_pipeline',
                'pivot_ids': ['repo.proof'],
                'transition_reuse_decisions': ['extract'],
                'compaction_required': True,
                'claim_ids': ['proof-fabric'],
                'principle_ids': ['proof-first-quality', 'tool-first'],
                'proof_set_ids': ['spec-deltas'],
                'projection_ids': [],
                'construction_set_ids': [],
            },
        ]
    )

    assert payload['summary']['run_count'] == 2
    assert payload['summary']['success_count'] == 1
    assert payload['summary']['failed_count'] == 1
    assert payload['source_breakdown'][0]['source'] == 'ci_pipeline'
    assert payload['failure_reasons'][0] == {
        'reason': 'changed_path_resolution_failed',
        'count': 1,
    }
    assert payload['proof_sets'][0]['id'] == 'spec-deltas'
    assert payload['proof_sets'][0]['count'] == 2
    assert {item['id'] for item in payload['transitions']} == {
        'transition.commit.repo.proof',
        'transition.ci_fast.repo.proof',
    }
    assert payload['subjects'][0]['id'] == 'repo.proof'
    assert payload['subjects'][0]['count'] == 2
    assert payload['principles'][0]['id'] == 'proof-first-quality'
    assert payload['principles'][0]['count'] == 2
    assert payload['reuse_decisions'][0]['reuse_decision'] == 'extract'
    assert payload['reuse_decisions'][1]['reuse_decision'] == 'reuse'
    assert payload['compaction_cues'][0]['transition_id'] == 'transition.ci_fast.repo.proof'
    assert payload['compaction_cues'][0]['reuse_decisions'] == ['extract']
    assert payload['summary']['unique_transition_count'] == 2
    assert payload['summary']['unique_subject_count'] == 1
    assert payload['summary']['unique_principle_count'] == 2
    assert payload['summary']['unique_reuse_decision_count'] == 2
    assert payload['summary']['compaction_transition_count'] == 1
    assert payload['tightening_cues'][0]['proof_set_id'] == 'spec-deltas'
    assert payload['tightening_cues'][0]['earliest_observed_stage'] == 'commit'


def test_render_markdown_includes_core_sections():
    markdown = module._render_markdown(  # noqa: SLF001
        {
            'generated_at_utc': '2026-03-28T00:00:00Z',
            'summary': {
                'run_count': 2,
                'success_count': 1,
                'failed_count': 1,
                'success_rate_pct': 50.0,
                'plan_count': 2,
                'unique_source_count': 2,
                'unique_stage_count': 2,
                'unique_transition_count': 1,
                'unique_subject_count': 1,
                'unique_principle_count': 2,
                'unique_reuse_decision_count': 1,
                'compaction_transition_count': 1,
            },
            'source_breakdown': [
                {
                    'source': 'hook_pre_commit',
                    'runs': 1,
                    'success_count': 1,
                    'failed_count': 0,
                    'path_count': 2,
                    'transition_count': 1,
                    'subject_count': 1,
                    'claim_count': 1,
                    'proof_set_count': 2,
                }
            ],
            'stage_breakdown': [
                {
                    'stage': 'commit',
                    'runs': 1,
                    'success_count': 1,
                    'failed_count': 0,
                    'path_count': 2,
                    'transition_count': 1,
                    'subject_count': 1,
                    'claim_count': 1,
                    'proof_set_count': 2,
                }
            ],
            'failure_reasons': [{'reason': 'changed_path_resolution_failed', 'count': 1}],
            'proof_sets': [
                {
                    'id': 'spec-deltas',
                    'count': 2,
                    'sources': ['ci_pipeline', 'hook_pre_commit'],
                    'stages': ['commit', 'ci_fast'],
                }
            ],
            'transitions': [
                {
                    'id': 'transition.commit.repo.proof',
                    'count': 1,
                    'sources': ['hook_pre_commit'],
                    'stages': ['commit'],
                }
            ],
            'subjects': [
                {
                    'id': 'repo.proof',
                    'count': 2,
                    'sources': ['ci_pipeline', 'hook_pre_commit'],
                    'stages': ['commit', 'ci_fast'],
                }
            ],
            'principles': [
                {
                    'id': 'proof-first-quality',
                    'count': 2,
                    'sources': ['ci_pipeline', 'hook_pre_commit'],
                    'stages': ['commit', 'ci_fast'],
                }
            ],
            'reuse_decisions': [
                {
                    'reuse_decision': 'extract',
                    'count': 1,
                    'sources': ['ci_pipeline'],
                    'stages': ['ci_fast'],
                }
            ],
            'compaction_cues': [
                {
                    'transition_id': 'transition.ci_fast.repo.proof',
                    'count': 1,
                    'subject_ids': ['repo.proof'],
                    'reuse_decisions': ['extract'],
                    'sources': ['ci_pipeline'],
                    'stages': ['ci_fast'],
                }
            ],
            'claims': [],
            'tightening_cues': [
                {
                    'proof_set_id': 'spec-deltas',
                    'planned_runs': 2,
                    'earliest_observed_stage': 'commit',
                    'sources': ['ci_pipeline', 'hook_pre_commit'],
                }
            ],
        }
    )

    assert '# Universal Gate Report' in markdown
    assert '## By Source' in markdown
    assert '| hook_pre_commit | 1 | 1 | 0 | 2 | 1 | 1 | 1 | 2 |' in markdown
    assert '## Failure Reasons' in markdown
    assert '## Top Transitions' in markdown
    assert '| transition.commit.repo.proof | 1 | hook_pre_commit | commit |' in markdown
    assert '## Top Subjects' in markdown
    assert '| repo.proof | 2 | ci_pipeline, hook_pre_commit | commit, ci_fast |' in markdown
    assert '## Top Principles' in markdown
    assert (
        '| proof-first-quality | 2 | ci_pipeline, hook_pre_commit | commit, ci_fast |' in markdown
    )
    assert '## Reuse Decisions' in markdown
    assert '| extract | 1 | ci_pipeline | ci_fast |' in markdown
    assert '## Compaction Cues' in markdown
    assert (
        '| transition.ci_fast.repo.proof | 1 | repo.proof | extract | ci_pipeline | ci_fast |'
        in markdown
    )
    assert '## Tightening Cues' in markdown
    assert '| spec-deltas | 2 | commit | ci_pipeline, hook_pre_commit |' in markdown


def test_run_writes_json_and_markdown_reports(tmp_path: Path):
    chronicle_path = tmp_path / 'chronicle.jsonl'
    output_json = tmp_path / 'summary.json'
    output_markdown = tmp_path / 'summary.md'
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'run',
                'stage': 'commit',
                'source': 'hook_pre_commit',
                'status': 'success',
                'path_count': 1,
                'subject_count': 1,
                'claim_count': 1,
                'proof_set_count': 1,
            },
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'plan',
                'stage': 'commit',
                'source': 'hook_pre_commit',
                'pivot_ids': ['repo.proof'],
                'transition_reuse_decisions': ['reuse'],
                'compaction_required': False,
                'claim_ids': ['proof-fabric'],
                'principle_ids': ['proof-first-quality'],
                'proof_set_ids': ['spec-deltas'],
                'projection_ids': [],
                'construction_set_ids': [],
            },
        ],
    )
    args = SimpleNamespace(
        chronicle_path=chronicle_path,
        output_json=output_json,
        output_markdown=output_markdown,
    )

    code = module._run(args)  # noqa: SLF001

    assert code == 0
    payload = load_json_mapping_file(output_json)
    assert payload['summary']['run_count'] == 1
    assert payload['summary']['unique_transition_count'] == 1
    assert payload['summary']['unique_subject_count'] == 1
    assert '# Universal Gate Report' in output_markdown.read_text(encoding='utf-8')


def test_run_uses_shared_chronicle_path_for_default_in_linked_worktree(
    tmp_path: Path,
    monkeypatch,
):
    primary = tmp_path / 'di-effect'
    linked = tmp_path / 'di-effect-task-task-1'
    primary.mkdir(parents=True, exist_ok=True)
    linked.mkdir(parents=True, exist_ok=True)
    chronicle_path = primary / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'run',
                'stage': 'commit',
                'source': 'hook_pre_commit',
                'status': 'success',
                'path_count': 1,
                'subject_count': 1,
                'claim_count': 1,
                'proof_set_count': 1,
            }
        ],
    )
    output_json = linked / 'summary.json'
    output_markdown = linked / 'summary.md'
    args = SimpleNamespace(
        chronicle_path=Path('var/system/chronicle.jsonl'),
        output_json=output_json,
        output_markdown=output_markdown,
    )
    monkeypatch.setattr(module, 'repo_root', lambda: linked)
    monkeypatch.setattr(module, 'resolve_shared_chronicle_file', lambda _root: chronicle_path)

    code = module._run(args)  # noqa: SLF001

    assert code == 0
    payload = load_json_mapping_file(output_json)
    assert payload['summary']['run_count'] == 1
    assert '# Universal Gate Report' in output_markdown.read_text(encoding='utf-8')
