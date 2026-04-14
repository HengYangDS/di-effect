"""Tests for di_effect_tooling.repo.branch_promotion.policy."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.branch_promotion.policy as module

# ============================================================================
# Tests
# ============================================================================


def test_default_branch_role_prefixes_load_from_policy() -> None:
    assert module.BRANCH_PROMOTION_TASK_BRANCH_PREFIX == 'task/'
    assert module.BRANCH_PROMOTION_AGENT_BRANCH_PREFIX == 'agent/'
    assert module.BRANCH_PROMOTION_PROOF_BRANCH_PREFIX == 'integration/'
    assert module.BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX == 'submit/'
    assert module.BRANCH_PROMOTION_LOCAL_ONLY_BRANCH_PREFIXES == (
        'task/',
        'agent/',
        'integration/',
    )


def test_is_review_branch_accepts_submit_prefix_with_refs() -> None:
    assert module.is_review_branch('submit/demo') is True
    assert module.is_review_branch('refs/heads/submit/demo') is True
    assert module.is_review_branch('submit/') is False
    assert module.is_review_branch('task/demo') is False


def test_is_local_only_branch_accepts_task_and_proof_prefixes() -> None:
    assert module.is_local_only_branch('task/demo') is True
    assert module.is_local_only_branch('refs/heads/integration/dev') is True
    assert module.is_local_only_branch('submit/demo') is False
    assert module.is_local_only_branch('dev') is False
