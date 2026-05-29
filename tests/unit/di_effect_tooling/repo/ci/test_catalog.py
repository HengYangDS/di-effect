"""Tests for di_effect_tooling.repo.ci.catalog."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.ci.catalog import external_quality_tool_catalog
from di_effect_tooling.repo.ci.catalog import list_dockerfile_style_targets
from di_effect_tooling.repo.ci.catalog import list_shell_style_targets
from di_effect_tooling.repo.ci.catalog import list_workflow_style_targets

# ============================================================================
# Tests
# ============================================================================


def test_list_style_targets_cover_workflows_shell_and_dockerfiles(tmp_path: Path) -> None:
    workflow = tmp_path / '.github' / 'workflows' / 'ci.yml'
    shell_in_tools_bin = tmp_path / 'tools' / 'demo' / 'bin' / 'sync.sh'
    shell_outside_tools_bin = tmp_path / 'tools' / 'demo' / 'runtime' / 'skip.sh'
    dockerfile = tmp_path / 'tools' / 'demo' / 'Dockerfile.dev'
    for path in (
        workflow,
        shell_in_tools_bin,
        shell_outside_tools_bin,
        dockerfile,
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('x\n', encoding='utf-8')

    workflow_targets = list_workflow_style_targets(tmp_path)
    shell_targets = list_shell_style_targets(tmp_path)
    docker_targets = list_dockerfile_style_targets(tmp_path)

    assert workflow_targets == [Path('.github/workflows/ci.yml')]
    assert Path('tools/demo/bin/sync.sh') in shell_targets
    assert Path('tools/demo/runtime/skip.sh') not in shell_targets
    assert docker_targets == [Path('tools/demo/Dockerfile.dev')]


def test_external_quality_tool_catalog_includes_glab_gitlab_targets(tmp_path: Path) -> None:
    (tmp_path / '.gitlab-ci.yml').write_text('stages: []\n', encoding='utf-8')
    local_dir = tmp_path / '.config' / 'ci' / 'emulators'
    local_dir.mkdir(parents=True, exist_ok=True)
    (local_dir / 'gitlab.yml').write_text('stages: []\n', encoding='utf-8')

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
            'di_effect_tooling.repo.ci.gitlab_validation',
            'di_effect_tooling.repo.ci.emulation.gitlab_local',
            'di_effect_tooling.repo.ci.pipeline.control',
            'di_effect_tooling.repo.ci.quality.cli.advisory',
        ],
        'targets': [
            '.gitlab-ci.yml',
            '.config/ci/emulators/gitlab.yml',
        ],
        'target_count': 2,
        'sample_targets': [
            '.gitlab-ci.yml',
            '.config/ci/emulators/gitlab.yml',
        ],
    }
