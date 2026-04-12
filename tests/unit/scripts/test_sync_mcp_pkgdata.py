"""Tests for scripts.sync.sync_mcp_pkgdata."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.io.text import write_text
from scripts.sync import sync_mcp_pkgdata
from tests._json import load_json_mapping_file
from tests._json import parse_json_mapping_text
from tests._json import render_json_document_text

# ============================================================================
# Tests
# ============================================================================


def test_serialize_payload_appends_newline():
    rendered = sync_mcp_pkgdata._serialize_payload(  # noqa: SLF001
        {'mcpServers': {'filesystem': {'command': 'npx'}}}
    )
    assert rendered.endswith('\n')
    assert parse_json_mapping_text(rendered)['mcpServers']['filesystem']['command'] == 'npx'


def test_sync_pkgdata_writes_and_check_passes(tmp_path: Path):
    rendered_outputs = {
        'mcp.shared.json': render_json_document_text(
            {
                '_comment': 'Generated shared overlay.',
                'mcpServers': {'filesystem': {'command': 'npx'}},
            }
        )
    }

    assert (
        sync_mcp_pkgdata._sync_pkgdata(  # noqa: SLF001
            tmp_path,
            check=False,
            rendered_outputs=rendered_outputs,
        )
        == 0
    )

    target_path = tmp_path / sync_mcp_pkgdata.PKGDATA_MCP_DIR / 'mcp.shared.json'
    assert load_json_mapping_file(target_path) == {
        '_comment': 'Generated shared overlay.',
        'mcpServers': {'filesystem': {'command': 'npx'}},
    }

    assert (
        sync_mcp_pkgdata._sync_pkgdata(  # noqa: SLF001
            tmp_path,
            check=True,
            rendered_outputs=rendered_outputs,
        )
        == 0
    )


def test_sync_pkgdata_check_detects_drift(tmp_path: Path):
    target_path = tmp_path / sync_mcp_pkgdata.PKGDATA_MCP_DIR / 'mcp.shared.json'
    write_text(
        target_path,
        render_json_document_text({}, indent=None),
        encoding='utf-8',
        ensure_parent=True,
    )

    assert (
        sync_mcp_pkgdata._sync_pkgdata(  # noqa: SLF001
            tmp_path,
            check=True,
            rendered_outputs={
                'mcp.shared.json': render_json_document_text(
                    {'mcpServers': {'filesystem': {'command': 'npx'}}}
                )
            },
        )
        == 1
    )


def test_sync_pkgdata_removes_stale_generated_shared_overlay(tmp_path: Path):
    stale_path = tmp_path / sync_mcp_pkgdata.PKGDATA_MCP_DIR / 'mcp.legacy.shared.json'
    write_text(
        stale_path,
        render_json_document_text({}, indent=None),
        encoding='utf-8',
        ensure_parent=True,
    )

    assert (
        sync_mcp_pkgdata._sync_pkgdata(  # noqa: SLF001
            tmp_path,
            check=True,
            rendered_outputs={},
        )
        == 1
    )
    assert stale_path.exists()

    assert (
        sync_mcp_pkgdata._sync_pkgdata(  # noqa: SLF001
            tmp_path,
            check=False,
            rendered_outputs={},
        )
        == 0
    )
    assert not stale_path.exists()
