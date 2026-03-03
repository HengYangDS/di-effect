"""Tests for di_effect_tooling.mcp.runtime.config."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.mcp.runtime.config import _build_template_vars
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


def test_build_template_vars_sets_default_skills_dir(monkeypatch):
    monkeypatch.delenv('SKILLS_DIR', raising=False)
    mapping = _build_template_vars('C:/repo', 'python')
    assert mapping['SKILLS_DIR'] == 'C:/repo/skills'


def test_build_template_vars_honors_skills_dir_env(monkeypatch):
    monkeypatch.setenv('SKILLS_DIR', 'D:/custom/skills')
    mapping = _build_template_vars('C:/repo', 'python')
    assert mapping['SKILLS_DIR'] == 'D:/custom/skills'


def test_build_template_vars_sets_default_memory_db_path(monkeypatch):
    monkeypatch.delenv('MEMORY_DB_PATH', raising=False)
    mapping = _build_template_vars('C:/repo', 'python')
    assert mapping['MEMORY_DB_PATH'] == 'C:/repo/var/tools/mcp/memory/memory.db'


def test_build_template_vars_honors_memory_db_path_env(monkeypatch):
    monkeypatch.setenv('MEMORY_DB_PATH', 'D:/custom/memory.db')
    mapping = _build_template_vars('C:/repo', 'python')
    assert mapping['MEMORY_DB_PATH'] == 'D:/custom/memory.db'


def test_build_template_vars_sets_default_memory_backend_urls(monkeypatch):
    monkeypatch.delenv('DATABASE_URL', raising=False)
    monkeypatch.delenv('REDIS_URL', raising=False)
    mapping = _build_template_vars('C:/repo', 'python')
    assert mapping['DATABASE_URL'] == 'postgresql://localhost:5432/ai_memory'
    assert mapping['REDIS_URL'] == 'redis://localhost:6379/0'


def test_build_template_vars_honors_memory_backend_url_envs(monkeypatch):
    monkeypatch.setenv('DATABASE_URL', 'postgresql://localhost:15432/custom')
    monkeypatch.setenv('REDIS_URL', 'redis://localhost:16379/1')
    mapping = _build_template_vars('C:/repo', 'python')
    assert mapping['DATABASE_URL'] == 'postgresql://localhost:15432/custom'
    assert mapping['REDIS_URL'] == 'redis://localhost:16379/1'
