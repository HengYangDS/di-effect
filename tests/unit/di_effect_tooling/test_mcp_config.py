"""Tests for di_effect_tooling.mcp.runtime.config."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.mcp.runtime.config import render_template
from di_effect_tooling.mcp.runtime.config import render_template_text

# ============================================================================
# Tests
# ============================================================================


def test_render_template_text_accepts_utf8_bom():
    template = '\ufeff{"mcpServers":{"ssot":{"command":"${MCP_PYTHON}","args":["${REPO_ROOT}"]}}}'
    payload = render_template_text(template, 'C:/repo', 'python')
    server = payload['mcpServers']['ssot']
    assert server['command'] == 'python'
    assert server['args'] == ['C:/repo']


def test_render_template_reads_utf8_sig_file(tmp_path: Path):
    template_path = tmp_path / 'template.json'
    template_path.write_text(
        '{"mcpServers":{"ssot":{"command":"${MCP_PYTHON}"}}}',
        encoding='utf-8-sig',
    )
    payload = render_template(template_path, 'C:/repo', 'python')
    assert payload['mcpServers']['ssot']['command'] == 'python'
