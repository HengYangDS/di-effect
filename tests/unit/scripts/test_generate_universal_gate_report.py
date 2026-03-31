"""Tests for scripts.maintenance.generate_universal_gate_report."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace

from scripts.maintenance import generate_universal_gate_report as module

# ============================================================================
# Tests
# ============================================================================


def test_build_summary_payload_aggregates_runs_and_plan_frequencies():
    payload = module._build_summary_payload(  # noqa: SLF001
        [
            {
                'type': 'universal_gate.run',
                'stage': 'commit',
                'source': 'hook_pre_commit',
                'status': 'success',
                'pathCount': 2,
                'claimCount': 1,
                'proofSetCount': 2,
            },
            {
                'type': 'universal_gate.run',
                'stage': 'ci_fast',
                'source': 'ci_pipeline',
                'status': 'failed',
                'reason': 'changed_path_resolution_failed',
                'pathCount': 0,
                'claimCount': 0,
                'proofSetCount': 0,
            },
            {
                'type': 'universal_gate.plan',
                'stage': 'commit',
                'source': 'hook_pre_commit',
                'claimIds': ['proof-fabric'],
                'principleIds': ['proof-first-quality'],
                'proofSetIds': ['spec-deltas', 'type-fast'],
                'projectionIds': ['quality-inventory'],
                'constructionSetIds': [],
            },
            {
                'type': 'universal_gate.plan',
                'stage': 'ci_fast',
                'source': 'ci_pipeline',
                'claimIds': ['proof-fabric'],
                'principleIds': ['proof-first-quality', 'tool-first'],
                'proofSetIds': ['spec-deltas'],
                'projectionIds': [],
                'constructionSetIds': [],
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
    assert payload['principles'][0]['id'] == 'proof-first-quality'
    assert payload['principles'][0]['count'] == 2
    assert payload['summary']['unique_principle_count'] == 2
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
                'unique_principle_count': 2,
            },
            'source_breakdown': [
                {
                    'source': 'hook_pre_commit',
                    'runs': 1,
                    'success_count': 1,
                    'failed_count': 0,
                    'path_count': 2,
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
            'principles': [
                {
                    'id': 'proof-first-quality',
                    'count': 2,
                    'sources': ['ci_pipeline', 'hook_pre_commit'],
                    'stages': ['commit', 'ci_fast'],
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
    assert '| hook_pre_commit | 1 | 1 | 0 | 2 | 1 | 2 |' in markdown
    assert '## Failure Reasons' in markdown
    assert '## Top Principles' in markdown
    assert (
        '| proof-first-quality | 2 | ci_pipeline, hook_pre_commit | commit, ci_fast |' in markdown
    )
    assert '## Tightening Cues' in markdown
    assert '| spec-deltas | 2 | commit | ci_pipeline, hook_pre_commit |' in markdown


def test_run_writes_json_and_markdown_reports(tmp_path: Path):
    telemetry_path = tmp_path / 'telemetry.jsonl'
    output_json = tmp_path / 'summary.json'
    output_markdown = tmp_path / 'summary.md'
    telemetry_path.write_text(
        '\n'.join(
            [
                json.dumps(
                    {
                        'type': 'universal_gate.run',
                        'stage': 'commit',
                        'source': 'hook_pre_commit',
                        'status': 'success',
                        'pathCount': 1,
                        'claimCount': 1,
                        'proofSetCount': 1,
                    }
                ),
                json.dumps(
                    {
                        'type': 'universal_gate.plan',
                        'stage': 'commit',
                        'source': 'hook_pre_commit',
                        'claimIds': ['proof-fabric'],
                        'principleIds': ['proof-first-quality'],
                        'proofSetIds': ['spec-deltas'],
                        'projectionIds': [],
                        'constructionSetIds': [],
                    }
                ),
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    args = SimpleNamespace(
        telemetry_path=telemetry_path,
        output_json=output_json,
        output_markdown=output_markdown,
    )

    code = module._run(args)  # noqa: SLF001

    assert code == 0
    assert json.loads(output_json.read_text(encoding='utf-8'))['summary']['run_count'] == 1
    assert '# Universal Gate Report' in output_markdown.read_text(encoding='utf-8')
