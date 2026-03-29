"""Tests for scripts.maintenance.external_quality_tools."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.maintenance import external_quality_tools as module
from scripts.maintenance import gitlab_ci_validation

# ============================================================================
# Tests
# ============================================================================


def test_collect_docker_ci_toolchain_status_reports_external_quality_tools(tmp_path: Path):
    payload = module._collect_docker_ci_toolchain_status(  # noqa: SLF001
        root=tmp_path,
        runtime_selected='docker',
        docker_status={'running': True, 'service_statuses': {'runtime': {'running': True}}},
        compose_file=tmp_path / 'docker-compose.yml',
        env_file=None,
        project_name='demo',
        service_name='runtime',
        timeout_seconds=30,
        compose_base_args=lambda **_kwargs: ['docker', 'compose'],
        safe_run_command=lambda command, **_kwargs: {  # noqa: ARG005
            'returncode': 0,
            'stdout': (
                '{"checked": true, "availability": {"actionlint": true, "hadolint": false, '
                '"shfmt": true, "glab": true}, '
                '"docker_socket_path": "/var/run/docker.sock", '
                '"docker_socket_exists": true, "docker_socket_rw": true, '
                '"gitlab_ci_local_available": true, "act_ready": true, '
                '"gitlab_ready": true, "type_gates_ready": true, '
                '"external_quality_tools": ["actionlint", "glab", "hadolint", "shfmt"], '
                '"external_quality_tools_ready": false, "ci_emulation_ready": true}\n'
            ),
            'stderr': '',
        },
        not_checked=lambda **kwargs: {'checked': False, **kwargs},  # noqa: ARG005
        dedupe_order=lambda items: items,
    )

    assert payload['checked'] is True
    assert payload['external_quality_tools'] == ['actionlint', 'glab', 'hadolint', 'shfmt']
    assert payload['external_quality_tools_ready'] is False
    assert payload['gitlab_ready'] is True
    assert payload['gitlab_validator_available'] is True
    assert payload['gitlab_validator_backends'] == ['glab']
    assert payload['command'][:4] == ['docker', 'compose', 'exec', '-T']


def test_external_quality_tool_catalog_includes_glab_gitlab_targets(tmp_path: Path):
    (tmp_path / '.gitlab-ci.yml').write_text('stages: []\n', encoding='utf-8')
    local_dir = tmp_path / '.config' / 'ci'
    local_dir.mkdir(parents=True, exist_ok=True)
    (local_dir / 'gitlab-ci.local.yml').write_text('stages: []\n', encoding='utf-8')

    catalog = module._external_quality_tool_catalog(tmp_path)  # noqa: SLF001

    glab = next(row for row in catalog if row['name'] == 'glab')
    assert glab == {
        'name': 'glab',
        'category': 'validator',
        'target_kind': 'gitlab-pipelines',
        'target_selector': 'gitlab-ci',
        'auto_fix': False,
        'runtime_probe': True,
        'entrypoints': [
            'scripts.maintenance.gitlab_ci_validation',
            'scripts.maintenance.hosted_ci_validation',
            'scripts.run.run_gitlab_ci_local',
            'scripts.run.run_quality_advisory_audits',
        ],
        'targets': [
            '.gitlab-ci.yml',
            '.config/ci/gitlab-ci.local.yml',
        ],
        'target_count': 2,
        'sample_targets': [
            '.gitlab-ci.yml',
            '.config/ci/gitlab-ci.local.yml',
        ],
    }


def test_available_gitlab_validators_reports_only_supported_backends(monkeypatch):
    monkeypatch.setattr(
        module,
        'find_executable',
        lambda name: '/usr/bin/{0}'.format(name) if name == 'glab' else None,
    )

    assert module._available_gitlab_validators() == ('glab',)  # noqa: SLF001


def test_plan_external_quality_tool_audits_returns_audits_and_skip_messages(
    monkeypatch, tmp_path: Path
):
    monkeypatch.setattr(
        module,
        '_external_quality_tool_catalog',
        lambda _root: [
            {'name': 'actionlint', 'targets': []},
            {'name': 'glab', 'targets': ['.gitlab-ci.yml']},
        ],
    )
    monkeypatch.setattr(module, '_external_quality_tool_available', lambda name: name == 'glab')
    monkeypatch.setattr(
        gitlab_ci_validation,
        'build_gitlab_validation_command',
        lambda **_kwargs: ['glab', 'ci', 'lint', '.gitlab-ci.yml', '--dry-run', '--include-jobs'],
    )

    audits, skipped = module._plan_external_quality_tool_audits(tmp_path)  # noqa: SLF001

    assert audits == [
        (
            'Advisory: GitLab CI validation (.gitlab-ci.yml)',
            ['glab', 'ci', 'lint', '.gitlab-ci.yml', '--dry-run', '--include-jobs'],
            'gitlab-ci-validate:.gitlab-ci.yml',
        )
    ]
    assert skipped == ['Advisory: GitHub workflow lint skipped (no workflow targets).']


def test_build_external_quality_tool_audits_uses_catalog_modes(tmp_path: Path):
    actionlint_audits = module._build_external_quality_tool_audits(  # noqa: SLF001
        root=tmp_path,
        name='actionlint',
        targets=[Path('.github/workflows/ci.yml')],
    )
    hadolint_audits = module._build_external_quality_tool_audits(  # noqa: SLF001
        root=tmp_path,
        name='hadolint',
        targets=[Path('tools/demo/Dockerfile')],
    )

    assert actionlint_audits == [
        (
            'Advisory: GitHub workflow lint',
            ['actionlint', str(tmp_path / '.github/workflows/ci.yml')],
            'actionlint',
        )
    ]
    assert hadolint_audits == [
        (
            'Advisory: Dockerfile lint (tools/demo/Dockerfile)',
            ['hadolint', str(tmp_path / 'tools/demo/Dockerfile')],
            'hadolint:tools/demo/Dockerfile',
        )
    ]
