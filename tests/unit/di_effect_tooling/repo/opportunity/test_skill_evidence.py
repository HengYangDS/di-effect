"""Tests for skill opportunity evidence mining."""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path

import pytest

import di_effect_tooling.repo.opportunity.cli.command as opportunity_command
from di_effect_tooling.repo.opportunity.cli.command import build_skill_opportunity_report
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from tests._json import load_json_mapping_file
from tests._toml import write_toml_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _write_demo_skill(tmp_path: Path, *, skill_name: str = 'demo') -> None:
    skill_root = tmp_path / 'skills' / skill_name
    (skill_root / 'agents').mkdir(parents=True)
    (skill_root / 'SKILL.md').write_text(
        (
            '---\n'
            f'name: {skill_name}\n'
            'description: Demo skill. Use when validating skill evidence.\n'
            '---\n\n'
            '# Demo\n\n'
            '## References\n\n'
            'No bundled references.\n'
        ),
        encoding='utf-8',
    )
    (skill_root / 'agents' / 'interface.yaml').write_text(
        (
            'interface:\n'
            '  display_name: "Demo"\n'
            '  short_description: "Demo"\n'
            f'  default_prompt: "Use ${skill_name} to validate skill evidence."\n'
        ),
        encoding='utf-8',
    )
    write_toml_text_file(
        skill_root / 'agents' / 'interface.yaml.meta.toml',
        (
            'description = "Backend-neutral skill interface for demo skill."\n'
            'doc_type = "machine-config"\n'
            'last_validated = "2026-05-21"\n'
            'schema_ref = "resources/schema/docos/skill-interface.schema.json"\n'
        ),
    )


