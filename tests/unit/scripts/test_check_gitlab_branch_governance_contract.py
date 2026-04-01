"""Tests for scripts.checks.check_gitlab_branch_governance_contract."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.repo.gitlab_branch_governance_policy as gitlab_branch_governance_policy
from scripts.checks import check_gitlab_branch_governance_contract as module

# ============================================================================
# Helpers
# ============================================================================


def _write_contributing_doc(path: Path, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        '\n'.join(
            [
                '# Contributing',
                '',
                '### GitLab Admin Baseline',
                '',
                gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_DOC_MARKER_BEGIN,
                body,
                gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_DOC_MARKER_END,
                '',
            ]
        ),
        encoding='utf-8',
    )


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_passes_when_contract_is_consistent(tmp_path: Path) -> None:
    _write_contributing_doc(
        tmp_path / module.CONTRIBUTING_DOC_REL,
        gitlab_branch_governance_policy.render_gitlab_admin_baseline_markdown(),
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_reports_doc_block_drift(tmp_path: Path) -> None:
    _write_contributing_doc(
        tmp_path / module.CONTRIBUTING_DOC_REL,
        '- stale block',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert any('GitLab admin baseline block must match' in issue for issue in issues)


def test_collect_issues_accepts_wrapped_markdown_block(tmp_path: Path) -> None:
    wrapped_body = '\n'.join(
        [
            '- Canonical contract: `.config/tooling/repo/gitlab_branch_governance.toml`.',
            '- Validate locally: `python -m scripts.checks.check_gitlab_branch_governance_contract`.',
            '- Export locally: `python -m scripts.generate.export_gitlab_branch_governance_admin --format markdown|json [--output <path>]`.',
            '- Protect local-only execution branches `task/*` with no developer push and no merge.',
            '  Those branches are local execution state and stay off the canonical remote.',
            '- Protect local-only proof branches `integration/*` with no developer push and no merge.',
            '  Those branches are local proof state and stay off the canonical remote.',
            '- Keep `submit/*` as the only developer-publishable review branch surface. Developers',
            '  may push it, but merging `submit/*` into `dev` still requires `maintainer`',
            '  authority and approval.',
            '- Protect integration branches `dev`, `develop` with no direct push. The canonical',
            '  shared branch is `dev`; allow merges only from `submit/*`, set merge authority to',
            '  `maintainer`, and require approval.',
            '- Protect release branches `master` with no direct push. Allow merges only from `dev`,',
            '  `develop`, set merge authority to `maintainer`, and require approval.',
            '- Enable merge checks that are edition-agnostic: pipeline must pass, discussions must',
            '  be resolved, squash-on-merge is `required_or_strongly_preferred`, and source-branch',
            '  deletion is `preferred`.',
        ]
    )
    _write_contributing_doc(tmp_path / module.CONTRIBUTING_DOC_REL, wrapped_body)

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_reports_branch_alignment_drift(tmp_path: Path, monkeypatch) -> None:
    _write_contributing_doc(
        tmp_path / module.CONTRIBUTING_DOC_REL,
        gitlab_branch_governance_policy.render_gitlab_admin_baseline_markdown(),
    )
    monkeypatch.setattr(
        module.branch_promotion_policy, 'BRANCH_PROMOTION_REVIEW_BRANCH_PREFIX', 'review/'
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert any('review.prefixes must equal review/' in issue for issue in issues)


def test_main_emits_failure_report(monkeypatch, tmp_path: Path) -> None:
    reports = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda root: ['docs/onboarding/contributing.md GitLab admin baseline block must match'],
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert len(reports) == 1
    _, kwargs = reports[0]
    assert kwargs['report_title'] == 'GitLab branch governance contract'
    assert kwargs['report_type'] == 'check_failure'


def test_main_emits_success(monkeypatch, tmp_path: Path) -> None:
    messages = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_issues', lambda root: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['GitLab branch governance contract passed.']
