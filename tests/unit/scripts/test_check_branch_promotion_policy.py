"""Tests for scripts.checks.check_branch_promotion_policy."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_branch_promotion_policy as module

# ============================================================================
# Tests
# ============================================================================


def test_evaluate_skips_outside_hosted_merge_request_context() -> None:
    result = module._evaluate({})  # noqa: SLF001

    assert result.status == 'skip'
    assert result.detail == 'not running in merge/pull request CI context'


def test_evaluate_passes_for_gitlab_dev_to_master_promotion() -> None:
    result = module._evaluate(  # noqa: SLF001
        {
            'CI_MERGE_REQUEST_SOURCE_BRANCH_NAME': 'dev',
            'CI_MERGE_REQUEST_TARGET_BRANCH_NAME': 'master',
        }
    )

    assert result.status == 'pass'
    assert result.detail == 'gitlab context accepted: dev -> master'


def test_evaluate_passes_for_gitlab_submit_to_dev_review() -> None:
    result = module._evaluate(  # noqa: SLF001
        {
            'CI_MERGE_REQUEST_SOURCE_BRANCH_NAME': 'submit/demo',
            'CI_MERGE_REQUEST_TARGET_BRANCH_NAME': 'dev',
        }
    )

    assert result.status == 'pass'
    assert result.detail == 'gitlab context accepted: submit/demo -> dev'


def test_evaluate_passes_for_github_dev_alias_with_ref_prefixes() -> None:
    result = module._evaluate(  # noqa: SLF001
        {
            'GITHUB_HEAD_REF': 'refs/heads/dev',
            'GITHUB_BASE_REF': 'origin/master',
        }
    )

    assert result.status == 'pass'
    assert result.detail == 'github context accepted: dev -> master'


def test_evaluate_skips_target_branch_outside_managed_promotion_scope() -> None:
    result = module._evaluate(  # noqa: SLF001
        {
            'CI_MERGE_REQUEST_SOURCE_BRANCH_NAME': 'task/demo',
            'CI_MERGE_REQUEST_TARGET_BRANCH_NAME': 'staging',
        }
    )

    assert result.status == 'skip'
    assert 'outside managed promotion scope' in result.detail


def test_evaluate_fails_when_integration_branch_bypasses_submit_review() -> None:
    result = module._evaluate(  # noqa: SLF001
        {
            'CI_MERGE_REQUEST_SOURCE_BRANCH_NAME': 'task/demo',
            'CI_MERGE_REQUEST_TARGET_BRANCH_NAME': 'dev',
        }
    )

    assert result.status == 'fail'
    assert ('Source branch', 'task/demo') in result.rows
    assert ('Target branch', 'dev') in result.rows
    assert ('Allowed source branches', module.REVIEW_SOURCES_TEXT) in result.rows
    assert any('only accepts review candidate branches' in issue for issue in result.issues)
    assert any('merge that review branch into dev' in issue.lower() for issue in result.issues)


def test_evaluate_fails_when_release_branch_bypasses_dev() -> None:
    result = module._evaluate(  # noqa: SLF001
        {
            'CI_MERGE_REQUEST_SOURCE_BRANCH_NAME': 'task/demo',
            'CI_MERGE_REQUEST_TARGET_BRANCH_NAME': 'master',
        }
    )

    assert result.status == 'fail'
    assert ('Source branch', 'task/demo') in result.rows
    assert any(
        'only accepts promotions from integration branches' in issue for issue in result.issues
    )
    assert any('into an integration branch first' in issue.lower() for issue in result.issues)


def test_evaluate_fails_when_provider_context_is_incomplete() -> None:
    result = module._evaluate(  # noqa: SLF001
        {
            'GITHUB_BASE_REF': 'master',
        }
    )

    assert result.status == 'fail'
    assert result.rows == (('Release targets', module.RELEASE_TARGETS_TEXT),)
    assert result.issues == (
        'GitHub pull request context is incomplete; expected both GITHUB_HEAD_REF and GITHUB_BASE_REF.',
    )


def test_evaluate_delegates_to_shared_branch_promotion_evaluator(monkeypatch) -> None:
    seen = {}

    def _fake_evaluate_hosted_branch_promotion(  # noqa: ANN001
        *,
        provider,
        source_branch,
        target_branch,
    ):
        seen['provider'] = provider
        seen['source_branch'] = source_branch
        seen['target_branch'] = target_branch
        return module.CheckResult(status='pass', detail='delegated')

    monkeypatch.setattr(
        module,
        'evaluate_hosted_branch_promotion',
        _fake_evaluate_hosted_branch_promotion,
    )

    result = module._evaluate(  # noqa: SLF001
        {
            'GITHUB_HEAD_REF': 'refs/heads/submit/demo',
            'GITHUB_BASE_REF': 'origin/dev',
        }
    )

    assert result.status == 'pass'
    assert result.detail == 'delegated'
    assert seen == {
        'provider': 'github',
        'source_branch': 'submit/demo',
        'target_branch': 'dev',
    }


def test_main_emits_skip_message(monkeypatch) -> None:
    messages = []
    monkeypatch.delenv('CI_MERGE_REQUEST_SOURCE_BRANCH_NAME', raising=False)
    monkeypatch.delenv('CI_MERGE_REQUEST_TARGET_BRANCH_NAME', raising=False)
    monkeypatch.delenv('GITHUB_HEAD_REF', raising=False)
    monkeypatch.delenv('GITHUB_BASE_REF', raising=False)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == [
        'Branch promotion policy skipped: not running in merge/pull request CI context.'
    ]


def test_main_emits_failure_report(monkeypatch) -> None:
    reports = []
    monkeypatch.setenv('CI_MERGE_REQUEST_SOURCE_BRANCH_NAME', 'task/demo')
    monkeypatch.setenv('CI_MERGE_REQUEST_TARGET_BRANCH_NAME', 'master')
    monkeypatch.delenv('GITHUB_HEAD_REF', raising=False)
    monkeypatch.delenv('GITHUB_BASE_REF', raising=False)
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Branch promotion policy',
        rows=(
            ('Provider', 'gitlab'),
            ('Source branch', 'task/demo'),
            ('Target branch', 'master'),
            ('Allowed source branches', module.ALLOWED_INTEGRATION_SOURCES_TEXT),
        ),
        issues=(
            (
                'Release branch "master" only accepts promotions from integration '
                f'branches: {module.ALLOWED_INTEGRATION_SOURCES_TEXT}.'
            ),
            (
                'Promote the current source branch "task/demo" into an integration '
                f'branch first ({module.INTEGRATION_TARGETS_TEXT}), then promote that '
                'branch into master.'
            ),
        ),
        hint='export submit/* into dev first, then promote dev into master',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Branch promotion policy'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']