def _write_skill_contract(tmp_path: Path, *, skill_name: str = 'demo') -> None:
    policy_root = tmp_path / '.config' / 'tooling' / 'repo'
    policy_root.mkdir(parents=True, exist_ok=True)
    write_toml_text_file(
        policy_root / 'skill_activation_contracts.toml',
        (
            '[meta]\n'
            'version = 2\n'
            'updated = "2026-05-21"\n\n'
            '[coverage]\n'
            'required_roots = ["skills"]\n\n'
            '[[skill]]\n'
            f'name = "{skill_name}"\n'
            'priority = 10\n'
            'subject = "demo"\n'
            'operation = "govern"\n'
            'authority = "primary"\n'
            'lifecycle = "active"\n'
            'may_coactivate = []\n'
            'supports = []\n'
            'excludes = []\n'
            'intent_tokens = ["demo"]\n'
            'path_globs = ["skills/**"]\n'
            f'pre_reads = ["skills/{skill_name}/SKILL.md"]\n'
            'during_rules = ["test"]\n'
            'post_checks = ["test"]\n'
            'broadcast_targets = ["knowledge"]\n'
            'closure_artifacts = ["test"]\n'
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_skill_opportunity_report_classifies_routing_and_decay_meta_signals(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path)
    _write_skill_contract(tmp_path)
    evidence_root = tmp_path / 'var' / 'evidence' / 'run-1'
    evidence_root.mkdir(parents=True)
    (evidence_root / 'notes.md').write_text(
        'Routing correction: wrong skill triggered. Stale skill reference drift remains.',
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert [row['meta_skill_kind'] for row in rows] == ['evaluate', 'lifecycle']


def test_skill_opportunity_report_mines_chinese_skill_gap_markers(tmp_path: Path) -> None:
    _write_demo_skill(tmp_path)
    _write_skill_contract(tmp_path)
    fullwidth_colon = '\uff1a'
    evidence_root = tmp_path / 'var' / 'evidence' / 'run-1'
    evidence_root.mkdir(parents=True)
    (evidence_root / 'notes.md').write_text(
        f'用户纠偏{fullwidth_colon}需要技能{fullwidth_colon}di-effect-release-orchestration。',
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == [
        {
            'id': 'candidate:di-effect-release-orchestration:unmapped_skill_invocation',
            'skill': 'candidate:di-effect-release-orchestration',
            'issue': 'unmapped_skill_invocation',
            'severity': 45,
            'evidence': (
                '1 evidence source(s) mention unknown skill '
                '$di-effect-release-orchestration: var/evidence/run-1/notes.md'
            ),
            'category': 'evidence_new_skill',
            'source_count': 1,
            'sources': ['var/evidence/run-1/notes.md'],
        }
    ]


def test_skill_opportunity_report_mines_namespaced_skill_tokens(tmp_path: Path) -> None:
    _write_demo_skill(tmp_path)
    _write_skill_contract(tmp_path)
    evidence_root = tmp_path / 'var' / 'evidence' / 'run-1'
    evidence_root.mkdir(parents=True)
    (evidence_root / 'notes.md').write_text(
        'User correction: use $di-effect-release-orchestration for release closeout.',
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert [row['skill'] for row in rows] == ['candidate:di-effect-release-orchestration']


def test_skill_opportunity_report_normalizes_known_skill_shorthand(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path, skill_name='di-effect-quality-gate-triage')
    _write_skill_contract(tmp_path, skill_name='di-effect-quality-gate-triage')
    evidence_root = tmp_path / 'var' / 'evidence' / 'run-1'
    evidence_root.mkdir(parents=True)
    (evidence_root / 'notes.md').write_text(
        'User correction: missing skill: quality-gate-triage for local gate selection.',
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == []


def test_skill_opportunity_report_namespaces_bare_repo_skill_candidates(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path, skill_name='di-effect-demo')
    _write_skill_contract(tmp_path, skill_name='di-effect-demo')
    evidence_root = tmp_path / 'var' / 'evidence' / 'run-1'
    evidence_root.mkdir(parents=True)
    (evidence_root / 'notes.md').write_text(
        'User correction: missing skill: release-orchestration.',
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert [row['skill'] for row in rows] == ['candidate:di-effect-release-orchestration']


def test_skill_opportunity_report_normalizes_subject_first_known_skill_gap(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path, skill_name='di-effect-quality-gate-triage')
    _write_skill_contract(tmp_path, skill_name='di-effect-quality-gate-triage')
    evidence_root = tmp_path / 'var' / 'evidence' / 'run-1'
    evidence_root.mkdir(parents=True)
    (evidence_root / 'notes.md').write_text(
        'User correction: skill gap: quality-gate-triage for local gate selection.',
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == []


def test_skill_opportunity_report_mines_english_subject_first_skill_gap(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path, skill_name='di-effect-demo')
    _write_skill_contract(tmp_path, skill_name='di-effect-demo')
    evidence_root = tmp_path / 'var' / 'evidence' / 'run-1'
    evidence_root.mkdir(parents=True)
    (evidence_root / 'notes.md').write_text(
        'User correction: skill gap: release-orchestration.',
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert [row['skill'] for row in rows] == ['candidate:di-effect-release-orchestration']


def test_skill_opportunity_report_mines_chinese_subject_first_skill_gap(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path, skill_name='di-effect-demo')
    _write_skill_contract(tmp_path, skill_name='di-effect-demo')
    fullwidth_colon = '\uff1a'
    evidence_root = tmp_path / 'var' / 'evidence' / 'run-1'
    evidence_root.mkdir(parents=True)
    (evidence_root / 'notes.md').write_text(
        f'用户纠偏{fullwidth_colon}技能缺口{fullwidth_colon}release-orchestration。',
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert [row['skill'] for row in rows] == ['candidate:di-effect-release-orchestration']


def test_skill_opportunity_report_ignores_generic_shell_tokens(tmp_path: Path) -> None:
    _write_demo_skill(tmp_path)
    _write_skill_contract(tmp_path)
    evidence_root = tmp_path / 'var' / 'evidence' / 'run-1'
    evidence_root.mkdir(parents=True)
    (evidence_root / 'notes.md').write_text(
        'Command note: set $path, $provider, and $branch before rerunning skill proof.',
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == [
        {
            'id': 'candidate:meta:evaluate:meta_skill_evidence',
            'skill': 'candidate:meta:evaluate',
            'issue': 'meta_skill_evidence',
            'severity': 50,
            'evidence': (
                '1 evidence source(s) mention meta-skill signal evaluate: '
                'var/evidence/run-1/notes.md'
            ),
            'category': 'evidence_meta_skill',
            'source_count': 1,
            'sources': ['var/evidence/run-1/notes.md'],
            'meta_skill_kind': 'evaluate',
        }
    ]


def test_skill_opportunity_report_classifies_chinese_meta_skill_signals(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path)
    _write_skill_contract(tmp_path)
    fullwidth_colon = '\uff1a'
    evidence_root = tmp_path / 'var' / 'evidence' / 'run-1'
    evidence_root.mkdir(parents=True)
    (evidence_root / 'notes.md').write_text(
        (
            f'元技能{fullwidth_colon}skill-proof-harness。\n'
            '多技能组合出现技能冲突, 路由错了且触发错误。\n'
            '技能过时并有引用漂移; 技能清单需要结构化技能; 技能供应链和提示注入风险。'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert [row['meta_skill_kind'] for row in rows] == [
        'compose',
        'evaluate',
        'lifecycle',
        'represent',
        'safety',
        'skill-proof-harness',
    ]


def test_skill_opportunity_report_classifies_skill_discovery_gap_as_evaluate(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path)
    _write_skill_contract(tmp_path)
    evidence_root = tmp_path / 'var' / 'evidence' / 'run-1'
    evidence_root.mkdir(parents=True)
    (evidence_root / 'notes.md').write_text(
        (
            'New skill discovery still has gaps; self-discovery needs stronger evidence.\n'
            '新skills发现仍然有缺口, 自我发现不能只靠聊天记忆.'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == [
        {
            'id': 'candidate:meta:evaluate:meta_skill_evidence',
            'skill': 'candidate:meta:evaluate',
            'issue': 'meta_skill_evidence',
            'severity': 50,
            'evidence': (
                '1 evidence source(s) mention meta-skill signal evaluate: '
                'var/evidence/run-1/notes.md'
            ),
            'category': 'evidence_meta_skill',
            'source_count': 1,
            'sources': ['var/evidence/run-1/notes.md'],
            'meta_skill_kind': 'evaluate',
        }
    ]


def test_skill_opportunity_report_mines_hook_timing_budget_as_evaluate(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path)
    _write_skill_contract(tmp_path)
    events_root = tmp_path / 'var' / 'reports' / 'hooks'
    events_root.mkdir(parents=True)
    (events_root / 'pre-push.events.jsonl').write_text(
        (
            '{"event": "pre_push_hook", "budget_exceeded": false, '
            '"budget_violations": []}\n'
            '{"event": "pre_push_hook", "budget_exceeded": true, '
            '"budget_violations": ["serial_steps=182.32s > budget=120.00s"]}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == [
        {
            'id': 'candidate:meta:evaluate:meta_skill_evidence',
            'skill': 'candidate:meta:evaluate',
            'issue': 'meta_skill_evidence',
            'severity': 50,
            'evidence': (
                '1 evidence source(s) mention meta-skill signal evaluate: '
                'var/reports/hooks/pre-push.events.jsonl; source details: '
                'var/reports/hooks/pre-push.events.jsonl => budget_violations: '
                'serial_steps=182.32s > budget=120.00s'
            ),
            'category': 'evidence_meta_skill',
            'source_count': 1,
            'sources': ['var/reports/hooks/pre-push.events.jsonl'],
            'meta_skill_kind': 'evaluate',
            'source_details': {
                'var/reports/hooks/pre-push.events.jsonl': (
                    'budget_violations: serial_steps=182.32s > budget=120.00s'
                )
            },
        }
    ]


def test_skill_opportunity_report_ignores_hook_timing_without_budget_overrun(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path)
    _write_skill_contract(tmp_path)
    events_root = tmp_path / 'var' / 'reports' / 'hooks'
    events_root.mkdir(parents=True)
    (events_root / 'pre-push.events.jsonl').write_text(
        '{"event": "pre_push_hook", "budget_exceeded": false, "budget_violations": []}\n',
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == []


def test_skill_opportunity_report_ignores_closed_hook_timing_budget_overrun(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path)
    _write_skill_contract(tmp_path)
    events_root = tmp_path / 'var' / 'reports' / 'hooks'
    events_root.mkdir(parents=True)
    (events_root / 'pre-push.events.jsonl').write_text(
        (
            '{"event": "pre_push_hook", "budget_exceeded": true, '
            '"budget_violations": ["serial_steps=182.32s > budget=120.00s"]}\n'
            '{"event": "pre_push_hook", "budget_exceeded": false, '
            '"budget_violations": []}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == []


def test_skill_opportunity_report_routes_remote_ci_scheduler_residual_to_existing_skill(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    _write_skill_contract(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    events_root = tmp_path / 'var' / 'evidence' / 'ci'
    events_root.mkdir(parents=True)
    (events_root / 'remote-pipelines.events.jsonl').write_text(
        (
            '{"event": "remote_ci_pipeline_observation", "provider": "gitlab", '
            '"pipeline_id": 1997, "ref": "master", '
            '"sha": "a764c4ec2810794293001a19449edf77d10036ca", '
            '"status": "created", "retry_required": true, '
            '"age_seconds": 901, "recovery_action": "retry"}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == [
        {
            'id': ('di-effect-ci-runtime-parity-diagnosis:ci_runtime_residual_evidence'),
            'skill': 'di-effect-ci-runtime-parity-diagnosis',
            'issue': 'ci_runtime_residual_evidence',
            'severity': 40,
            'evidence': (
                '1 evidence source(s) mention ci-runtime-parity residual: '
                'var/evidence/ci/remote-pipelines.events.jsonl; source details: '
                'var/evidence/ci/remote-pipelines.events.jsonl => '
                'remote_ci_scheduler_residual: provider=gitlab; pipeline_id=1997; '
                'ref=master; status=created; retry_required=True; age_seconds=901; '
                'recovery_action=retry; sha=a764c4ec2810'
            ),
            'category': 'evidence_existing_skill',
            'source_count': 1,
            'sources': ['var/evidence/ci/remote-pipelines.events.jsonl'],
            'source_details': {
                'var/evidence/ci/remote-pipelines.events.jsonl': (
                    'remote_ci_scheduler_residual: provider=gitlab; pipeline_id=1997; '
                    'ref=master; status=created; retry_required=True; age_seconds=901; '
                    'recovery_action=retry; sha=a764c4ec2810'
                )
            },
        }
    ]


def test_skill_opportunity_report_routes_remote_ci_created_residual_from_timestamps(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    _write_skill_contract(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    events_root = tmp_path / 'var' / 'evidence' / 'ci'
    events_root.mkdir(parents=True)
    (events_root / 'remote-pipelines.events.jsonl').write_text(
        (
            '{"event": "remote_ci_pipeline_observation", "provider": "gitlab", '
            '"pipeline_id": 2003, "ref": "dev", '
            '"sha": "e9f8dc91ad7636cf5b47e5ef6cdab63d1029c701", '
            '"status": "created", "created_at": "2026-05-25T13:51:42Z", '
            '"observed_at": "2026-05-25T14:01:42Z", '
            '"recovery_action": "api-create-same-ref", '
            '"recovered_status": "created"}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == [
        {
            'id': ('di-effect-ci-runtime-parity-diagnosis:ci_runtime_residual_evidence'),
            'skill': 'di-effect-ci-runtime-parity-diagnosis',
            'issue': 'ci_runtime_residual_evidence',
            'severity': 40,
            'evidence': (
                '1 evidence source(s) mention ci-runtime-parity residual: '
                'var/evidence/ci/remote-pipelines.events.jsonl; source details: '
                'var/evidence/ci/remote-pipelines.events.jsonl => '
                'remote_ci_scheduler_residual: provider=gitlab; pipeline_id=2003; '
                'ref=dev; status=created; recovery_action=api-create-same-ref; '
                'recovered_status=created; age_seconds=600; sha=e9f8dc91ad76'
            ),
            'category': 'evidence_existing_skill',
            'source_count': 1,
            'sources': ['var/evidence/ci/remote-pipelines.events.jsonl'],
            'source_details': {
                'var/evidence/ci/remote-pipelines.events.jsonl': (
                    'remote_ci_scheduler_residual: provider=gitlab; pipeline_id=2003; '
                    'ref=dev; status=created; recovery_action=api-create-same-ref; '
                    'recovered_status=created; age_seconds=600; sha=e9f8dc91ad76'
                )
            },
        }
    ]


def test_skill_opportunity_report_routes_remote_ci_runtime_residual_to_existing_skill(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    _write_skill_contract(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    events_root = tmp_path / 'var' / 'evidence' / 'ci'
    events_root.mkdir(parents=True)
    (events_root / 'remote-pipelines.events.jsonl').write_text(
        (
            '{"event": "remote_ci_job_observation", "provider": "gitlab", '
            '"pipeline_id": 2010, "job_id": 16136, "job_name": "policy", '
            '"stage": "policy", "ref": "dev", '
            '"sha": "b87e9ebbcec915c91625051598429fc3fd753be1", '
            '"status": "failed", "failure_category": "dependency_fetch", '
            '"dependency_source": "pypi", "failure_pattern": "ReadTimeoutError", '
            '"retry_required": true, "recovery_action": "job-retry", '
            '"log_excerpt": "pip install mcp>=1.27.0 timed out"}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == [
        {
            'id': ('di-effect-ci-runtime-parity-diagnosis:ci_runtime_residual_evidence'),
            'skill': 'di-effect-ci-runtime-parity-diagnosis',
            'issue': 'ci_runtime_residual_evidence',
            'severity': 40,
            'evidence': (
                '1 evidence source(s) mention ci-runtime-parity residual: '
                'var/evidence/ci/remote-pipelines.events.jsonl; source details: '
                'var/evidence/ci/remote-pipelines.events.jsonl => '
                'remote_ci_runtime_residual: provider=gitlab; pipeline_id=2010; '
                'job_id=16136; job_name=policy; stage=policy; ref=dev; status=failed; '
                'failure_category=dependency_fetch; dependency_source=pypi; '
                'failure_pattern=ReadTimeoutError; retry_required=True; '
                'recovery_action=job-retry; sha=b87e9ebbcec9; '
                'log_excerpt=pip install mcp>=1.27.0 timed out'
            ),
            'category': 'evidence_existing_skill',
            'source_count': 1,
            'sources': ['var/evidence/ci/remote-pipelines.events.jsonl'],
            'source_details': {
                'var/evidence/ci/remote-pipelines.events.jsonl': (
                    'remote_ci_runtime_residual: provider=gitlab; pipeline_id=2010; '
                    'job_id=16136; job_name=policy; stage=policy; ref=dev; status=failed; '
                    'failure_category=dependency_fetch; dependency_source=pypi; '
                    'failure_pattern=ReadTimeoutError; retry_required=True; '
                    'recovery_action=job-retry; sha=b87e9ebbcec9; '
                    'log_excerpt=pip install mcp>=1.27.0 timed out'
                )
            },
        }
    ]


def test_skill_opportunity_report_reads_large_remote_ci_jsonl_tail(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    _write_skill_contract(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    events_root = tmp_path / 'var' / 'evidence' / 'ci'
    events_root.mkdir(parents=True)
    filler = ''.join(
        '{"event": "remote_ci_job_observation", "provider": "gitlab", '
        f'"job_id": {index}, "status": "success", "padding": "' + ('x' * 160) + '"}\n'
        for index in range(1300)
    )
    (events_root / 'remote-pipelines.events.jsonl').write_text(
        filler
        + (
            '{"event": "remote_ci_job_observation", "provider": "gitlab", '
            '"pipeline_id": 2012, "job_id": 16161, "job_name": "policy", '
            '"status": "failed", "failure_category": "pypi_timeout", '
            '"dependency_source": "pypi", "failure_pattern": "ReadTimeoutError"}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert len(rows) == 1
    assert rows[0]['skill'] == 'di-effect-ci-runtime-parity-diagnosis'
    assert 'failure_category=pypi_timeout' in str(rows[0]['evidence'])


def test_skill_opportunity_report_routes_remote_ci_mcp_smoke_timeout_to_existing_skill(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    _write_skill_contract(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    events_root = tmp_path / 'var' / 'evidence' / 'ci'
    events_root.mkdir(parents=True)
    (events_root / 'remote-pipelines.events.jsonl').write_text(
        (
            '{"event": "remote_ci_job_observation", "provider": "gitlab", '
            '"pipeline_id": 2010, "job_id": 16150, "job_name": "policy", '
            '"stage": "policy", "ref": "dev", '
            '"sha": "b87e9ebbcec915c91625051598429fc3fd753be1", '
            '"status": "failed", "failure_category": "mcp_smoke_timeout", '
            '"failure_pattern": "openspec call_tool timed out after 60s", '
            '"log_excerpt": "MCP smoke openspec detail: unhandled errors in a TaskGroup"}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == [
        {
            'id': ('di-effect-ci-runtime-parity-diagnosis:ci_runtime_residual_evidence'),
            'skill': 'di-effect-ci-runtime-parity-diagnosis',
            'issue': 'ci_runtime_residual_evidence',
            'severity': 40,
            'evidence': (
                '1 evidence source(s) mention ci-runtime-parity residual: '
                'var/evidence/ci/remote-pipelines.events.jsonl; source details: '
                'var/evidence/ci/remote-pipelines.events.jsonl => '
                'remote_ci_runtime_residual: provider=gitlab; pipeline_id=2010; '
                'job_id=16150; job_name=policy; stage=policy; ref=dev; status=failed; '
                'failure_category=mcp_smoke_timeout; '
                'failure_pattern=openspec call_tool timed out after 60s; '
                'sha=b87e9ebbcec9; '
                'log_excerpt=MCP smoke openspec detail: unhandled errors in a TaskGroup'
            ),
            'category': 'evidence_existing_skill',
            'source_count': 1,
            'sources': ['var/evidence/ci/remote-pipelines.events.jsonl'],
            'source_details': {
                'var/evidence/ci/remote-pipelines.events.jsonl': (
                    'remote_ci_runtime_residual: provider=gitlab; pipeline_id=2010; '
                    'job_id=16150; job_name=policy; stage=policy; ref=dev; status=failed; '
                    'failure_category=mcp_smoke_timeout; '
                    'failure_pattern=openspec call_tool timed out after 60s; '
                    'sha=b87e9ebbcec9; '
                    'log_excerpt=MCP smoke openspec detail: unhandled errors in a TaskGroup'
                )
            },
        }
    ]


def test_skill_opportunity_report_ignores_closed_remote_ci_runtime_residual(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    _write_skill_contract(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    events_root = tmp_path / 'var' / 'evidence' / 'ci'
    events_root.mkdir(parents=True)
    (events_root / 'remote-pipelines.events.jsonl').write_text(
        (
            '{"event": "remote_ci_job_observation", "provider": "gitlab", '
            '"pipeline_id": 2010, "job_id": 16136, "job_name": "policy", '
            '"status": "failed", "failure_category": "dependency_fetch"}\n'
            '{"event": "remote_ci_job_observation", "provider": "gitlab", '
            '"pipeline_id": 2010, "job_id": 16152, "job_name": "policy", '
            '"status": "success", "recovered_status": "success"}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == []


def test_skill_opportunity_report_ignores_remote_ci_created_without_stuck_age(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    _write_skill_contract(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    events_root = tmp_path / 'var' / 'evidence' / 'ci'
    events_root.mkdir(parents=True)
    (events_root / 'remote-pipelines.events.jsonl').write_text(
        (
            '{"event": "remote_ci_pipeline_observation", "provider": "gitlab", '
            '"pipeline_id": 2003, "ref": "dev", "status": "created"}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == []


def test_skill_opportunity_report_ignores_closed_remote_ci_scheduler_residual(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    _write_skill_contract(tmp_path, skill_name='di-effect-ci-runtime-parity-diagnosis')
    events_root = tmp_path / 'var' / 'evidence' / 'ci'
    events_root.mkdir(parents=True)
    (events_root / 'remote-pipelines.events.jsonl').write_text(
        (
            '{"event": "remote_ci_pipeline_observation", "provider": "gitlab", '
            '"pipeline_id": 1997, "ref": "master", "status": "created", '
            '"retry_required": true, "recovery_action": "retry"}\n'
            '{"event": "remote_ci_pipeline_observation", "provider": "gitlab", '
            '"pipeline_id": 1998, "ref": "master", "status": "success", '
            '"retry_required": false, "manual_retry_required": false}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == []


def test_skill_opportunity_report_ignores_nested_hook_timing_token(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path)
    _write_skill_contract(tmp_path)
    events_root = tmp_path / 'var' / 'reports' / 'hooks'
    events_root.mkdir(parents=True)
    (events_root / 'pre-push.events.jsonl').write_text(
        (
            '{"event": "pre_push_hook", "budget_exceeded": false, '
            '"diagnostic": {"budget_exceeded": true}}\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == []


def test_skill_opportunity_report_ignores_generated_policy_evidence(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path)
    _write_skill_contract(tmp_path)
    evidence_root = tmp_path / 'var' / 'evidence' / 'fast_cached'
    evidence_root.mkdir(parents=True)
    (evidence_root / 'governance-facts-1.json').write_text(
        (
            '{"activation_obligations": ["run targeted skill opportunity tests", '
            '"run skill proof"], "note": "new skill discovery still has gaps"}'
        ),
        encoding='utf-8',
    )
    (evidence_root / 'manifest.json').write_text(
        '{"summary": "skill proof completed"}',
        encoding='utf-8',
    )
    (evidence_root / 'policy-gates.log').write_text(
        'skill proof and self-discovery evidence appeared in a generated policy log',
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == []


def test_skill_scan_runner_writes_history_snapshot(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_demo_skill(tmp_path)
    _write_skill_contract(tmp_path)
    monkeypatch.setattr(opportunity_command, 'repo_root', lambda: tmp_path)

    exit_code = opportunity_command._run_skill_scan(
        RuntimeNamespace(
            skills_root=Path('skills'),
            output=Path('var/artifacts/skills/opportunities.json'),
            markdown_output=Path('var/artifacts/skills/opportunities.md'),
            check=False,
        )
    )

    assert exit_code == 0
    latest_path = tmp_path / 'var' / 'artifacts' / 'skills' / 'opportunities.json'
    history_files = sorted((latest_path.parent / 'history').glob('opportunities_*.json'))
    assert len(history_files) == 1
    assert load_json_mapping_file(history_files[0]) == load_json_mapping_file(latest_path)


def test_skill_scan_check_does_not_write_history_snapshot(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_demo_skill(tmp_path)
    _write_skill_contract(tmp_path)
    monkeypatch.setattr(opportunity_command, 'repo_root', lambda: tmp_path)
    args = RuntimeNamespace(
        skills_root=Path('skills'),
        output=Path('var/artifacts/skills/opportunities.json'),
        markdown_output=Path('var/artifacts/skills/opportunities.md'),
        check=False,
    )
    assert opportunity_command._run_skill_scan(args) == 0
    history_root = tmp_path / 'var' / 'artifacts' / 'skills' / 'history'
    shutil.rmtree(history_root)

    exit_code = opportunity_command._run_skill_scan(
        RuntimeNamespace(
            skills_root=Path('skills'),
            output=Path('var/artifacts/skills/opportunities.json'),
            markdown_output=Path('var/artifacts/skills/opportunities.md'),
            check=True,
        )
    )

    assert exit_code == 0
    assert not history_root.exists()
