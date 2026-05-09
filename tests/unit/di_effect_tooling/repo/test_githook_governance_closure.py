"""Cross-surface governance closure tests for tracked `.githooks`."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict

import di_effect_tooling.repo.section_governance.policy.loading as section_governance_policy
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_ENTRYPOINT_STRINGS
from di_effect_tooling.tests.changed.selection import _collect_precise_targets

# ============================================================================
# Test Data
# ============================================================================

_GITHOOK_PROFILE_NAMES = (
    'python-githooks-entrypoints',
    'python-githooks-private-packages',
    'python-githooks-private-modules',
)
_GITHOOK_CORE_REPO_TESTS = (
    Path('tests/unit/di_effect_tooling/repo/test_githooks_real_files.py'),
    Path('tests/unit/di_effect_tooling/repo/test_githook_surface_language.py'),
    Path('tests/unit/di_effect_tooling/repo/test_githook_governance_closure.py'),
)
_GITHOOK_DIRECT_ENTRYPOINT_REPO_TEST = Path(
    'tests/unit/di_effect_tooling/repo/test_githook_entrypoint_surfaces.py'
)

# ============================================================================
# Private Helpers
# ============================================================================


def _repo_root() -> Path:
    """Return the repository root."""
    return Path(__file__).resolve().parents[4]


def _policy_profiles(path: str) -> Dict[str, object]:
    """Return loaded section-governance profiles keyed by name."""
    policy = section_governance_policy.load_policy(_repo_root() / path)
    return {profile.name: profile for profile in policy.profiles}


# ============================================================================
# Tests
# ============================================================================


def test_repo_and_automation_githook_profiles_stay_in_lockstep() -> None:
    repo_profiles = _policy_profiles('.config/tooling/repo/section_governance.toml')
    automation_profiles = _policy_profiles('.config/tooling/automation/section-governance.toml')

    for name in _GITHOOK_PROFILE_NAMES:
        repo_profile = repo_profiles[name]
        automation_profile = automation_profiles[name]
        assert automation_profile.files == repo_profile.files
        assert automation_profile.patterns == repo_profile.patterns
        assert automation_profile.min_section_blocks == repo_profile.min_section_blocks
        assert automation_profile.required_sections == repo_profile.required_sections
        assert automation_profile.section_order == repo_profile.section_order
        assert automation_profile.bootstrap_sections == repo_profile.bootstrap_sections
        assert automation_profile.route_exclusive == repo_profile.route_exclusive
        assert automation_profile.divider_char == repo_profile.divider_char
        assert automation_profile.divider_length == repo_profile.divider_length


def test_public_import_contract_scan_covers_all_tracked_githook_surfaces() -> None:
    payload = load_toml_mapping(_repo_root() / '.config/tooling/repo/public_import_contracts.toml')
    scan = payload['scan']
    targets = tuple(scan['targets'])

    assert '.githooks/**/*.py' in targets
    for path in GITHOOK_EXTENSIONLESS_ENTRYPOINT_STRINGS:
        assert path in targets


def test_changed_selection_routes_githook_changes_to_core_repo_regressions() -> None:
    repo_root = _repo_root()
    expected = {repo_root / path for path in _GITHOOK_CORE_REPO_TESTS}

    for changed_path in (
        '.githooks/README.md',
        '.githooks/pre-commit',
        '.githooks/_hook/repo/loading.py',
        '.githooks/_hook/repo/surfaces/docker.py',
    ):
        assert expected.issubset(_collect_precise_targets(repo_root, changed_path))


def test_changed_selection_routes_direct_githook_entrypoints_to_entrypoint_shape_regression() -> (
    None
):
    repo_root = _repo_root()
    expected = repo_root / _GITHOOK_DIRECT_ENTRYPOINT_REPO_TEST

    for changed_path in (
        '.githooks/commit-msg',
        '.githooks/post-checkout',
        '.githooks/post-merge',
        '.githooks/post-rewrite',
        '.githooks/pre-commit',
        '.githooks/pre-push',
        '.githooks/prepare-commit-msg',
    ):
        assert expected in _collect_precise_targets(repo_root, changed_path)
