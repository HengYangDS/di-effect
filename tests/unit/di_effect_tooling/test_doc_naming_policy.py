"""Tests for doc naming policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from datetime import date
from pathlib import Path

import pytest

import di_effect_tooling.repo.docs.governance.naming.defaults as doc_naming_defaults
import di_effect_tooling.repo.docs.governance.naming.exceptions as doc_naming_exceptions
import di_effect_tooling.repo.docs.governance.naming.normalization as doc_naming_normalization
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    defaults = doc_naming_defaults.DEFAULTS
    assert defaults.general_pattern.startswith('^[a-z]')
    assert defaults.release_notes_pattern.startswith('^release-notes-v')
    assert defaults.governed_root == 'docs'
    assert defaults.docs_convention_files == (
        'README.md',
        'CHANGELOG.md',
    )
    assert 'LICENSE' in defaults.repo_convention_files
    assert 'README.md' in defaults.repo_convention_files
    assert 'SKILL.md' in defaults.repo_convention_files
    assert defaults.root_allow_files == ('AGENTS.md',)
    assert isinstance(defaults.ordered_dirs, tuple)
    assert defaults.ordered_dirs == ()


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'doc_naming.toml'
    write_toml_mapping(
        policy_path,
        {
            'meta': {
                'version': 4,
                'owner': 'architecture-committee',
                'updated': '2026-03-27',
            },
            'patterns': {
                'general': r'^[a-z][a-z0-9-]*\.md$',
                'ordered': r'^\d{2}-[a-z][a-z0-9-]*\.md$',
                'adr': r'^adr-\d{3}-[a-z0-9-]+\.md$',
                'release_notes': r'^release-notes-v\d+\.\d+\.\d+\.md$',
                'forbidden': r'^\d{2}_[A-Z]',
            },
            'scope': {'governed_root': 'docs-custom'},
            'governance': {'review_window_days': 14},
            'allow': {
                'docs_convention_files': [
                    {
                        'name': 'README.md',
                        'owner': 'architecture-committee',
                        'reason': 'Directory index convention file.',
                        'expires_on': '2027-03-27',
                    },
                    {
                        'name': 'CHANGELOG.md',
                        'owner': 'architecture-committee',
                        'reason': 'Release-history convention file.',
                        'expires_on': '2027-03-27',
                    },
                ],
                'repo_convention_files': [
                    {
                        'name': 'README.md',
                        'owner': 'architecture-committee',
                        'reason': 'Repository index convention file.',
                        'expires_on': '2027-03-27',
                    },
                    {
                        'name': 'LICENSE',
                        'owner': 'architecture-committee',
                        'reason': 'Repository legal notice file.',
                        'expires_on': '2027-03-27',
                    },
                    {
                        'name': 'SKILL.md',
                        'owner': 'architecture-committee',
                        'reason': 'Skill entrypoint convention file.',
                        'expires_on': '2027-03-27',
                    },
                ],
                'root_allow_files': [
                    {
                        'path': 'AGENTS.md',
                        'owner': 'architecture-committee',
                        'reason': 'Root agent entrypoint.',
                        'expires_on': '2027-03-27',
                    }
                ],
                'ordered_dirs': [
                    {
                        'name': 'dec',
                        'owner': 'architecture-committee',
                        'reason': 'Decision series ordering.',
                        'expires_on': '2027-03-27',
                    },
                    {
                        'name': 'blueprint',
                        'owner': 'architecture-committee',
                        'reason': 'Blueprint series ordering.',
                        'expires_on': '2027-03-27',
                    },
                ],
            },
        },
    )
    monkeypatch.setenv('DI_EFFECT_DOC_NAMING_POLICY_PATH', str(policy_path))
    module = importlib.reload(doc_naming_defaults)
    try:
        defaults = module.DEFAULTS
        assert defaults.governed_root == 'docs-custom'
        assert defaults.general_pattern == '^[a-z][a-z0-9-]*\\.md$'
        assert defaults.release_notes_pattern == '^release-notes-v\\d+\\.\\d+\\.\\d+\\.md$'
        assert defaults.exempt_files == ('README.md', 'CHANGELOG.md')
        assert defaults.repo_convention_files == ('README.md', 'LICENSE', 'SKILL.md')
        assert defaults.root_allow_files == ('AGENTS.md',)
        assert defaults.ordered_dirs == ('dec', 'blueprint')
        assert defaults.docs_convention_files == ('README.md', 'CHANGELOG.md')
    finally:
        monkeypatch.delenv('DI_EFFECT_DOC_NAMING_POLICY_PATH', raising=False)
        importlib.reload(module)


def test_policy_rejects_expired_exception_entry(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    policy_path = tmp_path / 'doc_naming.toml'
    write_toml_mapping(
        policy_path,
        {
            'meta': {
                'version': 4,
                'owner': 'architecture-committee',
                'updated': '2026-03-27',
            },
            'patterns': {
                'general': r'^[a-z][a-z0-9-]*\.md$',
                'ordered': r'^\d{2}-[a-z][a-z0-9-]*\.md$',
                'adr': r'^adr-\d{3}-[a-z0-9-]+\.md$',
                'release_notes': r'^release-notes-v\d+\.\d+\.\d+\.md$',
                'forbidden': r'^\d{2}_[A-Z]',
            },
            'scope': {'governed_root': 'docs'},
            'allow': {
                'docs_convention_files': [
                    {
                        'name': 'README.md',
                        'owner': 'architecture-committee',
                        'reason': 'Directory index convention file.',
                        'expires_on': '2020-01-01',
                    }
                ]
            },
        },
    )
    monkeypatch.setenv('DI_EFFECT_DOC_NAMING_POLICY_PATH', str(policy_path))
    try:
        with pytest.raises(ValueError, match='expired on 2020-01-01'):
            importlib.reload(doc_naming_defaults)
    finally:
        monkeypatch.delenv('DI_EFFECT_DOC_NAMING_POLICY_PATH', raising=False)
        importlib.reload(doc_naming_defaults)


def test_exception_tuple_rejects_entry_inside_review_window(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        doc_naming_exceptions,
        'current_utc_date',
        lambda: date(2026, 3, 1),
    )

    with pytest.raises(ValueError, match='enters the 30-day review window'):
        doc_naming_exceptions.as_exception_tuple(  # noqa: SLF001
            [
                {
                    'name': 'README.md',
                    'owner': 'architecture-committee',
                    'reason': 'Directory index convention file.',
                    'expires_on': '2026-03-31',
                }
            ],
            label='allow.docs_convention_files',
            value_field='name',
            value_kind='filename',
            review_window_days=30,
        )


def test_repo_filename_normalization_allows_non_markdown_basename() -> None:
    assert (
        doc_naming_normalization.normalize_repo_filename(
            'LICENSE', label='allow.repo_convention_files.name'
        )
        == 'LICENSE'
    )


def test_repo_filename_normalization_rejects_paths() -> None:
    with pytest.raises(ValueError, match='single repo filename'):
        doc_naming_normalization.normalize_repo_filename(  # noqa: SLF001
            'docs/LICENSE',
            label='allow.repo_convention_files.name',
        )
