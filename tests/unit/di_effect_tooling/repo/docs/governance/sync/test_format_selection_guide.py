"""Regression tests for sync_format_selection_guide metadata coverage."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.docs.governance.sync.format_selection_guide as sync_format_selection_guide

# ============================================================================
# Tests
# ============================================================================


def test_ensure_metadata_covers_json_allowlist() -> None:
    """Ensure FILE_METADATA/PREFIX_METADATA stay aligned with JSON allowlists."""
    sync_format_selection_guide._ensure_metadata()  # noqa: SLF001


def test_format_table_links_concrete_paths_only() -> None:
    """Existing files should be clickable while missing files and wildcard prefixes stay literal."""
    rows = sync_format_selection_guide._format_table()  # noqa: SLF001

    assert (
        '| [`docs/_meta/catalog.json`](../../_meta/catalog.json) | file | Generated | '
        'DocOS registry and collection catalog export. |'
    ) in rows
    assert ('| `.ai/mcp/mcp.json` | file | Tool-bound | Local MCP client configuration. |') in rows
    assert '| `resources/schema/*.json` | prefix | Schema | JSON schemas. |' in rows


def test_file_path_cell_links_tracked_files_only() -> None:
    """Local runtime materialization should not make the generated table host-specific."""
    tracked = {'docs/_meta/catalog.json'}

    assert (
        sync_format_selection_guide._file_path_cell(  # noqa: SLF001
            tracked,
            'docs/_meta/catalog.json',
        )
        == '[`docs/_meta/catalog.json`](../../_meta/catalog.json)'
    )
    assert (
        sync_format_selection_guide._file_path_cell(  # noqa: SLF001
            tracked,
            '.ai/mcp/mcp.json',
        )
        == '`.ai/mcp/mcp.json`'
    )


def test_sync_doc_formats_with_strict_markdown(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    doc_path = tmp_path / sync_format_selection_guide.DOC_PATH
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    content = (
        '# Format Selection Guide\n\n'
        '<!-- format-json-allowlist:start -->\n'
        '| Old | Value |\n'
        '<!-- format-json-allowlist:end -->\n'
    )
    doc_path.write_text(content, encoding='utf-8')
    captured = {}

    monkeypatch.setattr(sync_format_selection_guide, '_ensure_metadata', lambda: None)
    monkeypatch.setattr(
        sync_format_selection_guide,
        '_format_table',
        lambda _root=None: [
            '| Path | Scope | Classification | Rationale |',
            '| --- | --- | --- | --- |',
        ],
    )

    def _format(path: Path, text: str, *, config_dir: object) -> str:
        captured['path'] = path
        captured['text'] = text
        captured['config_dir'] = config_dir
        return content

    monkeypatch.setattr(sync_format_selection_guide, 'format_strict_markdown', _format)

    assert sync_format_selection_guide._sync_doc(tmp_path, check=True) == 0  # noqa: SLF001
    assert captured['path'] == doc_path.resolve()
    assert 'format-json-allowlist:start' in captured['text']
