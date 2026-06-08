"""Tests for skill evidence storage audit posture."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import cast

from di_effect_tooling.repo.opportunity.cli.command import build_skill_opportunity_report
from di_effect_tooling.repo.opportunity.evidence.storage import (
    render_skill_evidence_storage_markdown_lines,
)
from tests._json import write_jsonl_documents_file
from tests.unit.di_effect_tooling.repo.opportunity.skill_evidence_fixtures import write_demo_skill
from tests.unit.di_effect_tooling.repo.opportunity.skill_evidence_fixtures import (
    write_skill_contract,
)

# ============================================================================
# Tests
# ============================================================================


def test_skill_report_audits_large_chronicle_as_bounded_stream(tmp_path: Path) -> None:
    write_demo_skill(tmp_path)
    write_skill_contract(tmp_path)
    write_jsonl_documents_file(
        tmp_path / 'var' / 'system' / 'chronicle.jsonl',
        (
            {'type': 'kernel.chronicle', 'payload': {'message': 'routine', 'blob': 'x' * 1200}}
            for _index in range(900)
        ),
        ensure_parent=True,
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    assert payload['opportunity_count'] == 0
    storage = cast('dict[str, object]', payload['evidence_storage'])
    assert isinstance(storage, dict)
    assert storage['large_jsonl_count'] == 1
    assert storage['projection_candidate_count'] == 0
    assert storage['tail_sample_rows'] == 200
    assert storage['tail_sample_byte_limit'] == 200_000
    assert 'orjson may only enter' in str(storage['parser_policy'])
    assert 'append-only facts' in str(storage['storage_policy'])
    rendered_storage = '\n'.join(render_skill_evidence_storage_markdown_lines(storage))
    assert '- Tail sample row limit: 200' in rendered_storage
    assert '- Tail sample byte limit: 200000' in rendered_storage
    largest_jsonl = cast('list[dict[str, object]]', storage['largest_jsonl'])
    first_row = largest_jsonl[0]
    assert first_row['path'] == 'var/system/chronicle.jsonl'
    assert first_row['status'] == 'bounded'
    assert first_row['storage_role'] == 'chronicle_fact_stream'
    assert str(first_row['query_strategy']).startswith('row+byte-bounded')
    assert first_row['size_class'] == '>=1MB'
    assert first_row['tail_sample_window'] == 'byte_limited'
    assert 'bytes' not in first_row
    assert 'tail_sample_bytes' not in first_row
    assert 'byte_limited (<1MB)' in rendered_storage


def test_skill_report_routes_large_unclassified_evidence_stream_to_existing_owner(
    tmp_path: Path,
) -> None:
    write_demo_skill(tmp_path)
    write_skill_contract(tmp_path)
    write_jsonl_documents_file(
        tmp_path / 'var' / 'evidence' / 'run-1' / 'raw.events.jsonl',
        ({'event': 'runtime_fact', 'payload': 'x' * 1200} for _index in range(900)),
        ensure_parent=True,
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = cast('list[dict[str, object]]', payload['opportunities'])
    assert isinstance(rows, list)
    assert len(rows) == 1
    row = rows[0]
    assert row['id'] == (
        'di-effect-skill-portfolio-governance:evidence_storage_projection_candidate'
    )
    assert row['skill'] == 'di-effect-skill-portfolio-governance'
    assert row['issue'] == 'evidence_storage_projection_candidate'
    assert row['category'] == 'evidence_existing_skill'
    assert row['source_count'] == 1
    assert row['sources'] == ['var/evidence/run-1/raw.events.jsonl']
    assert 'bounded reader, compaction, or query projection' in str(row['evidence'])
    assert 'var/evidence/run-1/raw.events.jsonl bytes=' in str(row['evidence'])
    assert 'tail_sample_bytes=' in str(row['evidence'])
    assert 'no approved bounded reader or projection is declared' in str(row['evidence'])
    source_details = cast('dict[str, object]', row['source_details'])
    assert isinstance(source_details, dict)
    detail = source_details['var/evidence/run-1/raw.events.jsonl']
    assert str(detail).startswith('bytes=')
    assert 'tail_sample_bytes=' in str(detail)
    assert 'query_strategy=unknown; no approved bounded reader or projection is declared' in str(
        detail
    )
    storage = cast('dict[str, object]', payload['evidence_storage'])
    assert isinstance(storage, dict)
    assert storage['projection_candidate_count'] == 1
    largest_jsonl = cast('list[dict[str, object]]', storage['largest_jsonl'])
    assert largest_jsonl[0]['status'] == 'projection_candidate'
    assert isinstance(largest_jsonl[0]['bytes'], int)
    assert largest_jsonl[0]['tail_sample_window'] == 'byte_limited'
    assert isinstance(largest_jsonl[0]['tail_sample_bytes'], int)


def test_skill_report_keeps_bounded_stream_append_posture_stable(tmp_path: Path) -> None:
    write_demo_skill(tmp_path)
    write_skill_contract(tmp_path)
    timing_path = tmp_path / 'var' / 'reports' / 'quality' / 'policy-step-timings.jsonl'
    write_jsonl_documents_file(
        timing_path,
        ({'step': 'policy', 'duration': index} for index in range(2)),
        ensure_parent=True,
    )

    before = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))[
        'evidence_storage'
    ]
    write_jsonl_documents_file(
        timing_path,
        ({'step': 'policy', 'duration': index, 'detail': 'x' * 64} for index in range(900)),
        ensure_parent=True,
    )
    after = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))[
        'evidence_storage'
    ]

    assert before == after


def test_skill_report_keeps_bounded_stream_order_stable_across_small_appends(
    tmp_path: Path,
) -> None:
    write_demo_skill(tmp_path)
    write_skill_contract(tmp_path)
    pre_commit_path = tmp_path / 'var' / 'reports' / 'hooks' / 'pre-commit.events.jsonl'
    remote_ci_path = tmp_path / 'var' / 'evidence' / 'ci' / 'remote-pipelines.events.jsonl'
    write_jsonl_documents_file(
        pre_commit_path,
        ({'hook': 'pre-commit', 'payload': 'x' * 400} for _index in range(20)),
        ensure_parent=True,
    )
    write_jsonl_documents_file(
        remote_ci_path,
        ({'pipeline': 'dev', 'payload': 'x'} for _index in range(1)),
        ensure_parent=True,
    )

    before = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))[
        'evidence_storage'
    ]
    write_jsonl_documents_file(
        remote_ci_path,
        ({'pipeline': 'dev', 'payload': 'x' * 500} for _index in range(50)),
        ensure_parent=True,
    )
    after = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))[
        'evidence_storage'
    ]

    assert before == after
    storage = cast('dict[str, object]', before)
    largest_jsonl = cast('list[dict[str, object]]', storage['largest_jsonl'])
    assert [row['path'] for row in largest_jsonl] == [
        'var/evidence/ci/remote-pipelines.events.jsonl',
        'var/reports/hooks/pre-commit.events.jsonl',
    ]


def test_skill_report_classifies_nested_mcp_smoke_events_as_bounded_stream(
    tmp_path: Path,
) -> None:
    write_demo_skill(tmp_path)
    write_skill_contract(tmp_path)
    write_jsonl_documents_file(
        tmp_path / 'var' / 'tools' / 'mcp' / 'control_plane_smoke' / 'mcp_servers' / 'events.jsonl',
        ({'event': 'mcp_server_observation', 'payload': 'x' * 1200} for _index in range(900)),
        ensure_parent=True,
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    assert payload['opportunity_count'] == 0
    storage = cast('dict[str, object]', payload['evidence_storage'])
    assert isinstance(storage, dict)
    assert storage['large_jsonl_count'] == 1
    assert storage['projection_candidate_count'] == 0
    largest_jsonl = cast('list[dict[str, object]]', storage['largest_jsonl'])
    first_row = largest_jsonl[0]
    assert first_row['path'] == 'var/tools/mcp/control_plane_smoke/mcp_servers/events.jsonl'
    assert first_row['status'] == 'bounded'
    assert first_row['storage_role'] == 'mcp_event_fact_stream'
    assert first_row['query_strategy'] == 'row+byte-bounded MCP service-evidence readers'
    assert first_row['tail_sample_window'] == 'byte_limited'
    assert 'bytes' not in first_row
    assert 'tail_sample_bytes' not in first_row


def test_skill_report_does_not_whitelist_control_plane_server_runtime_events(
    tmp_path: Path,
) -> None:
    write_demo_skill(tmp_path)
    write_skill_contract(tmp_path)
    write_jsonl_documents_file(
        tmp_path / 'var' / 'tools' / 'control_plane' / 'mcp_servers' / 'events.jsonl',
        (
            {
                'event': 'server_started',
                'kind': 'di-effect.mcp-server-runtime',
                'payload': 'x' * 1200,
            }
            for _index in range(900)
        ),
        ensure_parent=True,
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = cast('list[dict[str, object]]', payload['opportunities'])
    assert len(rows) == 1
    assert rows[0]['id'] == (
        'di-effect-skill-portfolio-governance:evidence_storage_projection_candidate'
    )
    assert rows[0]['sources'] == ['var/tools/control_plane/mcp_servers/events.jsonl']
    assert 'no approved bounded reader or projection is declared' in str(rows[0]['evidence'])
    storage = cast('dict[str, object]', payload['evidence_storage'])
    largest_jsonl = cast('list[dict[str, object]]', storage['largest_jsonl'])
    first_row = largest_jsonl[0]
    assert first_row['path'] == 'var/tools/control_plane/mcp_servers/events.jsonl'
    assert first_row['status'] == 'projection_candidate'
    assert first_row['storage_role'] == 'unclassified_evidence_stream'
    assert first_row['tail_sample_window'] == 'byte_limited'
    assert first_row['query_strategy'] == (
        'unknown; no approved bounded reader or projection is declared'
    )
