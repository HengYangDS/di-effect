"""Tests for registry orphan-document governance helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.docs.governance.registry.orphans as module
from tests._toml import write_toml_mapping_file

# ============================================================================
# Private Helpers
# ============================================================================


def _touch_md(root: Path, rel_path: str) -> None:
    path = root / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('# Title\n', encoding='utf-8')


def _write_registry(path: Path, entries: list[str]) -> None:
    write_toml_mapping_file(
        path,
        {
            'documents': [{'path': entry} for entry in entries],
        },
    )


# ============================================================================
# Tests
# ============================================================================


def test_load_registry_paths_returns_empty_set_when_registry_is_missing(tmp_path: Path) -> None:
    assert module.load_registry_paths(tmp_path / 'missing.toml') == set()


def test_load_registry_paths_resolves_paths_relative_to_registry(tmp_path: Path) -> None:
    registry_path = tmp_path / 'registry.toml'
    _write_registry(
        registry_path,
        [
            'docs/architecture/README.md',
            'docs/guides/onboarding/getting-started.md',
        ],
    )

    paths = module.load_registry_paths(registry_path)
    root = registry_path.parent

    assert (root / 'docs/architecture/README.md').as_posix() in paths
    assert (root / 'docs/guides/onboarding/getting-started.md').as_posix() in paths


def test_find_orphans_returns_empty_list_when_all_docs_are_registered(tmp_path: Path) -> None:
    docs = tmp_path / 'docs'
    _touch_md(docs, 'README.md')

    assert (
        module.find_orphans(
            (str(docs),),
            {(docs / 'README.md').as_posix()},
        )
        == []
    )


def test_find_orphans_detects_unregistered_markdown_files(tmp_path: Path) -> None:
    docs = tmp_path / 'docs'
    _touch_md(docs, 'README.md')
    _touch_md(docs, 'orphan.md')

    orphans = module.find_orphans(
        (str(docs),),
        {(docs / 'README.md').as_posix()},
        exempt_prefixes=(),
        exempt_names=(),
    )

    assert orphans == [(docs / 'orphan.md').as_posix()]


def test_default_exempt_prefixes_do_not_hide_docs_shell_dirs() -> None:
    assert 'docs/_generated/' in module.EXEMPT_PREFIXES
    assert 'docs/_build/' not in module.EXEMPT_PREFIXES
    assert 'docs/_static/' not in module.EXEMPT_PREFIXES
    assert 'docs/_templates/' not in module.EXEMPT_PREFIXES


def test_find_orphans_honors_exempt_prefixes(tmp_path: Path) -> None:
    docs = tmp_path / 'docs'
    _touch_md(docs, '_build/foo.md')
    exempt_prefixes = (f'{docs.as_posix()}/_build/',)

    assert (
        module.find_orphans(
            (str(docs),),
            set(),
            exempt_prefixes=exempt_prefixes,
        )
        == []
    )


def test_render_orphan_report_includes_expected_summary(tmp_path: Path) -> None:
    docs = tmp_path / 'docs'
    orphan_path = docs / 'orphan.md'
    registered = {(docs / 'README.md').as_posix()}
    report = module.render_orphan_report(
        zones=(str(docs),),
        registered=registered,
        orphans=[orphan_path.as_posix()],
    )

    assert 'Doc Orphan Check' in report
    assert 'Registry entries' in report
    assert orphan_path.as_posix() in report
