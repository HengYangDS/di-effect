"""Tests for git changed-scope and diff-base helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from unittest.mock import patch

import pytest

import di_effect_tooling.git.commands.changes as git_changes
import di_effect_tooling.process.changed_scope as process_changed_scope
import di_effect_tooling.process.control_plane_env as control_plane_env
import di_effect_tooling.repo.runtime.changed_scope.governance_facts.payload as governance_facts
from di_effect_tooling.repo.runtime.paths.root import repo_root
from tests._json import write_json_mapping_file

# ============================================================================
# Test Data
# ============================================================================

ROOT = repo_root()

# ============================================================================
# Private Helpers
# ============================================================================


def _clear_changed_scope_cache() -> None:
    process_changed_scope._GOVERNANCE_FACTS_CACHE = ('', None, None)  # noqa: SLF001


# ============================================================================
# Tests
# ============================================================================


def test_resolve_diff_base_explicit() -> None:
    result = git_changes.resolve_diff_base(ROOT, 'HEAD~1')
    assert isinstance(result, str)
    assert result == 'HEAD~1'


def test_resolve_diff_base_auto() -> None:
    result = git_changes.resolve_diff_base(ROOT, None)
    assert isinstance(result, str)


def test_resolve_diff_base_prefers_remote_default_branch() -> None:
    with (
        patch.object(git_changes, 'resolve_upstream', return_value=None),
        patch.object(
            git_changes,
            'resolve_remote_default_branch',
            return_value='origin/develop',
        ),
    ):
        result = git_changes.resolve_diff_base(ROOT, None)
    assert result == 'origin/develop'


def test_resolve_diff_base_prefers_head_parent_without_remote_default() -> None:
    seen = []

    def _fake_ref_exists(_root: object, ref: object) -> object:  # noqa: ANN001
        seen.append(ref)
        return ref == 'HEAD~1'

    with (
        patch.object(git_changes, 'resolve_upstream', return_value=None),
        patch.object(
            git_changes,
            'resolve_remote_default_branch',
            return_value=None,
        ),
        patch.object(git_changes, 'git_ref_exists', side_effect=_fake_ref_exists),
    ):
        result = git_changes.resolve_diff_base(ROOT, None, use_upstream=False)
    assert result == 'HEAD~1'
    assert seen == ['HEAD~1']


def test_resolve_diff_base_appends_generic_fallbacks_after_custom_candidates() -> None:
    seen = []

    def _fake_ref_exists(_root: object, ref: object) -> object:  # noqa: ANN001
        seen.append(ref)
        return ref == 'HEAD~1'

    with (
        patch.object(git_changes, 'resolve_upstream', return_value=None),
        patch.object(
            git_changes,
            'resolve_remote_default_branch',
            return_value=None,
        ),
        patch.object(git_changes, 'git_ref_exists', side_effect=_fake_ref_exists),
    ):
        result = git_changes.resolve_diff_base(
            ROOT,
            None,
            use_upstream=False,
            fallback=('origin/custom-default',),
        )
    assert result == 'HEAD~1'
    assert seen == ['origin/custom-default', 'HEAD~1']


def test_git_changed_files_uses_ref_diff_without_repo_history_dependency() -> None:
    calls = []

    def _fake_git_lines(_root: object, args: object) -> object:  # noqa: ANN001
        calls.append(tuple(args))
        return ['docs/guide.md']

    with patch.object(git_changes, '_git_lines', side_effect=_fake_git_lines):
        files = git_changes.git_changed_files(ROOT, base='HEAD~1', head='HEAD')

    assert files == ['docs/guide.md']
    assert calls == [
        ('diff', '--name-only', '--ignore-cr-at-eol', 'HEAD~1', 'HEAD'),
    ]


def test_git_changed_files_skips_untracked_query_when_disabled() -> None:
    calls = []
    _clear_changed_scope_cache()

    def _fake_git_lines(_root: object, args: object) -> object:  # noqa: ANN001
        calls.append(tuple(args))
        if '--cached' in args:
            return ['b.py']
        return ['a.py']

    with patch.object(git_changes, '_git_lines', side_effect=_fake_git_lines):
        files = git_changes.git_changed_files(ROOT, base=None, head=None, include_untracked=False)
    assert files == ['a.py', 'b.py']
    assert (
        'diff',
        '--name-only',
        '--ignore-cr-at-eol',
        '--diff-filter=ACDMRT',
    ) in calls
    assert (
        'diff',
        '--name-only',
        '--ignore-cr-at-eol',
        '--cached',
        '--diff-filter=ACDMRT',
    ) in calls
    assert not any(args[:2] == ('ls-files', '--others') for args in calls)


def test_git_changed_files_filters_volatile_changed_scope_artifacts() -> None:
    _clear_changed_scope_cache()

    def _fake_git_lines(_root: object, args: object) -> object:  # noqa: ANN001
        if '--cached' in args:
            return [
                'var/artifacts/coordination/kernel_convergence_chat_handoff.runtime_output_kernel.md'
            ]
        if args[:2] == ['ls-files', '--others']:
            return [
                'var/artifacts/coordination/kernel_convergence_chat_handoff.md',
                '.merge_file_XaljJ6',
                'README.md',
            ]
        return ['docs/guide.md']

    with patch.object(git_changes, '_git_lines', side_effect=_fake_git_lines):
        files = git_changes.git_changed_files(ROOT, base=None, head=None)

    assert files == ['docs/guide.md', 'README.md']


def test_git_changed_files_uses_git_when_no_bound_scope(tmp_path: Path) -> None:
    _clear_changed_scope_cache()

    with patch.object(git_changes, '_git_lines', return_value=['docs/from-git.md']):
        files = git_changes.git_changed_files(
            tmp_path, base=None, head=None, include_untracked=False
        )
    assert files == ['docs/from-git.md']


def test_git_changed_files_can_bypass_bound_scope_for_explicit_working_tree() -> None:
    _clear_changed_scope_cache()

    def _fake_git_lines(_root: object, args: object) -> object:  # noqa: ANN001
        if '--cached' in args:
            return ['tracked_cached.py']
        if args[:2] == ['ls-files', '--others']:
            return ['untracked.py']
        return ['tracked.py']

    with patch.object(git_changes, '_git_lines', side_effect=_fake_git_lines):
        files = git_changes.git_changed_files(
            ROOT,
            base=None,
            head=None,
            allow_bound_scope=False,
        )

    assert files == ['tracked.py', 'tracked_cached.py', 'untracked.py']


def test_git_changed_files_working_tree_scope_includes_deleted_paths() -> None:
    _clear_changed_scope_cache()

    def _fake_git_lines(_root: object, args: object) -> object:  # noqa: ANN001
        if args[:2] == ['ls-files', '--others']:
            return []
        if '--cached' in args:
            return ['deleted_staged.py']
        return ['deleted_unstaged.py']

    with patch.object(git_changes, '_git_lines', side_effect=_fake_git_lines):
        files = git_changes.git_changed_files(
            ROOT,
            base=None,
            head=None,
            allow_bound_scope=False,
        )

    assert files == ['deleted_unstaged.py', 'deleted_staged.py']


def test_git_changed_files_prefers_governance_facts_scope(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    manifest = tmp_path / 'governance-facts.json'
    payload = governance_facts.build_governance_facts_payload(
        paths=['docs/guide.md', 'packages/demo.py'],
        activation_payload={
            'skills': [{'name': 'di-effect-code-change-implementation'}],
            'summary': {'skill_count': 1, 'unmatched_path_count': 0},
        },
    )
    write_json_mapping_file(manifest, payload, indent=2, sort_keys=True)
    monkeypatch.setenv(control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV, str(manifest))
    _clear_changed_scope_cache()

    with patch.object(git_changes, '_git_lines', side_effect=AssertionError('git should not run')):
        files = git_changes.git_changed_files(
            tmp_path,
            base=None,
            head=None,
            include_untracked=False,
        )
    assert files == ['docs/guide.md', 'packages/demo.py']


def test_git_changed_files_ignores_manifest_for_ref_diff(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _clear_changed_scope_cache()

    with patch.object(git_changes, '_git_lines', return_value=['docs/guide.md']):
        files = git_changes.git_changed_files(tmp_path, base='HEAD~1', head='HEAD')
    assert files == ['docs/guide.md']
