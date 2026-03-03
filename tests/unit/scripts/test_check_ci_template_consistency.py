"""Tests for scripts.checks.check_ci_template_consistency."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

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
