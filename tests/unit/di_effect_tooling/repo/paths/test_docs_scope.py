"""Tests for di_effect_tooling.repo.paths.docs_scope."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.paths.docs_scope import is_ssot_doc_path
from di_effect_tooling.repo.paths.docs_scope import resolve_docs_root
from di_effect_tooling.repo.paths.docs_scope import resolve_ssot_roots

# ============================================================================
# Tests
# ============================================================================


def test_is_ssot_doc_path_accepts_domain_roots() -> None:
    assert is_ssot_doc_path('docs/architecture/runtime-contract.md') is True
    assert is_ssot_doc_path('docs/studies/runtime-contract.md') is False


def test_resolve_docs_root_resolves_relative_to_repo_root(tmp_path: Path) -> None:
    resolved = resolve_docs_root('docs', repo_root=tmp_path)

    assert resolved == (tmp_path / 'docs').resolve()


def test_resolve_ssot_roots_returns_domain_roots_in_order(tmp_path: Path) -> None:
    architecture = tmp_path / 'docs' / 'architecture'
    guides = tmp_path / 'docs' / 'guides'
    architecture.mkdir(parents=True, exist_ok=True)
    guides.mkdir(parents=True, exist_ok=True)

    assert resolve_ssot_roots(repo_root=tmp_path) == (
        architecture.resolve(),
        guides.resolve(),
    )
