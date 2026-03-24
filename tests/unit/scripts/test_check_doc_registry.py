"""Tests for scripts.checks.check_doc_registry."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

from scripts.checks import check_doc_registry as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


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


def test_scoped_registry_entries_filter_to_requested_paths(tmp_path):
    docs_root = tmp_path / 'docs'
    good = docs_root / 'architecture' / 'good.md'
    bad = docs_root / 'operations' / 'bad.md'
    _write(good, '# good\n')
    _write(bad, '# bad\n')
    entries = [
        module._RegistryEntry(  # noqa: SLF001
            doc_id='DOC-ARCH-001',
            path='architecture/good.md',
            role='spec',
            status='active',
            notes='',
        ),
        module._RegistryEntry(  # noqa: SLF001
            doc_id='DOC-ROOT-002',
            path='operations/bad.md',
            role='spec',
            status='active',
            notes='',
        ),
    ]
    scoped = module._scoped_registry_entries(  # noqa: SLF001
        entries,
        docs_root,
        paths=[good],
        repo=tmp_path,
    )
    assert scoped == [entries[0]]


def test_run_scoped_to_paths_ignores_unrelated_registry_mismatch(monkeypatch, tmp_path):
    docs_root = tmp_path / 'docs'
    good = docs_root / 'architecture' / 'good.md'
    bad = docs_root / 'operations' / 'bad.md'
    registry = docs_root / '_meta' / 'registry.toml'
    _write(good, '# good\n')
    _write(bad, '# bad\n')
    _write(registry, _registry_toml())
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    args = SimpleNamespace(
        root=str(docs_root),
        registry=str(registry),
        paths=[good],
    )
    assert module._run(args) == 0  # noqa: SLF001


def test_run_without_path_scope_reports_global_registry_mismatch(monkeypatch, tmp_path):
    docs_root = tmp_path / 'docs'
    good = docs_root / 'architecture' / 'good.md'
    bad = docs_root / 'operations' / 'bad.md'
    registry = docs_root / '_meta' / 'registry.toml'
    _write(good, '# good\n')
    _write(bad, '# bad\n')
    _write(registry, _registry_toml())
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    args = SimpleNamespace(
        root=str(docs_root),
        registry=str(registry),
        paths=[],
    )
    assert module._run(args) == 1  # noqa: SLF001
