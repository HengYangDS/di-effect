"""Test DocOS agent manifest generation.

Responsibility: Verify manifest emission and schema-version behavior for DocOS metadata.
Usage: Run under pytest as part of DocOS unit validation.
Boundary: Uses temporary files only; no network, subprocess, or repo writes.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

from di_effect_tooling.docs.manifest import generate_agent_manifest

# ============================================================================
# Helpers
# ============================================================================


def _setup(tmp_path: Path) -> Path:
    meta = tmp_path / 'docs' / '_meta'
    meta.mkdir(parents=True)
    (tmp_path / 'rules' / 'agents').mkdir(parents=True)
    (tmp_path / 'rules' / 'agents' / 'agents.md').write_text('# Agents\n', encoding='utf-8')
    (tmp_path / 'skills' / 'boot' / 'agents').mkdir(parents=True)
    (tmp_path / 'skills' / 'boot' / 'agents' / 'interface.yaml').write_text(
        'name: boot\n', encoding='utf-8'
    )
    (tmp_path / 'openspec' / 'specs').mkdir(parents=True)
    sp = meta / 'stable_paths.toml'
    sp.write_text(
        '[metadata]\nversion = 1\n\n'
        '[[stable_path]]\npath = "rules/agents/agents.md"\n'
        'reason = "Agent entrypoint"\nconsumers = ["all-agents"]\n\n'
        '[[stable_path]]\npath = "openspec/specs"\n'
        'reason = "OpenSpec specs dir"\nconsumers = ["check_spec_deltas"]\n\n'
        '[[stable_path]]\npath = "nonexistent.md"\n'
        'reason = "gone"\nconsumers = []\n',
        encoding='utf-8',
    )
    reg = meta / 'registry.toml'
    reg.write_text(
        '[meta]\nversion = 1\n\n'
        '[[documents]]\npath = "rules/agents/agents.md"\ndomain = "AGENT"\n\n'
        '[[documents]]\npath = "skills/boot/agents/interface.yaml"\ndomain = "SKILL"\n\n'
        '[[documents]]\npath = "docs/guide.md"\ndomain = "GUIDE"\n',
        encoding='utf-8',
    )
    return tmp_path


# ============================================================================
# Tests
# ============================================================================


def test_generate_manifest_creates_file(tmp_path: Path):
    root = _setup(tmp_path)
    out = generate_agent_manifest(root)
    assert out.is_file()
    data = json.loads(out.read_text('utf-8'))
    assert data['generated'] is True


def test_manifest_stable_paths(tmp_path: Path):
    root = _setup(tmp_path)
    out = generate_agent_manifest(root)
    data = json.loads(out.read_text('utf-8'))
    assert data['stable_path_count'] == 3
    by_path = {e['path']: e for e in data['stable_paths']}
    assert by_path['rules/agents/agents.md']['exists'] is True
    assert by_path['openspec/specs']['exists'] is True  # directory
    assert by_path['nonexistent.md']['exists'] is False


def test_manifest_machine_docs(tmp_path: Path):
    root = _setup(tmp_path)
    out = generate_agent_manifest(root)
    data = json.loads(out.read_text('utf-8'))
    assert data['machine_doc_count'] == 1
    assert data['machine_docs'][0]['path'] == 'skills/boot/agents/interface.yaml'


def test_manifest_without_stable_paths_file(tmp_path: Path):
    root = _setup(tmp_path)
    (root / 'docs' / '_meta' / 'stable_paths.toml').unlink()
    out = generate_agent_manifest(root)
    data = json.loads(out.read_text('utf-8'))
    assert data['stable_paths'] == []


def test_manifest_extended_stable_path_fields(tmp_path: Path):
    """Extended stable_paths with audience/freeze_level/description are propagated."""
    root = _setup(tmp_path)
    sp = root / 'docs' / '_meta' / 'stable_paths.toml'
    sp.write_text(
        '[metadata]\nversion = 1\n\n'
        '[[stable_path]]\npath = "rules/agents/agents.md"\n'
        'reason = "Agent entrypoint"\nconsumers = ["all-agents"]\n'
        'audience = "agent"\nfreeze_level = "hard"\n'
        'description = "Primary agent entry"\n',
        encoding='utf-8',
    )
    out = generate_agent_manifest(root)
    data = json.loads(out.read_text('utf-8'))
    entry = data['stable_paths'][0]
    assert entry['audience'] == 'agent'
    assert entry['freeze_level'] == 'hard'
    assert entry['description'] == 'Primary agent entry'


def test_manifest_base_omits_extended_fields(tmp_path: Path):
    """Stable paths without extended fields should not inject them."""
    root = _setup(tmp_path)
    out = generate_agent_manifest(root)
    data = json.loads(out.read_text('utf-8'))
    entry = data['stable_paths'][0]
    assert 'audience' not in entry
    assert 'freeze_level' not in entry


def test_manifest_machine_docs_extended_fields(tmp_path: Path):
    """Extended registry fields are propagated into machine_docs entries."""
    root = _setup(tmp_path)
    reg = root / 'docs' / '_meta' / 'registry.toml'
    reg.write_text(
        '[meta]\nversion = 1\n\n'
        '[[documents]]\npath = "skills/boot/agents/interface.yaml"\n'
        'domain = "skills"\ntype = "machine-config"\n'
        'knowledge_class = "reference"\nauthority = "canonical"\n'
        'render = "skip"\nportal = false\n',
        encoding='utf-8',
    )
    out = generate_agent_manifest(root)
    data = json.loads(out.read_text('utf-8'))
    assert data['machine_doc_count'] == 1
    md = data['machine_docs'][0]
    assert md['knowledge_class'] == 'reference'
    assert md['authority'] == 'canonical'
    assert md['render'] == 'skip'
    assert md['type'] == 'machine-config'


def test_manifest_writes_lf_line_endings(tmp_path: Path):
    root = _setup(tmp_path)
    out = generate_agent_manifest(root)

    payload = out.read_bytes()

    assert b'\r\n' not in payload


def test_manifest_uses_repo_canonical_json_escaping(tmp_path: Path):
    """Tracked JSON should match pretty-format-json unicode escaping."""
    root = _setup(tmp_path)
    sp = root / 'docs' / '_meta' / 'stable_paths.toml'
    sp.write_text(
        '[metadata]\nversion = 1\n\n'
        '[[stable_path]]\npath = "rules/agents/agents.md"\n'
        'reason = "Agent entrypoint — canonical"\nconsumers = ["all-agents"]\n',
        encoding='utf-8',
    )

    out = generate_agent_manifest(root)
    text = out.read_text('utf-8')

    assert '\\u2014' in text
    assert '—' not in text
