"""Regression coverage for `.githooks` repo-root layout governance."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.policy.checks.artifacts.root.layout as repo_root_layout_policy

# ============================================================================
# Tests
# ============================================================================


def test_githooks_requires_entrypoint_readme() -> None:
    assert '.githooks/README.md' in repo_root_layout_policy.REPO_ROOT_REQUIRED_ENTRYPOINT_READMES


def test_githooks_remains_host_tool_entrypoint_surface() -> None:
    assert repo_root_layout_policy.REPO_ROOT_ENTRY_GROUPS['.githooks'] == (
        'host_and_tool_entrypoints'
    )
