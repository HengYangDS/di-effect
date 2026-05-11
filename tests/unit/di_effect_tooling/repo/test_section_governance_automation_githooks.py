"""Regression coverage for `.githooks` in automation section governance."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.section_governance.policy.loading as section_governance_policy
import di_effect_tooling.repo.section_governance.runtime.targets as section_governance_targets
from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_ENTRYPOINT_STRINGS
from tests._factories import repository_root

# ============================================================================
# Private Helpers
# ============================================================================


def _load_policy() -> object:
    root = repository_root()
    return section_governance_policy.load_policy(
        root / '.config/tooling/automation/section-governance.toml'
    )


# ============================================================================
# Tests
# ============================================================================


def test_automation_policy_covers_all_tracked_githook_entrypoints() -> None:
    policy = _load_policy()
    profiles = {profile.name: profile for profile in policy.profiles}

    assert profiles['python-githooks-entrypoints'].files == GITHOOK_EXTENSIONLESS_ENTRYPOINT_STRINGS


def test_automation_policy_excludes_obsolete_githook_profile_names() -> None:
    policy = _load_policy()
    profiles = {profile.name: profile for profile in policy.profiles}

    assert 'python-githooks-stable-runtime-modules' not in profiles
    assert 'python-githooks-stable-wrapper-modules' not in profiles


def test_automation_policy_scopes_private_githook_package_inits() -> None:
    policy = _load_policy()
    profiles = {profile.name: profile for profile in policy.profiles}
    profile = profiles['python-githooks-private-packages']

    assert profile.patterns == (
        '.githooks/_*/__init__.py',
        '.githooks/_*/**/__init__.py',
    )
    assert profile.files == ()


def test_automation_policy_routes_future_nested_private_packages_to_dedicated_profile() -> None:
    policy = _load_policy()

    profile = section_governance_targets.resolve_profile(
        '.githooks/_hook/future/runtime/__init__.py',
        policy,
        set(),
    )

    assert profile is not None
    assert profile.name == 'python-githooks-private-packages'


def test_automation_policy_marks_githook_profiles_route_exclusive() -> None:
    policy = _load_policy()
    profiles = {profile.name: profile for profile in policy.profiles}

    assert profiles['python-githooks-entrypoints'].route_exclusive is True
    assert profiles['python-githooks-private-packages'].route_exclusive is True
    assert profiles['python-githooks-private-modules'].route_exclusive is True


def test_automation_policy_scopes_private_githook_modules() -> None:
    policy = _load_policy()
    profiles = {profile.name: profile for profile in policy.profiles}
    profile = profiles['python-githooks-private-modules']

    assert profile.patterns == ('.githooks/_*/**/*.py',)
    assert profile.exclude_patterns == (
        '.githooks/_*/__init__.py',
        '.githooks/_*/**/__init__.py',
    )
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


def test_automation_shell_profile_does_not_glob_githook_entrypoints() -> None:
    policy = _load_policy()
    profiles = {profile.name: profile for profile in policy.profiles}

    assert '.githooks/*' not in profiles['shell'].patterns
