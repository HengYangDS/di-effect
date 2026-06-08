"""Test DocOS agent manifest generation.

Responsibility: Verify manifest emission and schema-version behavior for DocOS metadata.
Usage: Run under pytest as part of DocOS unit validation.
Boundary: Uses temporary files only; no network, subprocess, or repo writes.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from di_effect_tooling.docs.artifacts.manifest import generate_agent_manifest
from tests._json import load_json_mapping_file
from tests._toml import write_toml_text_file

# ============================================================================
# Private Helpers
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
    write_toml_mapping(
        sp,
        {
            'metadata': {'version': 1},
            'stable_path': [
                {
                    'path': 'rules/agents/agents.md',
                    'reason': 'Agent entrypoint',
                    'consumers': ['all-agents'],
                },
                {
                    'path': 'openspec/specs',
                    'reason': 'OpenSpec specs dir',
                    'consumers': ['check_spec_deltas'],
                },
                {
                    'path': 'nonexistent.md',
                    'reason': 'gone',
                    'consumers': [],
                },
            ],
        },
    )
    reg = meta / 'registry.toml'
    write_toml_mapping(
        reg,
        {
            'meta': {'version': 1},
            'documents': [
                {'path': 'rules/agents/agents.md', 'domain': 'AGENT'},
                {'path': 'skills/boot/agents/interface.yaml', 'domain': 'SKILL'},
                {'path': 'docs/guide.md', 'domain': 'GUIDE'},
            ],
        },
    )
    return tmp_path


# ============================================================================
# Tests
# ============================================================================


def test_generate_manifest_creates_file(tmp_path: Path) -> None:
    root = _setup(tmp_path)
    out = generate_agent_manifest(root)
    assert out.is_file()
    data = load_json_mapping_file(out)
    assert data['generated'] is True


def test_manifest_stable_paths(tmp_path: Path) -> None:
    root = _setup(tmp_path)
    out = generate_agent_manifest(root)
    data = load_json_mapping_file(out)
    assert data['stable_path_count'] == 3
    by_path = {e['path']: e for e in data['stable_paths']}
    assert by_path['rules/agents/agents.md']['exists'] is True
    assert by_path['openspec/specs']['exists'] is True  # directory
    assert by_path['nonexistent.md']['exists'] is False


def test_manifest_machine_docs(tmp_path: Path) -> None:
    root = _setup(tmp_path)
    out = generate_agent_manifest(root)
    data = load_json_mapping_file(out)
    by_path = {entry['path']: entry for entry in data['machine_docs']}
    assert by_path['skills/boot/agents/interface.yaml']['source'] == 'registry+discovered'
    assert by_path['docs/_meta/registry.toml']['source'] == 'discovered'
    assert by_path['docs/_meta/stable_paths.toml']['source'] == 'discovered'
    assert data['machine_doc_count'] == len(by_path)


def test_manifest_without_stable_paths_file(tmp_path: Path) -> None:
    root = _setup(tmp_path)
    (root / 'docs' / '_meta' / 'stable_paths.toml').unlink()
    out = generate_agent_manifest(root)
    data = load_json_mapping_file(out)
    assert data['stable_paths'] == []


def test_manifest_extended_stable_path_fields(tmp_path: Path) -> None:
    """Extended stable_paths with audience/freeze_level/description are propagated."""
    root = _setup(tmp_path)
    sp = root / 'docs' / '_meta' / 'stable_paths.toml'
    write_toml_mapping(
        sp,
        {
            'metadata': {'version': 1},
            'stable_path': [
                {
                    'path': 'rules/agents/agents.md',
                    'reason': 'Agent entrypoint',
                    'consumers': ['all-agents'],
                    'audience': 'agent',
                    'freeze_level': 'hard',
                    'description': 'Primary agent entry',
                }
            ],
        },
    )
    out = generate_agent_manifest(root)
    data = load_json_mapping_file(out)
    entry = data['stable_paths'][0]
    assert entry['audience'] == 'agent'
    assert entry['freeze_level'] == 'hard'
    assert entry['description'] == 'Primary agent entry'


def test_manifest_base_omits_extended_fields(tmp_path: Path) -> None:
    """Stable paths without extended fields should not inject them."""
    root = _setup(tmp_path)
    out = generate_agent_manifest(root)
    data = load_json_mapping_file(out)
    entry = data['stable_paths'][0]
    assert 'audience' not in entry
    assert 'freeze_level' not in entry


def test_manifest_machine_docs_extended_fields(tmp_path: Path) -> None:
    """Extended registry fields are propagated into machine_docs entries."""
    root = _setup(tmp_path)
    reg = root / 'docs' / '_meta' / 'registry.toml'
    write_toml_mapping(
        reg,
        {
            'meta': {'version': 1},
            'documents': [
                {
                    'path': 'skills/boot/agents/interface.yaml',
                    'domain': 'skills',
                    'type': 'machine-config',
                    'knowledge_class': 'reference',
                    'authority': 'canonical',
                    'render': 'skip',
                    'portal': False,
                    'subject': 'skill-interface',
                    'canonical_for': ['skill-interface-schema'],
                    'derived_from': ['docs/operations/blueprint/bp-003-docos-design.md'],
                }
            ],
        },
    )
    out = generate_agent_manifest(root)
    data = load_json_mapping_file(out)
    by_path = {entry['path']: entry for entry in data['machine_docs']}
    md = by_path['skills/boot/agents/interface.yaml']
    assert md['knowledge_class'] == 'reference'
    assert md['authority'] == 'canonical'
    assert md['render'] == 'skip'
    assert md['portal'] is False
    assert md['type'] == 'machine-config'
    assert md['subject'] == 'skill-interface'
    assert md['canonical_for'] == ['skill-interface-schema']
    assert md['derived_from'] == ['docs/operations/blueprint/bp-003-docos-design.md']


def test_manifest_discovers_sidecar_metadata_and_known_machine_docs(tmp_path: Path) -> None:
    root = _setup(tmp_path)
    meta = root / 'skills' / 'boot' / 'agents' / 'interface.yaml.meta.toml'
    write_toml_text_file(
        meta,
        'owner = "architecture-committee"\n'
        'description = "Boot skill interface."\n'
        'doc_type = "machine-config"\n'
        'schema_ref = "resources/schema/docos/skill-interface.schema.json"\n',
    )
    config = root / '.config' / 'tooling' / 'repo' / 'policy.toml'
    write_toml_text_file(config, 'enabled = true\n', ensure_parent=True)

    out = generate_agent_manifest(root)
    data = load_json_mapping_file(out)
    by_path = {entry['path']: entry for entry in data['machine_docs']}

    interface = by_path['skills/boot/agents/interface.yaml']
    assert interface['meta_path'] == 'skills/boot/agents/interface.yaml.meta.toml'
    assert interface['doc_type'] == 'machine-config'
    assert interface['schema_ref'] == 'resources/schema/docos/skill-interface.schema.json'
    assert interface['owner'] == 'architecture-committee'
    assert by_path['skills/boot/agents/interface.yaml.meta.toml']['doc_type'] == 'machine-config'
    assert by_path['.config/tooling/repo/policy.toml']['zone'] == 'CONFIG'


def test_manifest_writes_lf_line_endings(tmp_path: Path) -> None:
    root = _setup(tmp_path)
    out = generate_agent_manifest(root)

    payload = out.read_bytes()

    assert b'\r\n' not in payload


def test_manifest_uses_repo_canonical_json_escaping(tmp_path: Path) -> None:
    """Tracked JSON should match pretty-format-json unicode escaping."""
    root = _setup(tmp_path)
    sp = root / 'docs' / '_meta' / 'stable_paths.toml'
    write_toml_mapping(
        sp,
        {
            'metadata': {'version': 1},
            'stable_path': [
                {
                    'path': 'rules/agents/agents.md',
                    'reason': 'Agent entrypoint — canonical',
                    'consumers': ['all-agents'],
                }
            ],
        },
    )

    out = generate_agent_manifest(root)
    text = out.read_text('utf-8')

    assert '\\u2014' in text
    assert '—' not in text
