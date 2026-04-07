"""Tests for doc naming policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from datetime import date

import pytest

import di_effect_tooling.repo.doc_naming_policy as doc_naming_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert doc_naming_policy.DOC_NAMING_GENERAL_PATTERN.startswith('^[a-z]')
    assert doc_naming_policy.DOC_NAMING_GOVERNED_ROOT == 'docs'
    assert doc_naming_policy.DOC_NAMING_EXCEPTION_REVIEW_WINDOW_DAYS == 30
    assert doc_naming_policy.DOC_NAMING_DOCS_CONVENTION_FILES == (
        'README.md',
        'CHANGELOG.md',
    )
    assert 'LICENSE' in doc_naming_policy.DOC_NAMING_REPO_CONVENTION_FILES
    assert 'README.md' in doc_naming_policy.DOC_NAMING_REPO_CONVENTION_FILES
    assert 'SKILL.md' in doc_naming_policy.DOC_NAMING_REPO_CONVENTION_FILES
    assert doc_naming_policy.DOC_NAMING_ROOT_ALLOW_FILES == ('AGENTS.md',)
    assert isinstance(doc_naming_policy.DOC_NAMING_ORDERED_DIRS, tuple)
    assert doc_naming_policy.DOC_NAMING_ORDERED_DIRS == ()
    assert doc_naming_policy.DOC_NAMING_DOCS_CONVENTION_FILE_EXCEPTIONS[0].owner == (
        'architecture-committee'
    )
    assert isinstance(
        doc_naming_policy.DOC_NAMING_DOCS_CONVENTION_FILE_EXCEPTIONS[0].expires_on,
        date,
    )
    # Legacy aliases still work
    assert doc_naming_policy.DOC_NAMING_NAME_PATTERN == doc_naming_policy.DOC_NAMING_GENERAL_PATTERN
    assert (
        doc_naming_policy.DOC_NAMING_EXEMPT_FILES
        == doc_naming_policy.DOC_NAMING_DOCS_CONVENTION_FILES
    )


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'doc_naming.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[meta]',
                'version = 4',
                'owner = "architecture-committee"',
                'updated = "2026-03-27"',
                '',
                '[patterns]',
                'general = "^[a-z][a-z0-9-]*\\\\.md$"',
                'ordered = "^\\\\d{2}-[a-z][a-z0-9-]*\\\\.md$"',
                'adr = "^adr-\\\\d{3}-[a-z0-9-]+\\\\.md$"',
                'forbidden = "^\\\\d{2}_[A-Z]"',
                '',
                '[scope]',
                'governed_root = "docs-custom"',
                '',
                '[governance]',
                'review_window_days = 14',
                '',
                '[allow]',
                '',
                '[[allow.docs_convention_files]]',
                'name = "README.md"',
                'owner = "architecture-committee"',
                'reason = "Directory index convention file."',
                'expires_on = "2027-03-27"',
                '',
                '[[allow.docs_convention_files]]',
                'name = "CHANGELOG.md"',
                'owner = "architecture-committee"',
                'reason = "Release-history convention file."',
                'expires_on = "2027-03-27"',
                '',
                '[[allow.repo_convention_files]]',
                'name = "README.md"',
                'owner = "architecture-committee"',
                'reason = "Repository index convention file."',
                'expires_on = "2027-03-27"',
                '',
                '[[allow.repo_convention_files]]',
                'name = "LICENSE"',
                'owner = "architecture-committee"',
                'reason = "Repository legal notice file."',
                'expires_on = "2027-03-27"',
                '',
                '[[allow.repo_convention_files]]',
                'name = "SKILL.md"',
                'owner = "architecture-committee"',
                'reason = "Skill entrypoint convention file."',
                'expires_on = "2027-03-27"',
                '',
                '[[allow.root_allow_files]]',
                'path = "AGENTS.md"',
                'owner = "architecture-committee"',
                'reason = "Root agent entrypoint."',
                'expires_on = "2027-03-27"',
                '',
                '[[allow.ordered_dirs]]',
                'name = "dec"',
                'owner = "architecture-committee"',
                'reason = "Decision series ordering."',
                'expires_on = "2027-03-27"',
                '',
                '[[allow.ordered_dirs]]',
                'name = "blueprint"',
                'owner = "architecture-committee"',
                'reason = "Blueprint series ordering."',
                'expires_on = "2027-03-27"',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_DOC_NAMING_POLICY_PATH', str(policy_path))
    module = importlib.reload(doc_naming_policy)
    try:
        assert module.DOC_NAMING_GOVERNED_ROOT == 'docs-custom'
        assert module.DOC_NAMING_EXCEPTION_REVIEW_WINDOW_DAYS == 14
        assert module.DOC_NAMING_GENERAL_PATTERN == '^[a-z][a-z0-9-]*\\.md$'
        assert module.DOC_NAMING_EXEMPT_FILES == ('README.md', 'CHANGELOG.md')
        assert module.DOC_NAMING_REPO_CONVENTION_FILES == ('README.md', 'LICENSE', 'SKILL.md')
        assert module.DOC_NAMING_ROOT_ALLOW_FILES == ('AGENTS.md',)
        assert module.DOC_NAMING_ORDERED_DIRS == ('dec', 'blueprint')
        assert module.DOC_NAMING_DOCS_CONVENTION_FILE_EXCEPTIONS[0].reason == (
            'Directory index convention file.'
        )
    finally:
        monkeypatch.delenv('DI_EFFECT_DOC_NAMING_POLICY_PATH', raising=False)
        importlib.reload(module)


def test_policy_rejects_expired_exception_entry(monkeypatch, tmp_path):
    policy_path = tmp_path / 'doc_naming.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[meta]',
                'version = 4',
                'owner = "architecture-committee"',
                'updated = "2026-03-27"',
                '',
                '[patterns]',
                'general = "^[a-z][a-z0-9-]*\\\\.md$"',
                'ordered = "^\\\\d{2}-[a-z][a-z0-9-]*\\\\.md$"',
                'adr = "^adr-\\\\d{3}-[a-z0-9-]+\\\\.md$"',
                'forbidden = "^\\\\d{2}_[A-Z]"',
                '',
                '[scope]',
                'governed_root = "docs"',
                '',
                '[allow]',
                '',
                '[[allow.docs_convention_files]]',
                'name = "README.md"',
                'owner = "architecture-committee"',
                'reason = "Directory index convention file."',
                'expires_on = "2020-01-01"',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_DOC_NAMING_POLICY_PATH', str(policy_path))
    try:
        with pytest.raises(ValueError, match='expired on 2020-01-01'):
            importlib.reload(doc_naming_policy)
    finally:
        monkeypatch.delenv('DI_EFFECT_DOC_NAMING_POLICY_PATH', raising=False)
        importlib.reload(doc_naming_policy)


def test_exception_tuple_rejects_entry_inside_review_window(monkeypatch):
    monkeypatch.setattr(
        doc_naming_policy,
        '_current_utc_date',
        lambda: date(2026, 3, 1),
    )

    with pytest.raises(ValueError, match='enters the 30-day review window'):
        doc_naming_policy._as_exception_tuple(  # noqa: SLF001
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


def test_as_iso_date_parses_valid_date() -> None:
    assert doc_naming_policy._as_iso_date('2027-03-27', label='expires_on') == date(2027, 3, 27)


def test_repo_filename_normalization_allows_non_markdown_basename() -> None:
    assert (
        doc_naming_policy._normalize_repo_filename(
            'LICENSE', label='allow.repo_convention_files.name'
        )
        == 'LICENSE'
    )


def test_repo_filename_normalization_rejects_paths() -> None:
    with pytest.raises(ValueError, match='single repo filename'):
        doc_naming_policy._normalize_repo_filename(  # noqa: SLF001
            'docs/LICENSE',
            label='allow.repo_convention_files.name',
        )
