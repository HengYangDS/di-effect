"""Tests for registry validation governance helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.docs.governance.registry.validation import RegistryEntry
from di_effect_tooling.repo.docs.governance.registry.validation import RegistryValidationUsageError
from di_effect_tooling.repo.docs.governance.registry.validation import scoped_registry_entries
from di_effect_tooling.repo.docs.governance.registry.validation import validate_registry
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _registry_toml() -> str:
    return (
        """
[meta]
version = 1
status = "active"
owner = "architecture-committee"
updated = "2026-03-24"
source = "tests"

[[domains]]
code = "ARCH"
name = "Architecture"
prefixes = ["architecture/"]

[[domains]]
code = "OPS"
name = "Operations"
prefixes = ["operations/"]

[[documents]]
doc_id = "DOC-ARCH-001"
path = "architecture/good.md"
title = "Good"
type = "spec"
domain = "ARCH"
status = "active"
owner = "architecture-committee"
review_after = "2026-12-31"
source_of_truth = true
notes = ""

[[documents]]
doc_id = "DOC-ROOT-002"
path = "operations/bad.md"
title = "Bad"
type = "spec"
domain = "OPS"
status = "active"
owner = "architecture-committee"
review_after = "2026-12-31"
source_of_truth = true
notes = ""
""".strip()
        + '\n'
    )


# ============================================================================
# Tests
# ============================================================================


def test_scoped_registry_entries_filter_to_requested_paths(tmp_path: Path) -> None:
    docs_root = tmp_path / 'docs'
    good = docs_root / 'architecture' / 'good.md'
    bad = docs_root / 'operations' / 'bad.md'
    write_text_fixture(good, '# good\n')
    write_text_fixture(bad, '# bad\n')
    entries = [
        RegistryEntry(
            doc_id='DOC-ARCH-001',
            path='architecture/good.md',
            role='spec',
            status='active',
            notes='',
        ),
        RegistryEntry(
            doc_id='DOC-ROOT-002',
            path='operations/bad.md',
            role='spec',
            status='active',
            notes='',
        ),
    ]

    assert scoped_registry_entries(entries, docs_root, paths=[good], repo=tmp_path) == [entries[0]]


def test_validate_registry_scoped_to_paths_ignores_unrelated_mismatch(tmp_path: Path) -> None:
    docs_root = tmp_path / 'docs'
    good = docs_root / 'architecture' / 'good.md'
    bad = docs_root / 'operations' / 'bad.md'
    registry = docs_root / '_meta' / 'registry.toml'
    write_text_fixture(good, '# good\n')
    write_text_fixture(bad, '# bad\n')
    write_text_fixture(registry, _registry_toml())

    assert validate_registry(docs_root, registry, paths=[good], repo=tmp_path) == []


def test_validate_registry_without_scope_reports_global_registry_mismatch(tmp_path: Path) -> None:
    docs_root = tmp_path / 'docs'
    good = docs_root / 'architecture' / 'good.md'
    bad = docs_root / 'operations' / 'bad.md'
    registry = docs_root / '_meta' / 'registry.toml'
    write_text_fixture(good, '# good\n')
    write_text_fixture(bad, '# bad\n')
    write_text_fixture(registry, _registry_toml())

    errors = validate_registry(docs_root, registry, paths=[], repo=tmp_path)

    assert len(errors) == 1
    assert errors[0] == 'Doc ID domain mismatch: DOC-ROOT-002 -> operations/bad.md (expected OPS)'


def test_validate_registry_raises_usage_error_when_registry_is_missing(tmp_path: Path) -> None:
    docs_root = tmp_path / 'docs'
    docs_root.mkdir(parents=True, exist_ok=True)

    try:
        validate_registry(docs_root, docs_root / '_meta' / 'registry.toml', repo=tmp_path)
    except RegistryValidationUsageError as exc:
        assert str(exc) == 'registry not found: {}'.format(docs_root / '_meta' / 'registry.toml')
    else:
        raise AssertionError('RegistryValidationUsageError was not raised')
