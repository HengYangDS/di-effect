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
