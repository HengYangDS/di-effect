"""Tests for `.githooks` section-governance enforcement."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.section_governance.policy.loading as section_governance_policy
import di_effect_tooling.repo.section_governance.runtime.governed_file as section_governance_file
import di_effect_tooling.repo.section_governance.runtime.targets as section_governance_targets
from tests._factories import repository_root
from tests._githooks import HOOK_WORKTREE_PRIMARY_MODULE_TEXT
from tests._githooks import PRE_COMMIT_ENTRYPOINT_PATH
from tests._githooks import PRE_COMMIT_ENTRYPOINT_TEXT
from tests._githooks import PRE_COMMIT_RUNTIME_ENTRYPOINT_TEXT

# ============================================================================
# Private Helpers
# ============================================================================


def _default_policy() -> object:
    """Load the repository-default section-governance policy."""
    root = repository_root()
    config_path = root / section_governance_policy.SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH
    return section_governance_policy.load_policy(config_path)


# ============================================================================
# Tests
# ============================================================================


def test_default_policy_keeps_githook_entrypoint_profile_thin() -> None:
    policy = _default_policy()

    profile = section_governance_targets.resolve_profile(
        PRE_COMMIT_ENTRYPOINT_TEXT,
        policy,
        set(),
    )

    assert profile is not None
    assert profile.name == 'python-githooks-entrypoints'
    assert profile.min_section_blocks == 0
    assert profile.required_sections == ()
    assert profile.section_order == ()
    assert profile.bootstrap_sections == ()


def test_default_policy_routes_private_runtime_modules_to_private_module_profile() -> None:
    policy = _default_policy()

    profile = section_governance_targets.resolve_profile(
        PRE_COMMIT_RUNTIME_ENTRYPOINT_TEXT,
        policy,
        set(),
    )

    assert profile is not None
    assert profile.name == 'python-githooks-private-modules'


def test_default_policy_excludes_obsolete_githook_profile_names() -> None:
    policy = _default_policy()
    profile_names = {profile.name for profile in policy.profiles}

    assert 'python-githooks-stable-runtime-modules' not in profile_names
    assert 'python-githooks-stable-wrapper-modules' not in profile_names


def test_default_policy_requires_structured_githook_private_module_sections() -> None:
    policy = _default_policy()

    profile = section_governance_targets.resolve_profile(
        HOOK_WORKTREE_PRIMARY_MODULE_TEXT,
        policy,
        set(),
    )

    assert profile is not None
    assert profile.name == 'python-githooks-private-modules'
    assert profile.min_section_blocks == 2
    assert profile.required_sections == ('Imports',)
    assert profile.section_order == (
        'Imports',
        'Types and Constants',
        'Config',
        'Public API',
        'Private Helpers',
        'Main',
        'Entrypoint',
        'Module State',
    )


def test_default_policy_routes_private_githook_package_inits_to_dedicated_profile() -> None:
    policy = _default_policy()

    profile = section_governance_targets.resolve_profile(
        '.githooks/_pre_commit/__init__.py',
        policy,
        set(),
    )

    assert profile is not None
    assert profile.name == 'python-githooks-private-packages'


def test_default_policy_marks_githook_profiles_route_exclusive() -> None:
    policy = _default_policy()
    profiles = {profile.name: profile for profile in policy.profiles}

    assert profiles['python-githooks-entrypoints'].route_exclusive is True
    assert profiles['python-githooks-private-packages'].route_exclusive is True
    assert profiles['python-githooks-private-modules'].route_exclusive is True


def test_default_policy_routes_nested_shared_hook_package_inits_to_dedicated_profile() -> None:
    policy = _default_policy()

    profile = section_governance_targets.resolve_profile(
        '.githooks/_hook/repo/__init__.py',
        policy,
        set(),
    )

    assert profile is not None
    assert profile.name == 'python-githooks-private-packages'


def test_default_policy_routes_future_nested_private_package_inits_to_dedicated_profile() -> None:
    policy = _default_policy()

    profile = section_governance_targets.resolve_profile(
        '.githooks/_hook/future/runtime/__init__.py',
        policy,
        set(),
    )

    assert profile is not None
    assert profile.name == 'python-githooks-private-packages'


def test_default_policy_exclusive_profile_closure_accepts_live_githook_surfaces() -> None:
    policy = _default_policy()

    assert (
        section_governance_targets.collect_exclusive_profile_issues(
            (
                PRE_COMMIT_ENTRYPOINT_TEXT,
                '.githooks/_pre_commit/__init__.py',
                HOOK_WORKTREE_PRIMARY_MODULE_TEXT,
            ),
            policy,
            set(),
        )
        == []
    )


def test_analyze_file_accepts_thin_githook_entrypoint_without_section_blocks(
    tmp_path: Path,
) -> None:
    policy = _default_policy()
    profile = section_governance_targets.resolve_profile(
        PRE_COMMIT_ENTRYPOINT_TEXT,
        policy,
        set(),
    )
    assert profile is not None

    hook_path = tmp_path / PRE_COMMIT_ENTRYPOINT_PATH
    hook_path.parent.mkdir(parents=True, exist_ok=True)
    hook_path.write_text(
        '\n'.join(
            [
                '#!/usr/bin/env python',
                '"""Git pre-commit hook."""',
                '',
                'from _pre_commit.entrypoint import run_pre_commit_hook',
                '',
                "if __name__ == '__main__':",
                '    raise SystemExit(run_pre_commit_hook())',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    result = section_governance_file.analyze_file(
        hook_path,
        PRE_COMMIT_ENTRYPOINT_TEXT,
        policy.rules,
        profile,
        fix=False,
    )

    assert result.profile == 'python-githooks-entrypoints'
    assert result.section_blocks == 0
    assert result.updated is False
    assert result.issues == ()
