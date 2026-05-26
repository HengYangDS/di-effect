"""Tests for GitLab pipeline evidence capture."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Protocol

import pytest

import di_effect_tooling.repo.ci.evidence.gitlab_pipelines as gitlab_pipelines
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
