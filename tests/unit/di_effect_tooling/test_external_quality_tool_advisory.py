"""Tests for di_effect_tooling.repo.external_quality_tool_advisory."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.external_quality_tool_advisory import build_external_quality_tool_audits
from di_effect_tooling.repo.external_quality_tool_advisory import plan_external_quality_tool_audits

# ============================================================================
# Tests
# ============================================================================


def test_plan_external_quality_tool_audits_returns_audits_and_skip_messages(tmp_path: Path):
    audits, skipped = plan_external_quality_tool_audits(
        tmp_path,
        availability_checker=lambda name: name == 'glab',
        catalog_loader=lambda _root: [
            {'name': 'actionlint', 'targets': []},
            {'name': 'glab', 'targets': ['.gitlab-ci.yml']},
        ],
        gitlab_command_builder=lambda **_kwargs: [
            'glab',
            'ci',
            'lint',
            '.gitlab-ci.yml',
            '--dry-run',
            '--include-jobs',
        ],
    )

    assert audits == [
        (
            'Advisory: GitLab CI validation (.gitlab-ci.yml)',
            ['glab', 'ci', 'lint', '.gitlab-ci.yml', '--dry-run', '--include-jobs'],
            'gitlab-ci-validate:.gitlab-ci.yml',
        )
    ]
    assert skipped == ['Advisory: GitHub workflow lint skipped (no workflow targets).']


def test_build_external_quality_tool_audits_uses_catalog_modes(tmp_path: Path):
    actionlint_audits = build_external_quality_tool_audits(
        root=tmp_path,
        name='actionlint',
        targets=[Path('.github/workflows/ci.yml')],
    )
    hadolint_audits = build_external_quality_tool_audits(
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
