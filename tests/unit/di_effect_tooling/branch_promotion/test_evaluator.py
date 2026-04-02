"""Tests for di_effect_tooling.repo.branch_promotion.evaluator."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.branch_promotion.evaluator as module

# ============================================================================
# Tests
# ============================================================================


def test_evaluate_hosted_branch_promotion_accepts_submit_to_dev() -> None:
    result = module.evaluate_hosted_branch_promotion(
        provider='gitlab',
        source_branch='submit/demo',
        target_branch='dev',
    )

    assert result.status == 'pass'
    assert result.detail == 'gitlab context accepted: submit/demo -> dev'


def test_evaluate_hosted_branch_promotion_accepts_dev_to_master() -> None:
    result = module.evaluate_hosted_branch_promotion(
        provider='gitlab',
        source_branch='dev',
        target_branch='master',
    )

    assert result.status == 'pass'
    assert result.detail == 'gitlab context accepted: dev -> master'


def test_evaluate_hosted_branch_promotion_rejects_task_to_dev() -> None:
    result = module.evaluate_hosted_branch_promotion(
        provider='gitlab',
        source_branch='task/demo',
        target_branch='dev',
    )

    assert result.status == 'fail'
    assert ('Allowed source branches', module.REVIEW_SOURCES_TEXT) in result.rows
    assert any('only accepts review candidate branches' in issue for issue in result.issues)


def test_evaluate_hosted_branch_promotion_rejects_task_to_master() -> None:
    result = module.evaluate_hosted_branch_promotion(
        provider='gitlab',
        source_branch='task/demo',
        target_branch='master',
    )

    assert result.status == 'fail'
    assert ('Allowed source branches', module.ALLOWED_INTEGRATION_SOURCES_TEXT) in result.rows
    assert any(
        'only accepts promotions from integration branches' in issue for issue in result.issues
    )


def test_evaluate_hosted_branch_promotion_skips_outside_scope() -> None:
    result = module.evaluate_hosted_branch_promotion(
        provider='gitlab',
        source_branch='task/demo',
        target_branch='staging',
    )

    assert result.status == 'skip'
    assert 'outside managed promotion scope' in result.detail


def test_collect_push_publication_violations_blocks_local_task_publication() -> None:
    violations = module.collect_push_publication_violations(
        local_branch='task/demo',
        remote_branch='submit/demo',
        restricted_branch_push_env='DI_EFFECT_ALLOW_RESTRICTED_BRANCH_PUSH',
    )

    assert any(
        'Local task branch task/demo must not be published directly' in item for item in violations
    )


def test_collect_push_publication_violations_blocks_direct_dev_push() -> None:
    violations = module.collect_push_publication_violations(
        local_branch='submit/demo',
        remote_branch='dev',
        restricted_branch_push_env='DI_EFFECT_ALLOW_RESTRICTED_BRANCH_PUSH',
    )

    assert any('Direct push to integration branch dev is blocked' in item for item in violations)


def test_collect_push_publication_violations_blocks_review_branch_retargeting() -> None:
    violations = module.collect_push_publication_violations(
        local_branch='submit/demo',
        remote_branch='feature/demo',
        restricted_branch_push_env='DI_EFFECT_ALLOW_RESTRICTED_BRANCH_PUSH',
    )

    assert any(
        'Local review branch submit/demo must publish to remote submit/* branches only' in item
        for item in violations
    )


def test_collect_push_publication_violations_allows_submit_to_submit() -> None:
    violations = module.collect_push_publication_violations(
        local_branch='submit/demo',
        remote_branch='submit/review-demo',
        restricted_branch_push_env='DI_EFFECT_ALLOW_RESTRICTED_BRANCH_PUSH',
    )

    assert violations == ()
