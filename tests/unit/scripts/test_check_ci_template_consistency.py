"""Tests for scripts.checks.check_ci_template_consistency."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_ci_template_consistency as checker

# ============================================================================
# Helpers
# ============================================================================


def _seed_templates(root: Path, *, github_text: str, gitlab_text: str) -> None:
    """Write GitHub/GitLab template files under a temporary root."""
    github_rel = checker.TEMPLATE_PATHS['github']  # noqa: SLF001
    gitlab_rel = checker.TEMPLATE_PATHS['gitlab']  # noqa: SLF001
    github_path = root / github_rel
    gitlab_path = root / gitlab_rel
    github_path.parent.mkdir(parents=True, exist_ok=True)
    gitlab_path.parent.mkdir(parents=True, exist_ok=True)
    github_path.write_text(github_text, encoding='utf-8')
    gitlab_path.write_text(gitlab_text, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_passes_when_all_shared_tokens_exist(tmp_path: Path):
    content = '\n'.join(checker.SHARED_REQUIRED_TOKENS) + '\n'  # noqa: SLF001
    _seed_templates(tmp_path, github_text=content, gitlab_text=content)
    assert checker._collect_issues(tmp_path) == []  # noqa: SLF001


def test_collect_issues_detects_missing_shared_token(tmp_path: Path):
    all_tokens = list(checker.SHARED_REQUIRED_TOKENS)  # noqa: SLF001
    removed = all_tokens.pop()
    github_content = '\n'.join(all_tokens) + '\n'
    gitlab_content = '\n'.join(checker.SHARED_REQUIRED_TOKENS) + '\n'  # noqa: SLF001
    _seed_templates(tmp_path, github_text=github_content, gitlab_text=gitlab_content)

    issues = checker._collect_issues(tmp_path)  # noqa: SLF001
    assert any(removed in issue for issue in issues)
    assert any('github' in issue for issue in issues)


def test_collect_issues_detects_missing_template_file(tmp_path: Path):
    github_rel = checker.TEMPLATE_PATHS['github']  # noqa: SLF001
    github_path = tmp_path / github_rel
    github_path.parent.mkdir(parents=True, exist_ok=True)
    github_path.write_text('placeholder\n', encoding='utf-8')

    issues = checker._collect_issues(tmp_path)  # noqa: SLF001
    assert any('Missing CI template' in issue for issue in issues)


def test_shared_required_tokens_include_refactor_and_cross_platform_contract():
    tokens = checker.SHARED_REQUIRED_TOKENS  # noqa: SLF001
    assert any('discover_refactor_opportunities' in token for token in tokens)
    assert any('discover_skill_opportunities' in token for token in tokens)
    assert any('check_cross_platform_compat --report-path' in token for token in tokens)


def test_shared_required_tokens_include_repo_bootstrapped_mcp_smoke():
    tokens = checker.SHARED_REQUIRED_TOKENS  # noqa: SLF001
    assert any(
        'python -m scripts.sync.sync_local_mcp_config --ensure-venv' in token for token in tokens
    )
    assert any(
        'python -m scripts.run.run_mcp_smoke --mcp-config .ai/mcp/mcp.json --ensure-venv --required-services-from-diff'
        in token
        for token in tokens
    )


def test_shared_required_tokens_include_scoped_pre_commit_and_diff_gitleaks():
    tokens = checker.SHARED_REQUIRED_TOKENS  # noqa: SLF001
    assert any(
        'run_scoped_pre_commit --pre-commit-config .pre-commit-fast.yaml' in token
        for token in tokens
    )
    assert any('gitleaks detect --source . --log-opts' in token for token in tokens)


def test_repo_gitlab_template_bootstraps_git_for_slim_images():
    gitlab_rel = checker.TEMPLATE_PATHS['gitlab']  # noqa: SLF001
    content = (checker.repo_root() / gitlab_rel).read_text(encoding='utf-8')

    assert 'if ! command -v git >/dev/null 2>&1; then' in content
    assert 'missing_packages="${missing_packages} git"' in content
    assert 'apt-get install -y --no-install-recommends ${missing_packages}' in content
    assert 'apk add --no-cache ${missing_packages}' in content
    assert 'microdnf install -y ${missing_packages}' in content


def test_repo_gitlab_template_bootstraps_actionlint_for_github_ci_targets():
    gitlab_rel = checker.TEMPLATE_PATHS['gitlab']  # noqa: SLF001
    content = (checker.repo_root() / gitlab_rel).read_text(encoding='utf-8')

    assert '\\\\.config/ci/github-actions\\\\.yml\\\\.template' in content
    assert '\\\\.github/workflows/.*' in content


def test_repo_gitlab_template_pins_duckdb_for_arm64_legacy_compat_lanes():
    gitlab_rel = checker.TEMPLATE_PATHS['gitlab']  # noqa: SLF001
    content = (checker.repo_root() / gitlab_rel).read_text(encoding='utf-8')

    assert 'requirements-gitlab-python-compat-aarch64.txt' in content
    assert '3.7|3.8)' in content
    assert (
        'uv pip install --system -c "${compat_constraints}" -r .config/requirements/requirements-dev.txt'
        in content
    )
    assert (
        'python -m pip install -c "${compat_constraints}" -r .config/requirements/requirements-dev.txt'
        in content
    )


def test_repo_templates_scope_precommit_and_raw_gitleaks_to_diff():
    for rel_path in checker.TEMPLATE_PATHS.values():  # noqa: SLF001
        content = (checker.repo_root() / rel_path).read_text(encoding='utf-8')
        assert 'run_scoped_pre_commit --pre-commit-config .pre-commit-fast.yaml' in content
        assert 'gitleaks detect --source . --log-opts' in content


def test_repo_templates_disable_repo_wide_cov_fail_in_hosted_full_test_lanes():
    expected_counts = {'github': 4, 'gitlab': 4}
    command = 'python -m scripts.run.run_tests --no-cov-fail'

    for name, rel_path in checker.TEMPLATE_PATHS.items():  # noqa: SLF001
        content = (checker.repo_root() / rel_path).read_text(encoding='utf-8')
        assert content.count(command) == expected_counts[name]


def test_main_emits_failure_report_when_templates_drift(monkeypatch, tmp_path: Path):
    reports = []

    monkeypatch.setattr(checker, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        checker,
        '_collect_issues',
        lambda _root: [
            'Missing shared CI token in github: "python -m scripts.checks.check_cli_config"'
        ],
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = checker.main()

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'CI template consistency',
        rows=[('Templates', len(checker.TEMPLATE_PATHS))],
        issues=['Missing shared CI token in github: "python -m scripts.checks.check_cli_config"'],
        hint='keep GitHub and GitLab CI templates aligned on shared required governance tokens',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'CI template consistency'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_main_emits_success_when_templates_are_consistent(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(checker, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(checker, '_collect_issues', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = checker.main()

    assert exit_code == 0
    assert messages == ['CI template consistency passed.']
