"""Tests for canonical Git hook layout constants."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple
from typing import Union

import pytest

import di_effect_tooling.repo.layout.githooks as githooks_layout

# ============================================================================
# Tests
# ============================================================================


def test_extensionless_entrypoint_paths_are_canonical_and_ordered() -> None:
    assert githooks_layout.GITHOOKS_DIRNAME == '.githooks'
    assert (
        Path('.githooks/commit-msg'),
        Path('.githooks/post-checkout'),
        Path('.githooks/post-merge'),
        Path('.githooks/post-rewrite'),
        Path('.githooks/pre-commit'),
        Path('.githooks/pre-push'),
        Path('.githooks/prepare-commit-msg'),
    ) == githooks_layout.GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS
    assert githooks_layout.GITHOOK_EXTENSIONLESS_ENTRYPOINT_STRINGS == (
        '.githooks/commit-msg',
        '.githooks/post-checkout',
        '.githooks/post-merge',
        '.githooks/post-rewrite',
        '.githooks/pre-commit',
        '.githooks/pre-push',
        '.githooks/prepare-commit-msg',
    )
    assert (
        Path('.githooks/_branch_cleanup'),
        Path('.githooks/_commit_msg'),
        Path('.githooks/_post_checkout'),
        Path('.githooks/_pre_commit'),
        Path('.githooks/_pre_push'),
        Path('.githooks/_prepare_commit_msg'),
        Path('.githooks/_hook'),
    ) == githooks_layout.GITHOOK_PRIVATE_NAMESPACE_PATHS
    assert githooks_layout.GITHOOK_PRIVATE_PACKAGE_INIT_STRINGS == (
        '.githooks/_branch_cleanup/__init__.py',
        '.githooks/_commit_msg/__init__.py',
        '.githooks/_post_checkout/__init__.py',
        '.githooks/_pre_commit/__init__.py',
        '.githooks/_pre_push/__init__.py',
        '.githooks/_prepare_commit_msg/__init__.py',
        '.githooks/_hook/__init__.py',
        '.githooks/_pre_commit/planning/__init__.py',
        '.githooks/_pre_commit/planning/step_builders/__init__.py',
        '.githooks/_pre_commit/policy/__init__.py',
        '.githooks/_pre_commit/runtime/__init__.py',
        '.githooks/_pre_commit/runtime/groups/__init__.py',
        '.githooks/_pre_commit/runtime/process/__init__.py',
        '.githooks/_pre_commit/runtime/step_runners/__init__.py',
        '.githooks/_pre_push/planning/__init__.py',
        '.githooks/_pre_push/planning/step_builders/__init__.py',
        '.githooks/_pre_push/policy/__init__.py',
        '.githooks/_pre_push/runtime/__init__.py',
        '.githooks/_pre_push/runtime/groups/__init__.py',
        '.githooks/_pre_push/runtime/step_runners/__init__.py',
        '.githooks/_hook/planning/__init__.py',
        '.githooks/_hook/repo/__init__.py',
        '.githooks/_hook/repo/surfaces/__init__.py',
        '.githooks/_hook/runtime/__init__.py',
        '.githooks/_hook/worktree/__init__.py',
    )
    assert (Path('.githooks'),) == githooks_layout.GITHOOK_EXTENSIONLESS_SCAN_ROOTS


def test_is_extensionless_githook_entrypoint_path_matches_only_tracked_repo_relative_paths() -> (
    None
):
    assert githooks_layout.is_extensionless_githook_entrypoint_path('.githooks/pre-commit') is True
    assert (
        githooks_layout.is_extensionless_githook_entrypoint_path(Path('.githooks/pre-push')) is True
    )
    assert (
        githooks_layout.is_extensionless_githook_entrypoint_path('.githooks/_hook/repo/env.py')
        is False
    )
    assert (
        githooks_layout.is_extensionless_githook_entrypoint_path('.githooks/pre-commit.py') is False
    )
    assert (
        githooks_layout.is_extensionless_githook_entrypoint_path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/pre-commit'
        )
        is False
    )


def test_githook_python_module_path_helpers_classify_top_level_and_private_modules() -> None:
    assert githooks_layout.is_top_level_githook_python_module_path('.githooks/support.py') is True
    assert (
        githooks_layout.is_top_level_githook_python_module_path('.githooks/_hook/repo/env.py')
        is False
    )
    assert (
        githooks_layout.is_private_githook_python_module_path('.githooks/_hook/repo/env.py') is True
    )
    assert githooks_layout.is_private_githook_python_module_path('.githooks/pre-commit') is False
    assert githooks_layout.is_githook_python_module_path('.githooks/support.py') is True
    assert (
        githooks_layout.is_githook_python_module_path('.githooks/_pre_commit/entrypoint.py') is True
    )
    assert githooks_layout.is_githook_python_module_path('.githooks/pre-commit') is False
    assert (
        githooks_layout.is_githook_python_module_path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout/filesystem/githooks.py'
        )
        is False
    )


def test_noncanonical_top_level_helper_api_names_are_not_exposed() -> None:
    shell_token = 'SH' + 'IM'
    forbidden_api_names = (
        f'GITHOOK_TOP_LEVEL_HELPER_{shell_token}_NAMES',
        f'GITHOOK_TOP_LEVEL_HELPER_{shell_token}_PATHS',
        f'GITHOOK_TOP_LEVEL_HELPER_{shell_token}_STRINGS',
        'GITHOOK_TOP_LEVEL_HELPER_ALIAS_PRIVATE_MODULE_SPECS',
        f'GITHOOK_TOP_LEVEL_HELPER_{shell_token}_DELEGATION_MARKER_SPECS',
        f'githook_top_level_helper_{shell_token.lower()}_path',
        f'is_top_level_githook_helper_{shell_token.lower()}_path',
        'GITHOOK_SPLIT_IMPLEMENTATION_NAMES',
        'GITHOOK_SPLIT_IMPLEMENTATION_PATHS',
        'GITHOOK_SPLIT_IMPLEMENTATION_STRINGS',
        'GITHOOK_STABLE_IMPLEMENTATION_NAMES',
        'GITHOOK_STABLE_IMPLEMENTATION_PATHS',
        'GITHOOK_STABLE_IMPLEMENTATION_STRINGS',
        'GITHOOK_STABLE_IMPLEMENTATION_DELEGATION_MARKER_SPECS',
        'githook_implementation_module_path',
        'githook_wrapper_entrypoint_path',
        'is_stable_githook_implementation_path',
        'is_split_githook_implementation_path',
    )

    for name in forbidden_api_names:
        assert not hasattr(githooks_layout, name)


def test_githook_private_namespace_path_matches_only_tracked_namespaces() -> None:
    assert githooks_layout.githook_private_namespace_path('_commit_msg') == Path(
        '.githooks/_commit_msg'
    )
    assert githooks_layout.githook_private_namespace_path('_hook') == Path('.githooks/_hook')
    assert githooks_layout.githook_private_namespace_path('') is None
    assert githooks_layout.githook_private_namespace_path('scripts') is None
    assert githooks_layout.githook_private_namespace_path('_worktree') is None


@pytest.mark.parametrize(
    ('path', 'expected'),
    [
        ('.githooks/README.md', ('tracked_surface',)),
        (
            Path('.githooks/pre-commit'),
            ('tracked_surface', 'pre_commit', 'direct_entrypoint'),
        ),
        (
            '.githooks/pre-push',
            ('tracked_surface', 'pre_push', 'direct_entrypoint'),
        ),
        (
            '.githooks/_pre_commit/entrypoint.py',
            ('tracked_surface', 'pre_commit', 'runtime_entrypoint'),
        ),
        (
            '.githooks/_pre_commit/planning/runtime.py',
            ('tracked_surface', 'pre_commit', 'runtime_entrypoint'),
        ),
        (
            '.githooks/_hook/repo/env.py',
            ('tracked_surface', 'hook_shared', 'repo_env'),
        ),
        (
            '.githooks/_hook/runtime/process.py',
            ('tracked_surface', 'hook_shared'),
        ),
        (
            '.githooks/_hook/planning/steps.py',
            ('tracked_surface', 'hook_shared', 'hook_steps'),
        ),
        (
            '.githooks/_hook/repo/loading.py',
            ('tracked_surface', 'hook_shared', 'repo_loading'),
        ),
        (
            '.githooks/_hook/repo/governance.py',
            ('tracked_surface', 'hook_shared', 'repo_governance'),
        ),
        (
            '.githooks/_hook/repo/surfaces/docker.py',
            ('tracked_surface', 'hook_shared', 'repo_docker'),
        ),
        (
            '.githooks/_hook/repo/surfaces/command_plane.py',
            ('tracked_surface', 'hook_shared', 'repo_command_plane'),
        ),
        (
            '.githooks/_hook/repo/surfaces/mcp.py',
            ('tracked_surface', 'hook_shared', 'repo_mcp'),
        ),
        (
            '.githooks/_hook/repo/surfaces/policy.py',
            ('tracked_surface', 'hook_shared', 'repo_policy'),
        ),
        (
            '.githooks/_hook/repo/surfaces/runtime.py',
            ('tracked_surface', 'hook_shared', 'repo_runtime'),
        ),
        (
            '.githooks/_hook/repo/surfaces/settings.py',
            ('tracked_surface', 'hook_shared', 'repo_hook_settings'),
        ),
        (
            '.githooks/_hook/runtime/coordination.py',
            ('tracked_surface', 'hook_shared', 'hook_coordination'),
        ),
        (
            '.githooks/_hook/worktree/primary.py',
            ('tracked_surface', 'hook_shared', 'primary_worktree'),
        ),
        (
            '.githooks/post-merge',
            ('tracked_surface', 'branch_cleanup', 'direct_entrypoint'),
        ),
        (
            '.githooks/_branch_cleanup/entrypoint.py',
            ('tracked_surface', 'branch_cleanup'),
        ),
        (
            '.githooks/_post_checkout/entrypoint.py',
            ('tracked_surface', 'post_checkout'),
        ),
        (
            '.githooks/_prepare_commit_msg/entrypoint.py',
            ('tracked_surface', 'prepare_commit_msg'),
        ),
    ],
)
def test_githook_surface_tags_classify_tracked_paths(
    path: Union[Path, str],
    expected: Tuple[str, ...],
) -> None:
    assert githooks_layout.githook_surface_tags(path) == expected


@pytest.mark.parametrize(
    'path',
    [
        'packages/di-effect-tooling/src/di_effect_tooling/tests/changed/cli/run.py',
        Path('docs/README.md'),
    ],
)
def test_githook_surface_tags_ignore_non_githook_paths(path: Union[Path, str]) -> None:
    assert githooks_layout.githook_surface_tags(path) == ()
