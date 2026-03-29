"""Tests for di_effect_tooling.repo.external_quality_tool_catalog."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.external_quality_tool_catalog import external_quality_tool_catalog
from di_effect_tooling.repo.external_quality_tool_catalog import list_dockerfile_style_targets
from di_effect_tooling.repo.external_quality_tool_catalog import list_shell_style_targets
from di_effect_tooling.repo.external_quality_tool_catalog import list_workflow_style_targets

# ============================================================================
# Tests
# ============================================================================


def test_list_style_targets_cover_workflows_shell_and_dockerfiles(tmp_path: Path):
    workflow = tmp_path / '.github' / 'workflows' / 'ci.yml'
    shell_in_scripts = tmp_path / 'scripts' / 'demo.sh'
    shell_in_tools_scripts = tmp_path / 'tools' / 'demo' / 'scripts' / 'sync.sh'
    shell_outside_tools_scripts = tmp_path / 'tools' / 'demo' / 'bin' / 'skip.sh'
    dockerfile = tmp_path / 'tools' / 'demo' / 'Dockerfile.dev'
    for path in (
        workflow,
        shell_in_scripts,
        shell_in_tools_scripts,
        shell_outside_tools_scripts,
        dockerfile,
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('x\n', encoding='utf-8')

    workflow_targets = list_workflow_style_targets(tmp_path)
    shell_targets = list_shell_style_targets(tmp_path)
    docker_targets = list_dockerfile_style_targets(tmp_path)

    assert workflow_targets == [Path('.github/workflows/ci.yml')]
    assert Path('scripts/demo.sh') in shell_targets
    assert Path('tools/demo/scripts/sync.sh') in shell_targets
    assert Path('tools/demo/bin/skip.sh') not in shell_targets
    assert docker_targets == [Path('tools/demo/Dockerfile.dev')]


def test_external_quality_tool_catalog_includes_glab_gitlab_targets(tmp_path: Path):
    (tmp_path / '.gitlab-ci.yml').write_text('stages: []\n', encoding='utf-8')
    local_dir = tmp_path / '.config' / 'ci'
    local_dir.mkdir(parents=True, exist_ok=True)
    (local_dir / 'gitlab-ci.local.yml').write_text('stages: []\n', encoding='utf-8')

    catalog = external_quality_tool_catalog(tmp_path)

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
