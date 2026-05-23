"""Tests for policy fingerprint contracts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy.contracts.fingerprint import compute_cache_key
from di_effect_tooling.repo.policy.contracts.fingerprint import (
    compute_repo_path_content_fingerprint,
)
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_compute_cache_key_is_worktree_neutral_when_root_is_declared(tmp_path: Path) -> None:
    first = tmp_path / 'first'
    second = tmp_path / 'second'

    assert compute_cache_key([first / 'packages' / 'a'], root=first) == compute_cache_key(
        [second / 'packages' / 'a'],
        root=second,
    )


def test_compute_repo_path_content_fingerprint_is_worktree_neutral(tmp_path: Path) -> None:
    first = tmp_path / 'first'
    second = tmp_path / 'second'
    for root in (first, second):
        (root / 'packages' / 'demo').mkdir(parents=True)
        write_toml_text_file(
            root / 'packages' / 'demo' / 'pyproject.toml',
            '[project]\nname = "demo"\n',
        )

    assert compute_repo_path_content_fingerprint(
        first,
        [first / 'packages' / 'demo' / 'pyproject.toml'],
    ) == compute_repo_path_content_fingerprint(
        second,
        [second / 'packages' / 'demo' / 'pyproject.toml'],
    )
