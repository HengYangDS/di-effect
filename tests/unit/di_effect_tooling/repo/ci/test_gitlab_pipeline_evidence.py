"""Tests for GitLab pipeline evidence capture."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Protocol

import pytest

import di_effect_tooling.repo.ci.evidence.gitlab_pipelines as gitlab_pipelines
from di_effect_tooling.repo.opportunity.evidence.remote_ci import (
    remote_ci_unresolved_runtime_residual_detail_from_rows,
)
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Private Helpers
# ============================================================================


class _CommandConfig(Protocol):
    cwd: Path | None


# ============================================================================
# Tests
# ============================================================================


def test_gitlab_pipeline_api_endpoints_build_ref_queries() -> None:
    endpoints = gitlab_pipelines.gitlab_pipeline_api_endpoints(
        project='group/project',
        pipeline_ids=(),
        refs=('dev', 'master'),
        per_page=8,
    )

    assert endpoints == (
        'projects/group%2Fproject/pipelines?per_page=8&ref=dev',
        'projects/group%2Fproject/pipelines?per_page=8&ref=master',
    )


def test_gitlab_pipeline_api_endpoints_prefer_explicit_pipeline_ids() -> None:
    endpoints = gitlab_pipelines.gitlab_pipeline_api_endpoints(
        project='389',
        pipeline_ids=('2037', '2038'),
        refs=('dev',),
        per_page=8,
    )

    assert endpoints == (
        'projects/389/pipelines/2037',
        'projects/389/pipelines/2038',
    )


def test_gitlab_job_api_endpoints_encode_project_and_ids() -> None:
    assert (
        gitlab_pipelines.gitlab_pipeline_jobs_api_endpoint(
            project='group/project',
            pipeline_id=2059,
        )
        == 'projects/group%2Fproject/pipelines/2059/jobs?per_page=100'
    )
    assert (
        gitlab_pipelines.gitlab_job_trace_api_endpoint(project='group/project', job_id=16818)
        == 'projects/group%2Fproject/jobs/16818/trace'
    )


def test_gitlab_job_api_endpoint_can_include_retried_jobs() -> None:
    assert (
        gitlab_pipelines.gitlab_pipeline_jobs_api_endpoint(
            project='group/project',
            pipeline_id=2059,
            include_retried=True,
        )
        == 'projects/group%2Fproject/pipelines/2059/jobs?per_page=100&include_retried=true'
    )


def test_gitlab_pipeline_observation_rows_normalize_success_payload() -> None:
    rows = gitlab_pipelines.gitlab_pipeline_observation_rows(
        [
            {
                'id': 2037,
                'ref': 'dev',
                'sha': '30dcfaba29d11c2734c3d04c99d7cad0278cec9b',
                'status': 'success',
                'source': 'push',
                'created_at': '2026-05-26T13:43:40.928Z',
                'updated_at': '2026-05-26T13:54:45.585Z',
                'web_url': 'http://gitlab.example/pipelines/2037',
            }
        ],
        observed_at='2026-05-26T14:00:00Z',
    )

    assert rows == [
        {
            'event': 'remote_ci_pipeline_observation',
            'provider': 'gitlab',
            'observed_at': '2026-05-26T14:00:00Z',
            'pipeline_id': 2037,
            'ref': 'dev',
            'sha': '30dcfaba29d11c2734c3d04c99d7cad0278cec9b',
            'status': 'success',
            'source': 'push',
            'created_at': '2026-05-26T13:43:40.928Z',
            'updated_at': '2026-05-26T13:54:45.585Z',
            'web_url': 'http://gitlab.example/pipelines/2037',
            'recovered_status': 'success',
        }
    ]


def test_gitlab_job_observation_rows_preserve_pipeline_context() -> None:
    rows = gitlab_pipelines.gitlab_job_observation_rows(
        [
            {
                'id': 16818,
                'name': 'precommit',
                'stage': 'policy',
                'status': 'failed',
                'duration': 134.38444,
                'queued_duration': 125.035865,
                'failure_reason': 'script_failure',
                'web_url': 'http://gitlab.example/jobs/16818',
            }
        ],
        pipeline_context={
            'pipeline_id': 2059,
            'ref': 'master',
            'sha': '5fb70bd4565b7ef93ec34c967bc8745e220abde0',
        },
        observed_at='2026-05-27T06:45:00Z',
    )

    assert rows == [
        {
            'event': 'remote_ci_job_observation',
            'provider': 'gitlab',
            'observed_at': '2026-05-27T06:45:00Z',
            'pipeline_id': 2059,
            'ref': 'master',
            'sha': '5fb70bd4565b7ef93ec34c967bc8745e220abde0',
            'job_id': 16818,
            'job_name': 'precommit',
            'stage': 'policy',
            'status': 'failed',
            'duration': 134.38444,
            'queued_duration': 125.035865,
            'failure_reason': 'script_failure',
            'web_url': 'http://gitlab.example/jobs/16818',
        }
    ]


def test_gitlab_failed_job_trace_classifies_pip_incomplete_read() -> None:
    fields = gitlab_pipelines.gitlab_failed_job_trace_residual_fields(
        '\n'.join(
            (
                'Collecting ruamel.yaml>=0.15',
                "pip._vendor.urllib3.exceptions.ProtocolError: ('Connection broken: "
                "IncompleteRead(5512 bytes read, 11443 more expected)', IncompleteRead(...))",
            )
        )
    )

    assert fields == {
        'failure_pattern': 'IncompleteRead',
        'retry_required': True,
        'recovery_action': 'job-retry',
        'log_excerpt': (
            "pip._vendor.urllib3.exceptions.ProtocolError: ('Connection broken: "
            "IncompleteRead(5512 bytes read, 11443 more expected)', IncompleteRead(...))"
        ),
        'failure_category': 'dependency_fetch',
        'dependency_source': 'pypi',
    }


def test_gitlab_pipeline_evidence_command_appends_rows(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observed: dict[str, object] = {}
    appended: list[tuple[Path, str, dict[str, object]]] = []

    def fake_repo_root() -> Path:
        return tmp_path

    def fake_run_command(command: list[str], *, config: _CommandConfig) -> SimpleNamespace:
        observed['command'] = command
        observed['cwd'] = config.cwd
        return SimpleNamespace(
            returncode=0,
            stdout=(
                '[{"id":2038,"ref":"master","sha":"30dcfaba29d11c2734c3d04c99d7cad0278cec9b",'
                '"status":"success","source":"push"}]'
            ),
            stderr='',
        )

    def fake_append(root: Path, output_path: str, payload: dict[str, object]) -> Path:
        appended.append((root, output_path, payload))
        return root / output_path

    monkeypatch.setattr(gitlab_pipelines, 'repo_root', fake_repo_root)
    monkeypatch.setattr(gitlab_pipelines, 'run_command', fake_run_command)
    monkeypatch.setattr(gitlab_pipelines, 'append_jsonl_mapping_output', fake_append)
    monkeypatch.setattr(gitlab_pipelines, '_utc_timestamp', lambda: '2026-05-26T14:00:00Z')

    exit_code = gitlab_pipelines.run(
        RuntimeNamespace(
            project='389',
            pipeline_id=[],
            ref=['master'],
            per_page=1,
            output='var/evidence/ci/remote-pipelines.events.jsonl',
            dry_run=False,
        )
    )

    assert exit_code == 0
    assert observed == {
        'command': ['glab', 'api', 'projects/389/pipelines?per_page=1&ref=master'],
        'cwd': tmp_path,
    }
    assert appended == [
        (
            tmp_path,
            'var/evidence/ci/remote-pipelines.events.jsonl',
            {
                'event': 'remote_ci_pipeline_observation',
                'provider': 'gitlab',
                'observed_at': '2026-05-26T14:00:00Z',
                'pipeline_id': 2038,
                'ref': 'master',
                'sha': '30dcfaba29d11c2734c3d04c99d7cad0278cec9b',
                'status': 'success',
                'source': 'push',
                'recovered_status': 'success',
            },
        )
    ]


def test_gitlab_pipeline_evidence_command_appends_failed_job_trace_rows(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observed_commands: list[list[str]] = []
    appended: list[dict[str, object]] = []

    def fake_repo_root() -> Path:
        return tmp_path

    def fake_run_command(command: list[str], *, config: _CommandConfig) -> SimpleNamespace:
        assert config.cwd == tmp_path
        observed_commands.append(command)
        endpoint = command[-1]
        if endpoint == 'projects/389/pipelines?per_page=1&ref=master':
            stdout = (
                '[{"id":2059,"ref":"master","sha":"5fb70bd4565b7ef93ec34c967bc8745e220abde0",'
                '"status":"failed","source":"push"}]'
            )
        elif endpoint == 'projects/389/pipelines/2059/jobs?per_page=100&include_retried=true':
            stdout = (
                '[{"id":16818,"name":"precommit","stage":"policy","status":"failed",'
                '"failure_reason":"script_failure"}]'
            )
        elif endpoint == 'projects/389/jobs/16818/trace':
            stdout = (
                'Collecting ruamel.yaml>=0.15\n'
                "pip._vendor.urllib3.exceptions.ProtocolError: ('Connection broken: "
                "IncompleteRead(5512 bytes read, 11443 more expected)', IncompleteRead(...))"
            )
        else:  # pragma: no cover - defensive test guard
            raise AssertionError(endpoint)
        return SimpleNamespace(returncode=0, stdout=stdout, stderr='')

    def fake_append(root: Path, output_path: str, payload: dict[str, object]) -> Path:
        assert root == tmp_path
        assert output_path == 'var/evidence/ci/remote-pipelines.events.jsonl'
        appended.append(payload)
        return root / output_path

    monkeypatch.setattr(gitlab_pipelines, 'repo_root', fake_repo_root)
    monkeypatch.setattr(gitlab_pipelines, 'run_command', fake_run_command)
    monkeypatch.setattr(gitlab_pipelines, 'append_jsonl_mapping_output', fake_append)
    monkeypatch.setattr(gitlab_pipelines, '_utc_timestamp', lambda: '2026-05-27T06:45:00Z')

    exit_code = gitlab_pipelines.run(
        RuntimeNamespace(
            project='389',
            pipeline_id=[],
            ref=['master'],
            per_page=1,
            output='var/evidence/ci/remote-pipelines.events.jsonl',
            include_jobs=False,
            include_failed_job_traces=True,
            dry_run=False,
        )
    )

    assert exit_code == 0
    assert observed_commands == [
        ['glab', 'api', 'projects/389/pipelines?per_page=1&ref=master'],
        ['glab', 'api', 'projects/389/pipelines/2059/jobs?per_page=100&include_retried=true'],
        ['glab', 'api', 'projects/389/jobs/16818/trace'],
    ]
    assert appended == [
        {
            'event': 'remote_ci_pipeline_observation',
            'provider': 'gitlab',
            'observed_at': '2026-05-27T06:45:00Z',
            'pipeline_id': 2059,
            'ref': 'master',
            'sha': '5fb70bd4565b7ef93ec34c967bc8745e220abde0',
            'status': 'failed',
            'source': 'push',
        },
        {
            'event': 'remote_ci_job_observation',
            'provider': 'gitlab',
            'observed_at': '2026-05-27T06:45:00Z',
            'pipeline_id': 2059,
            'ref': 'master',
            'sha': '5fb70bd4565b7ef93ec34c967bc8745e220abde0',
            'job_id': 16818,
            'job_name': 'precommit',
            'stage': 'policy',
            'status': 'failed',
            'failure_reason': 'script_failure',
            'failure_pattern': 'IncompleteRead',
            'retry_required': True,
            'recovery_action': 'job-retry',
            'log_excerpt': (
                "pip._vendor.urllib3.exceptions.ProtocolError: ('Connection broken: "
                "IncompleteRead(5512 bytes read, 11443 more expected)', IncompleteRead(...))"
            ),
            'failure_category': 'dependency_fetch',
            'dependency_source': 'pypi',
        },
    ]


def test_gitlab_pipeline_evidence_ref_capture_appends_oldest_pipeline_block_first(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observed_commands: list[list[str]] = []
    appended: list[dict[str, object]] = []

    def fake_repo_root() -> Path:
        return tmp_path

    def fake_run_command(command: list[str], *, config: _CommandConfig) -> SimpleNamespace:
        assert config.cwd == tmp_path
        observed_commands.append(command)
        endpoint = command[-1]
        if endpoint == 'projects/389/pipelines?per_page=2&ref=master':
            stdout = (
                '['
                '{"id":2149,"ref":"master","sha":"87710cd72b17c61f2731d140ed6250b1799a14c5",'
                '"status":"success","source":"push","created_at":"2026-05-30T01:10:47.529Z"},'
                '{"id":2147,"ref":"master","sha":"0644a556d3561f28600e96e54cc468c29d979218",'
                '"status":"success","source":"push","created_at":"2026-05-29T19:59:09.923Z"}'
                ']'
            )
        elif endpoint == 'projects/389/pipelines/2147/jobs?per_page=100':
            stdout = (
                '[{"id":17500,"name":"docs","stage":"verify","status":"success",'
                '"created_at":"2026-05-29T20:00:00.000Z"}]'
            )
        elif endpoint == 'projects/389/pipelines/2149/jobs?per_page=100':
            stdout = (
                '[{"id":17550,"name":"docs","stage":"verify","status":"success",'
                '"created_at":"2026-05-30T01:11:00.000Z"}]'
            )
        else:  # pragma: no cover - defensive test guard
            raise AssertionError(endpoint)
        return SimpleNamespace(returncode=0, stdout=stdout, stderr='')

    def fake_append(root: Path, output_path: str, payload: dict[str, object]) -> Path:
        assert root == tmp_path
        assert output_path == 'var/evidence/ci/remote-pipelines.events.jsonl'
        appended.append(payload)
        return root / output_path

    monkeypatch.setattr(gitlab_pipelines, 'repo_root', fake_repo_root)
    monkeypatch.setattr(gitlab_pipelines, 'run_command', fake_run_command)
    monkeypatch.setattr(gitlab_pipelines, 'append_jsonl_mapping_output', fake_append)
    monkeypatch.setattr(gitlab_pipelines, '_utc_timestamp', lambda: '2026-05-30T01:30:13Z')

    exit_code = gitlab_pipelines.run(
        RuntimeNamespace(
            project='389',
            pipeline_id=[],
            ref=['master'],
            per_page=2,
            output='var/evidence/ci/remote-pipelines.events.jsonl',
            include_jobs=True,
            include_failed_job_traces=False,
            dry_run=False,
        )
    )

    assert exit_code == 0
    assert observed_commands == [
        ['glab', 'api', 'projects/389/pipelines?per_page=2&ref=master'],
        ['glab', 'api', 'projects/389/pipelines/2147/jobs?per_page=100'],
        ['glab', 'api', 'projects/389/pipelines/2149/jobs?per_page=100'],
    ]
    assert [(row.get('event'), row.get('pipeline_id'), row.get('job_id')) for row in appended] == [
        ('remote_ci_pipeline_observation', 2147, None),
        ('remote_ci_job_observation', 2147, 17500),
        ('remote_ci_pipeline_observation', 2149, None),
        ('remote_ci_job_observation', 2149, 17550),
    ]


def test_gitlab_pipeline_evidence_multi_ref_capture_orders_one_global_batch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observed_commands: list[list[str]] = []
    appended: list[dict[str, object]] = []

    def fake_repo_root() -> Path:
        return tmp_path

    def fake_run_command(command: list[str], *, config: _CommandConfig) -> SimpleNamespace:
        assert config.cwd == tmp_path
        observed_commands.append(command)
        endpoint = command[-1]
        if endpoint == 'projects/389/pipelines?per_page=2&ref=dev':
            stdout = (
                '['
                '{"id":2150,"ref":"dev","sha":"3d95c964088f2f3889dc491699b347a5afcaab9b",'
                '"status":"success","source":"push","created_at":"2026-05-30T01:52:13.647Z"},'
                '{"id":2148,"ref":"dev","sha":"87710cd72b17c61f2731d140ed6250b1799a14c5",'
                '"status":"success","source":"push","created_at":"2026-05-30T01:10:46.374Z"}'
                ']'
            )
        elif endpoint == 'projects/389/pipelines?per_page=2&ref=master':
            stdout = (
                '['
                '{"id":2151,"ref":"master","sha":"3d95c964088f2f3889dc491699b347a5afcaab9b",'
                '"status":"success","source":"push","created_at":"2026-05-30T01:52:14.560Z"},'
                '{"id":2149,"ref":"master","sha":"87710cd72b17c61f2731d140ed6250b1799a14c5",'
                '"status":"success","source":"push","created_at":"2026-05-30T01:10:47.529Z"}'
                ']'
            )
        elif endpoint.startswith('projects/389/pipelines/') and endpoint.endswith(
            '/jobs?per_page=100'
        ):
            pipeline_id = endpoint.split('/')[3]
            stdout = (
                '[{"id":'
                f'{int(pipeline_id) + 10000},'
                '"name":"docs","stage":"verify","status":"success",'
                '"created_at":"2026-05-30T02:00:00.000Z"}]'
            )
        else:  # pragma: no cover - defensive test guard
            raise AssertionError(endpoint)
        return SimpleNamespace(returncode=0, stdout=stdout, stderr='')

    def fake_append(root: Path, output_path: str, payload: dict[str, object]) -> Path:
        assert root == tmp_path
        assert output_path == 'var/evidence/ci/remote-pipelines.events.jsonl'
        appended.append(payload)
        return root / output_path

    monkeypatch.setattr(gitlab_pipelines, 'repo_root', fake_repo_root)
    monkeypatch.setattr(gitlab_pipelines, 'run_command', fake_run_command)
    monkeypatch.setattr(gitlab_pipelines, 'append_jsonl_mapping_output', fake_append)
    monkeypatch.setattr(gitlab_pipelines, '_utc_timestamp', lambda: '2026-05-30T02:11:01Z')

    exit_code = gitlab_pipelines.run(
        RuntimeNamespace(
            project='389',
            pipeline_id=[],
            ref=['dev', 'master'],
            per_page=2,
            output='var/evidence/ci/remote-pipelines.events.jsonl',
            include_jobs=True,
            include_failed_job_traces=False,
            dry_run=False,
        )
    )

    assert exit_code == 0
    assert observed_commands == [
        ['glab', 'api', 'projects/389/pipelines?per_page=2&ref=dev'],
        ['glab', 'api', 'projects/389/pipelines?per_page=2&ref=master'],
        ['glab', 'api', 'projects/389/pipelines/2148/jobs?per_page=100'],
        ['glab', 'api', 'projects/389/pipelines/2149/jobs?per_page=100'],
        ['glab', 'api', 'projects/389/pipelines/2150/jobs?per_page=100'],
        ['glab', 'api', 'projects/389/pipelines/2151/jobs?per_page=100'],
    ]
    assert [
        (row.get('event'), row.get('pipeline_id'), row.get('job_id'), row.get('ref'))
        for row in appended
    ] == [
        ('remote_ci_pipeline_observation', 2148, None, 'dev'),
        ('remote_ci_job_observation', 2148, 12148, 'dev'),
        ('remote_ci_pipeline_observation', 2149, None, 'master'),
        ('remote_ci_job_observation', 2149, 12149, 'master'),
        ('remote_ci_pipeline_observation', 2150, None, 'dev'),
        ('remote_ci_job_observation', 2150, 12150, 'dev'),
        ('remote_ci_pipeline_observation', 2151, None, 'master'),
        ('remote_ci_job_observation', 2151, 12151, 'master'),
    ]


def test_gitlab_pipeline_evidence_orders_retried_failure_before_success(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observed_commands: list[list[str]] = []
    appended: list[dict[str, object]] = []

    def fake_repo_root() -> Path:
        return tmp_path

    def fake_run_command(command: list[str], *, config: _CommandConfig) -> SimpleNamespace:
        assert config.cwd == tmp_path
        observed_commands.append(command)
        endpoint = command[-1]
        if endpoint == 'projects/389/pipelines/2075':
            stdout = (
                '{"id":2075,"ref":"master","sha":"aaa6bf55d0ceb104f53d5c3f50e4233474063c2f",'
                '"status":"success","source":"push"}'
            )
        elif endpoint == 'projects/389/pipelines/2075/jobs?per_page=100&include_retried=true':
            stdout = (
                '['
                '{"id":16957,"name":"precommit","stage":"policy","status":"success",'
                '"created_at":"2026-05-27T22:02:50.729Z",'
                '"started_at":"2026-05-27T22:02:53.796Z",'
                '"finished_at":"2026-05-27T22:04:37.795Z"},'
                '{"id":16950,"name":"precommit","stage":"policy","status":"failed",'
                '"created_at":"2026-05-27T21:45:30.973Z",'
                '"started_at":"2026-05-27T21:53:29.810Z",'
                '"finished_at":"2026-05-27T21:58:57.950Z",'
                '"failure_reason":"script_failure"}'
                ']'
            )
        elif endpoint == 'projects/389/jobs/16950/trace':
            stdout = (
                "ERROR: Could not install packages due to an OSError: ('Connection broken: "
                "IncompleteRead(0 bytes read, 757421 more expected)', IncompleteRead(...))"
            )
        else:  # pragma: no cover - defensive test guard
            raise AssertionError(endpoint)
        return SimpleNamespace(returncode=0, stdout=stdout, stderr='')

    def fake_append(root: Path, output_path: str, payload: dict[str, object]) -> Path:
        assert root == tmp_path
        assert output_path == 'var/evidence/ci/remote-pipelines.events.jsonl'
        appended.append(payload)
        return root / output_path

    monkeypatch.setattr(gitlab_pipelines, 'repo_root', fake_repo_root)
    monkeypatch.setattr(gitlab_pipelines, 'run_command', fake_run_command)
    monkeypatch.setattr(gitlab_pipelines, 'append_jsonl_mapping_output', fake_append)
    monkeypatch.setattr(gitlab_pipelines, '_utc_timestamp', lambda: '2026-05-27T22:05:00Z')

    exit_code = gitlab_pipelines.run(
        RuntimeNamespace(
            project='389',
            pipeline_id=['2075'],
            ref=[],
            per_page=1,
            output='var/evidence/ci/remote-pipelines.events.jsonl',
            include_jobs=False,
            include_failed_job_traces=True,
            dry_run=False,
        )
    )

    assert exit_code == 0
    assert observed_commands == [
        ['glab', 'api', 'projects/389/pipelines/2075'],
        ['glab', 'api', 'projects/389/pipelines/2075/jobs?per_page=100&include_retried=true'],
        ['glab', 'api', 'projects/389/jobs/16950/trace'],
    ]
    assert [
        row.get('job_id') for row in appended if row.get('event') == 'remote_ci_job_observation'
    ] == [
        16950,
        16957,
    ]
    failed_row = appended[1]
    assert failed_row['job_id'] == 16950
    assert failed_row['failure_pattern'] == 'IncompleteRead'
    assert failed_row['retry_required'] is True
    assert failed_row['failure_category'] == 'dependency_fetch'
    assert appended[2]['job_id'] == 16957
    assert appended[2]['recovered_status'] == 'success'
    assert remote_ci_unresolved_runtime_residual_detail_from_rows(appended) is None
