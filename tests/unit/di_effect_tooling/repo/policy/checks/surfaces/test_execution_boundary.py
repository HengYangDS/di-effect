"""Tests for execution-boundary issue collection helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.execution._boundary.policy.loading as policy_module
import di_effect_tooling.repo.policy.checks.surfaces.execution._boundary.surfaces.collaboration.profiles as collaboration_surface
import di_effect_tooling.repo.policy.checks.surfaces.execution._boundary.surfaces.hooks.wrappers as hooks_surface
import di_effect_tooling.repo.policy.checks.surfaces.execution._boundary.surfaces.pipelines.ci as ci_pipeline_surface
import di_effect_tooling.repo.policy.checks.surfaces.execution._boundary.surfaces.recipes.justfile as justfile_surface
import di_effect_tooling.repo.policy.checks.surfaces.execution.boundary as module
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from di_effect_tooling.repo.justfile.parsing import parse_justfile_recipes

# ============================================================================
# Private Helpers
# ============================================================================


def _write_toml(path: Path, payload: Dict[str, object]) -> None:
    write_toml_mapping(path, payload, ensure_parent=True)


# ============================================================================
# Tests
# ============================================================================


def test_parse_justfile_recipes_collects_body_commands() -> None:
    content = (
        'policy:\n'
        '    just docker-gate-up\n'
        '    just docker-gate-exec args="python -m di_effect_cli.doctor policy run"\n'
        '\n'
        'docs:\n'
        '    just docker-gate-up\n'
    )
    recipes = parse_justfile_recipes(content)
    assert 'policy' in recipes
    assert recipes['policy'][0].strip() == 'just docker-gate-up'
    assert recipes['docs'][0].strip() == 'just docker-gate-up'


def test_check_justfile_boundary_flags_host_python(tmp_path: Path) -> None:
    justfile = tmp_path / 'justfile'
    justfile.write_text(
        '\n'.join(
            [
                'policy:',
                '    python -m di_effect_cli.doctor policy run',
                'lint:',
                '    just docker-gate-up',
                '    just docker-gate-exec args="di-effect repo check quality mypy"',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    issues = justfile_surface.collect_justfile_boundary_issues(tmp_path)
    assert any('uses host python directly: policy' in issue for issue in issues)


def test_check_justfile_boundary_flags_wrong_service_route(tmp_path: Path) -> None:
    justfile = tmp_path / 'justfile'
    justfile.write_text(
        '\n'.join(
            [
                'ci:',
                '    just docker-gate-up',
                ('    just docker-gate-exec args="di-effect ci pipeline --mode fast"'),
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    issues = justfile_surface.collect_justfile_boundary_issues(tmp_path)
    assert any('ci -> gate-ci' in issue for issue in issues)


def test_check_unattended_git_policy_reports_mismatch(tmp_path: Path) -> None:
    policy = tmp_path / '.config' / 'tooling' / 'control_plane' / 'git.unattended.toml'
    policy.parent.mkdir(parents=True, exist_ok=True)
    _write_toml(
        policy,
        {
            'branch_strategy': 'agent',
            'auto_include_unrelated': False,
            'auto_include_untracked': False,
            'auto_commit': False,
            'auto_push': True,
        },
    )
    issues = collaboration_surface.collect_unattended_git_policy_issues(tmp_path)
    assert any('branch_strategy' in issue for issue in issues)
    assert any('auto_push' in issue for issue in issues)


def test_check_collaboration_profiles_requires_skill_activation_prepended(tmp_path: Path) -> None:
    control_plane_dir = tmp_path / '.config' / 'tooling' / 'control_plane'
    profiles_dir = control_plane_dir / 'profiles'
    profiles_dir.mkdir(parents=True, exist_ok=True)
    _write_toml(
        control_plane_dir / 'git.toml',
        {'protect_shared_worktree_branch_switch': True},
    )
    _write_toml(
        control_plane_dir / 'git.unattended.toml',
        {
            'branch_strategy': 'task',
            'auto_include_unrelated': True,
            'auto_include_untracked': True,
            'auto_commit': True,
            'auto_push': False,
            'protect_shared_worktree_branch_switch': True,
            'push_cooldown_seconds': 300,
        },
    )
    _write_toml(
        profiles_dir / 'interactive.toml',
        {
            'protect_shared_worktree_branch_switch': True,
            'pre_commit_commands': [
                'di-effect repo check layout module-layout --changed-only --no-cache',
            ],
        },
    )
    _write_toml(
        profiles_dir / 'unattended.toml',
        {
            'branch_strategy': 'task',
            'auto_include_unrelated': True,
            'auto_include_untracked': True,
            'auto_commit': True,
            'auto_push': False,
            'protect_shared_worktree_branch_switch': True,
            'push_cooldown_seconds': 300,
            'pre_commit_commands': [
                ('di-effect control-plane check skill-activation --working-tree-scope'),
            ],
        },
    )

    issues = collaboration_surface.collect_collaboration_profile_issues(tmp_path)

    assert any(
        'interactive.toml first pre_commit_commands entry must be' in issue for issue in issues
    )


def test_check_collaboration_profiles_reports_unattended_alignment_drift(
    tmp_path: Path,
) -> None:
    control_plane_dir = tmp_path / '.config' / 'tooling' / 'control_plane'
    profiles_dir = control_plane_dir / 'profiles'
    profiles_dir.mkdir(parents=True, exist_ok=True)
    _write_toml(
        control_plane_dir / 'git.toml',
        {'protect_shared_worktree_branch_switch': True},
    )
    _write_toml(
        control_plane_dir / 'git.unattended.toml',
        {
            'branch_strategy': 'task',
            'auto_include_unrelated': True,
            'auto_include_untracked': True,
            'auto_commit': True,
            'auto_push': False,
            'protect_shared_worktree_branch_switch': True,
            'push_cooldown_seconds': 300,
        },
    )
    _write_toml(
        profiles_dir / 'interactive.toml',
        {
            'protect_shared_worktree_branch_switch': True,
            'pre_commit_commands': [
                ('di-effect control-plane check skill-activation --working-tree-scope'),
            ],
        },
    )
    _write_toml(
        profiles_dir / 'unattended.toml',
        {
            'branch_strategy': 'task',
            'auto_include_unrelated': True,
            'auto_include_untracked': True,
            'auto_commit': True,
            'auto_push': True,
            'protect_shared_worktree_branch_switch': True,
            'push_cooldown_seconds': 120,
            'pre_commit_commands': [
                ('di-effect control-plane check skill-activation --working-tree-scope'),
            ],
        },
    )

    issues = collaboration_surface.collect_collaboration_profile_issues(tmp_path)

    assert any(
        'unattended.toml mismatch vs .config/tooling/control_plane/git.unattended.toml' in issue
        for issue in issues
    )
    assert any('auto_push=True' in issue for issue in issues)
    assert any('push_cooldown_seconds=120' in issue for issue in issues)


def test_collect_execution_boundary_issues_passes_for_minimal_boundary(tmp_path: Path) -> None:
    (tmp_path / '.githooks').mkdir(parents=True, exist_ok=True)
    (tmp_path / policy_module.CI_PIPELINE_PATH).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / '.config' / 'tooling' / 'control_plane').mkdir(parents=True, exist_ok=True)
    (tmp_path / '.config' / 'tooling' / 'control_plane' / 'profiles').mkdir(
        parents=True,
        exist_ok=True,
    )

    just_lines = []
    for recipe in policy_module.DOCKER_REQUIRED_RECIPES:
        expected_service = policy_module.RECIPE_DOCKER_SERVICE_MAP.get(
            recipe,
            policy_module.DOCKER_GATE_DEFAULT_SERVICE,
        )
        up_line = '    just docker-gate-up'
        exec_line = '    just docker-gate-exec args="di-effect ci pipeline --mode fast"'
        if expected_service != policy_module.DOCKER_GATE_DEFAULT_SERVICE:
            up_line = f'    just docker-gate-up {expected_service}'
            exec_line = (
                f'    just docker-gate-exec {expected_service} '
                'args="di-effect ci pipeline --mode fast"'
            )
        just_lines.extend(
            [
                f'{recipe}:',
                up_line,
                exec_line,
                '',
            ]
        )
    (tmp_path / 'justfile').write_text('\n'.join(just_lines), encoding='utf-8')

    (tmp_path / '.githooks' / 'pre-commit').write_text(
        '\n'.join(
            [
                '#!/usr/bin/env python',
                'from _pre_commit.entrypoint import run_pre_commit_hook',
                '# hook_settings.hook_pre_commit_proof',
                '# DOCKER_GATE_SERVICE',
                '# coordination.ensure_docker_gate',
                '# _run_with_index_lock_retry',
                '',
                "if __name__ == '__main__':",
                '    raise SystemExit(run_pre_commit_hook())',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    (tmp_path / '.githooks' / 'pre-push').write_text(
        '\n'.join(
            [
                '#!/usr/bin/env python',
                'from _pre_push.entrypoint import run_pre_push_hook',
                '# DOCKER_GATE_SERVICE',
                '# coordination.ensure_docker_gate',
                '# hook_settings.hook_pre_push_proof',
                '# packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/config/automation/ci_template_consistency.py',
                '',
                "if __name__ == '__main__':",
                '    raise SystemExit(run_pre_push_hook())',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    (tmp_path / policy_module.CI_PIPELINE_PATH).write_text(
        '\n'.join(
            [
                'def main() -> int:',
                '    return 0',
                '',
                'def enforce_docker_gate_policy():',
                '    _ = "HOOKS_ENV"',
                '    _ = "DI_EFFECT_IN_DOCKER_GATE"',
                '    _ = "Local CI pipeline must run inside Docker gate."',
                '',
                "if __name__ == '__main__':",
                '    raise SystemExit(main())',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    _write_toml(
        tmp_path / '.config' / 'tooling' / 'control_plane' / 'git.toml',
        {'protect_shared_worktree_branch_switch': True},
    )
    _write_toml(
        tmp_path / '.config' / 'tooling' / 'control_plane' / 'git.unattended.toml',
        {
            'branch_strategy': 'task',
            'auto_include_unrelated': True,
            'auto_include_untracked': True,
            'auto_commit': True,
            'auto_push': False,
            'protect_shared_worktree_branch_switch': True,
            'push_cooldown_seconds': 300,
        },
    )
    _write_toml(
        tmp_path / '.config' / 'tooling' / 'control_plane' / 'profiles' / 'interactive.toml',
        {
            'protect_shared_worktree_branch_switch': True,
            'pre_commit_commands': [
                ('di-effect control-plane check skill-activation --working-tree-scope'),
            ],
        },
    )
    _write_toml(
        tmp_path / '.config' / 'tooling' / 'control_plane' / 'profiles' / 'unattended.toml',
        {
            'branch_strategy': 'task',
            'auto_include_unrelated': True,
            'auto_include_untracked': True,
            'auto_commit': True,
            'auto_push': False,
            'protect_shared_worktree_branch_switch': True,
            'push_cooldown_seconds': 300,
            'pre_commit_commands': [
                ('di-effect control-plane check skill-activation --working-tree-scope'),
            ],
        },
    )

    issues = module.collect_execution_boundary_issues(tmp_path)
    assert issues == []


def test_collect_execution_boundary_issues_includes_module_entrypoint_issues(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(module, 'collect_justfile_boundary_issues', lambda root: [])
    monkeypatch.setattr(module, 'collect_hook_boundary_issues', lambda root: [])
    monkeypatch.setattr(module, 'collect_ci_pipeline_boundary_issues', lambda root: [])
    monkeypatch.setattr(module, 'collect_collaboration_profile_issues', lambda root: [])
    monkeypatch.setattr(
        module,
        'collect_module_execution_entrypoint_issues',
        lambda root: ['module-entrypoint issue'],
    )

    assert module.collect_execution_boundary_issues(tmp_path) == ['module-entrypoint issue']


def test_check_hook_boundary_reports_missing_wrapper_markers(tmp_path: Path) -> None:
    hooks_dir = tmp_path / '.githooks'
    hooks_dir.mkdir(parents=True, exist_ok=True)
    (hooks_dir / 'pre-commit').write_text('#!/usr/bin/env python\n', encoding='utf-8')
    (hooks_dir / 'pre-push').write_text('#!/usr/bin/env python\n', encoding='utf-8')

    issues = hooks_surface.collect_hook_boundary_issues(tmp_path)

    assert 'pre-commit missing marker: hook_settings.hook_pre_commit_proof' in issues
    assert 'pre-push missing marker: hook_settings.hook_pre_push_proof' in issues


def test_check_hook_boundary_reads_markers_from_delegate_runtime_module(
    tmp_path: Path,
) -> None:
    hooks_dir = tmp_path / '.githooks'
    (hooks_dir / '_pre_commit').mkdir(parents=True, exist_ok=True)
    (hooks_dir / '_pre_push').mkdir(parents=True, exist_ok=True)
    (hooks_dir / 'pre-commit').write_text(
        '\n'.join(
            [
                '#!/usr/bin/env python',
                'from _pre_commit.entrypoint import run_pre_commit_hook',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    (hooks_dir / '_pre_commit' / 'entrypoint.py').write_text(
        '\n'.join(
            [
                'hook_settings.hook_pre_commit_proof',
                'DOCKER_GATE_SERVICE',
                'coordination.ensure_docker_gate',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    (hooks_dir / 'pre-push').write_text(
        '\n'.join(
            [
                '#!/usr/bin/env python',
                'from _pre_push.entrypoint import run_pre_push_hook',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    (hooks_dir / '_pre_push' / 'entrypoint.py').write_text(
        '\n'.join(
            [
                'DOCKER_GATE_SERVICE',
                'coordination.ensure_docker_gate',
                'hook_settings.hook_pre_push_proof',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    issues = hooks_surface.collect_hook_boundary_issues(tmp_path)

    assert 'pre-commit missing marker: _run_with_index_lock_retry' in issues


def test_check_hook_boundary_reads_markers_from_delegate_runtime_submodule(
    tmp_path: Path,
) -> None:
    hooks_dir = tmp_path / '.githooks'
    (hooks_dir / '_pre_commit' / 'runtime').mkdir(parents=True, exist_ok=True)
    (hooks_dir / '_pre_push' / 'runtime').mkdir(parents=True, exist_ok=True)
    (hooks_dir / 'pre-commit').write_text(
        '\n'.join(
            [
                '#!/usr/bin/env python',
                'from _pre_commit.entrypoint import run_pre_commit_hook',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    (hooks_dir / '_pre_commit' / 'entrypoint.py').write_text(
        '\n'.join(
            [
                'from _pre_commit.runtime.bootstrap import _build_pre_commit_runtime',
                'hook_settings.hook_pre_commit_proof',
                'DOCKER_GATE_SERVICE',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    (hooks_dir / '_pre_commit' / 'runtime' / 'bootstrap.py').write_text(
        '\n'.join(
            [
                '_build_pre_commit_process_runtime',
                '_run_with_index_lock_retry',
                'coordination.ensure_docker_gate',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    (hooks_dir / 'pre-push').write_text(
        '\n'.join(
            [
                '#!/usr/bin/env python',
                'from _pre_push.entrypoint import run_pre_push_hook',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    (hooks_dir / '_pre_push' / 'entrypoint.py').write_text(
        '\n'.join(
            [
                'from _pre_push.runtime.bootstrap import _build_pre_push_runtime',
                'hook_settings.hook_pre_push_proof',
                'DOCKER_GATE_SERVICE',
                'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/config/automation/ci_template_consistency.py',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    (hooks_dir / '_pre_push' / 'runtime' / 'bootstrap.py').write_text(
        '\n'.join(
            [
                '_build_pre_push_process_runtime',
                'coordination.ensure_docker_gate',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    assert hooks_surface.collect_hook_boundary_issues(tmp_path) == []


def test_check_ci_pipeline_boundary_reads_markers_from_sibling_runtime_module(
    tmp_path: Path,
) -> None:
    control_path = tmp_path / policy_module.CI_PIPELINE_PATH
    control_path.parent.mkdir(parents=True, exist_ok=True)
    control_path.write_text(
        '\n'.join(
            [
                'from .execution import enforce_docker_gate_policy',
                '',
                'def run() -> int:',
                '    enforce_docker_gate_policy()',
                '    return 0',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    (control_path.parent / 'execution.py').write_text(
        '\n'.join(
            [
                "HOOKS_ENV = 'DI_EFFECT_HOOKS'",
                "DOCKER_GATE_MARKER_ENV = 'DI_EFFECT_IN_DOCKER_GATE'",
                "MESSAGE = 'Local CI pipeline must run inside Docker gate.'",
                '',
                'def enforce_docker_gate_policy() -> None:',
                '    return None',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    assert ci_pipeline_surface.collect_ci_pipeline_boundary_issues(tmp_path) == []
