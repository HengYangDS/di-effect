"""Tests for cheap changed-scope repo-state helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.runtime.changed_scope.repo_state as module

# ============================================================================
# Tests
# ============================================================================


def test_compute_globbed_repo_state_skips_excluded_dirty_paths(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = []

    monkeypatch.setattr(module, 'git_head_sha', lambda _root: 'head-sha')
    monkeypatch.setattr(
        module,
        'resolve_effective_changed_scope_paths',
        lambda *_args, **_kwargs: ('var/generated.json', 'docs/guide.md'),
    )
    monkeypatch.setattr(
        module,
        '_dirty_token',
        lambda _root, rel: calls.append(rel) or f'{rel}:token',
    )

    result = module.compute_globbed_repo_state(
        tmp_path,
        path_globs=('**',),
        exclude_globs=('var/**',),
    )

    assert result == {'head': 'head-sha', 'dirty': module.digest_text('docs/guide.md:token')}
    assert calls == ['docs/guide.md']


def test_repo_state_cache_hit_accepts_unmodified_scoped_head_transition(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = []

    def _clean(root: Path, old_head: str, new_head: str, **kwargs: object) -> bool:
        calls.append((root, old_head, new_head, kwargs))
        return True

    monkeypatch.setattr(module, '_git_pathspec_diff_clean', _clean)

    assert module.repo_state_cache_hit(
        tmp_path,
        {'head': 'old', 'dirty': 'same', 'runtime': 'same'},
        {'head': 'new', 'dirty': 'same', 'runtime': 'same'},
        path_globs=('docs/**/*.md',),
        static_paths=(tmp_path / 'pyproject.toml',),
    )
    assert calls == [
        (
            tmp_path,
            'old',
            'new',
            {
                'path_globs': ('docs/**/*.md',),
                'exclude_globs': (),
                'static_paths': {'pyproject.toml'},
            },
        )
    ]


def test_repo_state_cache_hit_rejects_dirty_state_mismatch(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        module,
        '_git_pathspec_diff_clean',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('git diff should not run when dirty tokens differ')
        ),
    )

    assert not module.repo_state_cache_hit(
        tmp_path,
        {'head': 'old', 'dirty': 'old-dirty'},
        {'head': 'new', 'dirty': 'new-dirty'},
        path_globs=('**/*.py',),
    )
