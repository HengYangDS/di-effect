"""Tests for git.commands — pure helpers and repo-aware functions."""

# ============================================================================
# Imports
# ============================================================================

from unittest.mock import patch

import di_effect_tooling.git.commands as mod
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Helpers
# ============================================================================

ROOT = repo_root()

# ============================================================================
# git_head_branch
# ============================================================================


def test_git_head_branch():
    branch = mod.git_head_branch(ROOT)
    assert isinstance(branch, str)
    assert len(branch) > 0


# ============================================================================
# git_head_sha
# ============================================================================


def test_git_head_sha():
    sha = mod.git_head_sha(ROOT)
    assert isinstance(sha, str)
    assert len(sha) == 40  # full SHA


def test_git_head_sha_short():
    sha = mod.git_head_sha(ROOT, short=True)
    assert isinstance(sha, str)
    assert 7 <= len(sha) <= 12


# ============================================================================
# git_is_dirty
# ============================================================================


def test_git_is_dirty():
    result = mod.git_is_dirty(ROOT)
    assert isinstance(result, bool)


# ============================================================================
# git_ref_exists
# ============================================================================


def test_git_ref_exists_head():
    assert mod.git_ref_exists(ROOT, 'HEAD') is True


def test_git_ref_exists_nonexistent():
    assert mod.git_ref_exists(ROOT, 'nonexistent_branch_xyz_123') is False


# ============================================================================
# git_ls_files
# ============================================================================


def test_git_ls_files_python():
    files = mod.git_ls_files(ROOT, ['packages/'], suffixes=['.py'])
    assert isinstance(files, list)
    assert all(str(f).endswith('.py') for f in files)
    assert len(files) > 0


def test_git_ls_files_with_suffix_filter():
    files = mod.git_ls_files(ROOT, ['docs/'], suffixes=['.md'])
    assert isinstance(files, list)
    assert all(str(f).endswith('.md') for f in files)


# ============================================================================
# resolve_upstream
# ============================================================================


def test_resolve_upstream():
    result = mod.resolve_upstream(ROOT)
    # Returns a string (branch ref or fallback)
    assert isinstance(result, str)


def test_resolve_remote_default_branch():
    result = mod.resolve_remote_default_branch(ROOT)
    assert result is None or isinstance(result, str)


# ============================================================================
# resolve_diff_base
# ============================================================================


def test_resolve_diff_base_explicit():
    result = mod.resolve_diff_base(ROOT, 'HEAD~1')
    assert isinstance(result, str)
    assert result == 'HEAD~1'


def test_resolve_diff_base_auto():
    result = mod.resolve_diff_base(ROOT, None)
    assert isinstance(result, str)


def test_resolve_diff_base_prefers_remote_default_branch():
    with patch.object(mod, 'resolve_upstream', return_value=None), patch.object(
        mod, 'resolve_remote_default_branch', return_value='origin/develop'
    ):
        result = mod.resolve_diff_base(ROOT, None)
    assert result == 'origin/develop'


def test_resolve_diff_base_prefers_head_parent_without_remote_default():
    seen = []

    def _fake_ref_exists(_root, ref):  # noqa: ANN001
        seen.append(ref)
        return ref == 'HEAD~1'

    with patch.object(mod, 'resolve_upstream', return_value=None), patch.object(
        mod, 'resolve_remote_default_branch', return_value=None
    ), patch.object(mod, 'git_ref_exists', side_effect=_fake_ref_exists):
        result = mod.resolve_diff_base(ROOT, None, use_upstream=False)
    assert result == 'HEAD~1'
    assert seen == ['HEAD~1']


def test_resolve_diff_base_appends_generic_fallbacks_after_custom_candidates():
    seen = []

    def _fake_ref_exists(_root, ref):  # noqa: ANN001
        seen.append(ref)
        return ref == 'HEAD~1'

    with patch.object(mod, 'resolve_upstream', return_value=None), patch.object(
        mod, 'resolve_remote_default_branch', return_value=None
    ), patch.object(mod, 'git_ref_exists', side_effect=_fake_ref_exists):
        result = mod.resolve_diff_base(
            ROOT,
            None,
            use_upstream=False,
            fallback=('origin/custom-default',),
        )
    assert result == 'HEAD~1'
    assert seen == ['origin/custom-default', 'HEAD~1']


# ============================================================================
# git_changed_files
# ============================================================================


def test_git_changed_files():
    files = mod.git_changed_files(ROOT, base='HEAD~1', head='HEAD')
    assert isinstance(files, list)


def test_git_changed_files_skips_untracked_query_when_disabled(monkeypatch):
    calls = []
    monkeypatch.delenv('DI_EFFECT_CHANGED_FILES_MANIFEST', raising=False)
    monkeypatch.setattr(mod, '_MANIFEST_CACHE', ('', None, None))

    def _fake_git_lines(_root, args):  # noqa: ANN001
        calls.append(tuple(args))
        if '--cached' in args:
            return ['b.py']
        return ['a.py']

    with patch.object(mod, '_git_lines', side_effect=_fake_git_lines):
        files = mod.git_changed_files(ROOT, base=None, head=None, include_untracked=False)
    assert files == ['a.py', 'b.py']
    assert not any(args[:2] == ('ls-files', '--others') for args in calls)


def test_git_changed_files_prefers_manifest_scope(monkeypatch, tmp_path):
    manifest = tmp_path / 'changed-files.txt'
    manifest.write_text(
        'scripts/run/run_policy.py\nscripts/run/run_policy.py\nREADME.md\n', encoding='utf-8'
    )
    monkeypatch.setenv('DI_EFFECT_CHANGED_FILES_MANIFEST', str(manifest))
    mod._MANIFEST_CACHE = ('', None, None)  # noqa: SLF001

    with patch.object(mod, '_git_lines', side_effect=AssertionError('git should not run')):
        files = mod.git_changed_files(tmp_path, base=None, head=None, include_untracked=False)
    assert files == ['scripts/run/run_policy.py', 'README.md']


def test_git_changed_files_ignores_manifest_for_ref_diff(monkeypatch, tmp_path):
    manifest = tmp_path / 'changed-files.txt'
    manifest.write_text('README.md\n', encoding='utf-8')
    monkeypatch.setenv('DI_EFFECT_CHANGED_FILES_MANIFEST', str(manifest))
    mod._MANIFEST_CACHE = ('', None, None)  # noqa: SLF001

    with patch.object(mod, '_git_lines', return_value=['docs/guide.md']):
        files = mod.git_changed_files(tmp_path, base='HEAD~1', head='HEAD')
    assert files == ['docs/guide.md']


# ============================================================================
# git_diff_files
# ============================================================================


def test_git_diff_files():
    files = mod.git_diff_files(ROOT, base='HEAD~1', head='HEAD')
    assert isinstance(files, list)


# ============================================================================
# _run_git / _git_output / _git_lines
# ============================================================================


def test_run_git_returns_string():
    result = mod._run_git(ROOT, ['status', '--porcelain'])  # noqa: SLF001
    assert isinstance(result, str)


def test_git_output():
    output = mod._git_output(ROOT, ['rev-parse', 'HEAD'])  # noqa: SLF001
    assert len(output.strip()) == 40


def test_git_lines():
    lines = mod._git_lines(ROOT, ['log', '--oneline', '-1'])  # noqa: SLF001
    assert len(lines) >= 1
