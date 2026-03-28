"""Tests for di_effect_tooling.mcp.runtime.assembly."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.mcp.runtime.assembly import McpAssembly
from di_effect_tooling.mcp.runtime.assembly import load_assembly_mapping
from di_effect_tooling.mcp.runtime.assembly import load_mcp_assembly
from di_effect_tooling.mcp.runtime.assembly import resolve_assembly_config_path

# ============================================================================
# Helpers
# ============================================================================


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


# ============================================================================
# Tests
# ============================================================================


def test_load_mcp_assembly_parses_aliases_and_default_profile():
    assembly = load_mcp_assembly(root=_repo_root())
    assert assembly.schema_version == 1
    assert assembly.default_profile == 'default'
    assert assembly.canonical_profile('agentic-core') == 'default'
    assert assembly.canonical_profile('agentic-verify') == 'data-platform'
    assert 'agentic-team' in assembly.available_profiles()
    assert 'agentic-team-gitlab' in assembly.available_profiles()


def test_load_assembly_mapping_injects_catalog_components():
    mapping = load_assembly_mapping(root=_repo_root())

    components = mapping['components']
    assert isinstance(components, dict)
    assert components['shared_core']['resource'] == 'mcp.shared.json'
    assert components['memory_semantic']['exports']['memory-semantic-graph'] == {
        'source_server': 'memory',
        'export_name': 'memory',
        'replaces': ['memory-base-graph'],
    }


def test_profile_resources_default_and_docs_memory():
    assembly = load_mcp_assembly(root=_repo_root())
    assert assembly.profile_resources('default') == (
        'mcp.shared.json',
        'mcp.memory-base.shared.json',
    )
    assert assembly.profile_resources('docs-memory') == (
        'mcp.shared.json',
        'mcp.memory-base.shared.json',
        'mcp.docs.shared.json',
        'mcp.memory.shared.json',
    )


def test_profile_resources_agentic_team_gitlab_includes_gitlab_overlay():
    assembly = load_mcp_assembly(root=_repo_root())
    assert assembly.profile_resources('agentic-team-gitlab') == (
        'mcp.shared.json',
        'mcp.memory-base.shared.json',
        'mcp.docs.shared.json',
        'mcp.memory.shared.json',
        'mcp.skills.shared.json',
        'mcp.gitlab.shared.json',
    )


def test_profile_exports_docs_memory_selects_semantic_memory_explicitly():
    assembly = load_mcp_assembly(root=_repo_root())
    exports = assembly.profile_exports('docs-memory')
    selected = {str(item['export_name']): item for item in exports}
    assert selected['memory'] == {
        'id': 'memory-semantic-graph',
        'component': 'memory_semantic',
        'resource': 'mcp.memory.shared.json',
        'source_server': 'memory',
        'export_name': 'memory',
        'replaces': ('memory-base-graph',),
    }
    assert selected['memory-lite'] == {
        'id': 'memory-lite',
        'component': 'memory_base',
        'resource': 'mcp.memory-base.shared.json',
        'source_server': 'memory-lite',
        'export_name': 'memory-lite',
        'replaces': (),
    }
    assert 'memory-base-graph' not in {str(item['id']) for item in exports}


def test_gate_required_servers_match_agentic_memory_plan():
    assembly = load_mcp_assembly(root=_repo_root())
    required = list(assembly.resolve_gate_required_servers('agentic-memory', 'plan'))
    assert required == [
        'di-effect-ssot',
        'di-effect-runbook',
        'context7',
        'docs-mcp-server',
        'memory',
        'local-skills',
        'skills-search',
    ]


def test_gate_required_servers_match_data_platform_validate():
    assembly = load_mcp_assembly(root=_repo_root())
    required = list(assembly.resolve_gate_required_servers('agentic-verify', 'validate'))
    assert required == [
        'di-effect-ssot',
        'di-effect-agents',
        'mysql',
        'mssql-reader',
        'duckdb',
    ]


def test_gate_required_servers_match_agentic_team_release():
    assembly = load_mcp_assembly(root=_repo_root())
    required = list(assembly.resolve_gate_required_servers('agentic-team', 'release'))
    assert required == [
        'di-effect-agents',
        'di-effect-runbook',
        'youtrack',
    ]


def test_gate_required_servers_match_agentic_team_gitlab_release():
    assembly = load_mcp_assembly(root=_repo_root())
    required = list(assembly.resolve_gate_required_servers('agentic-team-gitlab', 'release'))
    assert required == [
        'di-effect-agents',
        'di-effect-runbook',
        'gitlab',
    ]


def test_gate_profile_edit_override_removes_docs_server():
    assembly = load_mcp_assembly(root=_repo_root())
    required = list(assembly.resolve_gate_required_servers('agentic-memory', 'edit'))
    assert required == [
        'di-effect-ssot',
        'filesystem',
        'context7',
        'memory',
        'local-skills',
    ]


def test_explain_profile_includes_inheritance_and_gate_trace():
    assembly = load_mcp_assembly(root=_repo_root())
    payload = assembly.explain_profile('agentic-team')
    assert payload['schema_version'] == 1
    assert payload['inheritance_chain'] == ['docs-memory', 'agentic-memory', 'agentic-team']
    trace = payload['provider_selection_trace']
    assert trace['work_tracking']['selected_in_profile'] == 'agentic-team'
    assert trace['skills']['selected_in_profile'] == 'agentic-memory'
    assert trace['foundation']['selected_in_profile'] == 'docs-memory'
    gate_trace = payload['gate_trace_by_stage']
    assert gate_trace['edit']['profile_edits']['remove'] == ['docs-mcp-server']
    assert 'youtrack' in gate_trace['release']['resolved_required']


def test_explain_profile_for_agentic_team_gitlab_release_gate():
    assembly = load_mcp_assembly(root=_repo_root())
    payload = assembly.explain_profile('agentic-team-gitlab')
    assert payload['inheritance_chain'] == ['docs-memory', 'agentic-memory', 'agentic-team-gitlab']
    trace = payload['provider_selection_trace']
    assert trace['work_tracking']['selected_in_profile'] == 'agentic-team-gitlab'
    gate_trace = payload['gate_trace_by_stage']
    assert 'gitlab' in gate_trace['release']['resolved_required']


def test_resolve_assembly_config_path_rejects_empty_env(monkeypatch):
    monkeypatch.setenv('DI_EFFECT_MCP_ASSEMBLY_CONFIG', '   ')
    with pytest.raises(ConfigError, match='Empty MCP assembly config path override'):
        resolve_assembly_config_path()


def test_load_assembly_mapping_rejects_inline_components(tmp_path):
    config_dir = tmp_path / '.config' / 'tooling' / 'mcp'
    config_dir.mkdir(parents=True)
    (config_dir / 'assembly.toml').write_text(
        '\n'.join(
            (
                'schema_version = 1',
                'default_profile = "default"',
                'capability_order = ["foundation"]',
                'gate_stages = ["plan"]',
                '',
                '[aliases]',
                '',
                '[capabilities.foundation]',
                'cardinality = "one"',
                '',
                '[components.base]',
                'resource = "mcp.shared.json"',
                '',
                '[components.base.exports.filesystem]',
                'source_server = "filesystem"',
                'export_name = "filesystem"',
                '',
                '[providers.foundation.standard]',
                'components = ["base"]',
                '',
                '[profiles.default.providers]',
                'foundation = "standard"',
                '',
                '[gate.base]',
                'plan = ["filesystem"]',
            )
        )
        + '\n',
        encoding='utf-8',
    )
    (config_dir / 'catalog.toml').write_text(
        '\n'.join(
            (
                'schema_version = 2',
                '',
                '[servers.filesystem]',
                'command = "npx"',
                'args = ["-y", "@modelcontextprotocol/server-filesystem@2026.1.14", "${REPO_ROOT}"]',
                '',
                '[components.base]',
                'resource = "mcp.shared.json"',
                '',
                '[components.base.exports.filesystem]',
                'server = "filesystem"',
            )
        )
        + '\n',
        encoding='utf-8',
    )

    with pytest.raises(
        ConfigError,
        match='MCP assembly config must not define inline components; use catalog.toml',
    ):
        load_assembly_mapping(root=tmp_path)


def test_assembly_from_mapping_rejects_unsupported_schema_version():
    with pytest.raises(ConfigError, match='Unsupported MCP assembly schema_version'):
        McpAssembly.from_mapping(
            {
                'schema_version': 999,
                'default_profile': 'default',
                'capability_order': ['foundation'],
                'gate_stages': ['plan'],
                'aliases': {},
                'capabilities': {
                    'foundation': {
                        'cardinality': 'one',
                    }
                },
                'components': {
                    'base': {
                        'resource': 'mcp.shared.json',
                        'exports': {
                            'filesystem': {
                                'source_server': 'filesystem',
                                'export_name': 'filesystem',
                            }
                        },
                    }
                },
                'providers': {
                    'foundation': {
                        'standard': {
                            'components': ['base'],
                        }
                    }
                },
                'profiles': {
                    'default': {
                        'providers': {'foundation': 'standard'},
                    }
                },
                'gate': {
                    'base': {
                        'plan': ['filesystem'],
                    }
                },
            }
        )


def test_assembly_from_mapping_rejects_missing_provider_selection():
    with pytest.raises(
        ConfigError,
        match='Profile does not select providers for all capabilities',
    ):
        McpAssembly.from_mapping(
            {
                'default_profile': 'default',
                'schema_version': 1,
                'capability_order': ['foundation'],
                'gate_stages': ['plan'],
                'contract_profiles': ['default'],
                'aliases': {},
                'capabilities': {
                    'foundation': {
                        'cardinality': 'one',
                    }
                },
                'components': {
                    'base': {
                        'resource': 'mcp.shared.json',
                        'exports': {
                            'filesystem': {
                                'source_server': 'filesystem',
                                'export_name': 'filesystem',
                            }
                        },
                    }
                },
                'providers': {
                    'foundation': {
                        'standard': {
                            'components': ['base'],
                        }
                    }
                },
                'profiles': {
                    'default': {
                        'providers': {},
                    }
                },
                'gate': {
                    'base': {
                        'plan': ['filesystem'],
                    }
                },
            }
        )


def test_assembly_from_mapping_rejects_ambiguous_export_conflict():
    with pytest.raises(
        ConfigError,
        match='Profile export conflict requires explicit catalog replacement',
    ):
        McpAssembly.from_mapping(
            {
                'default_profile': 'default',
                'schema_version': 1,
                'capability_order': ['foundation'],
                'gate_stages': ['plan'],
                'contract_profiles': ['default'],
                'aliases': {},
                'capabilities': {
                    'foundation': {
                        'cardinality': 'one',
                    }
                },
                'components': {
                    'base_a': {
                        'resource': 'mcp.shared.json',
                        'exports': {
                            'memory-a': {
                                'source_server': 'memory',
                                'export_name': 'memory',
                            }
                        },
                    },
                    'base_b': {
                        'resource': 'mcp.memory.shared.json',
                        'exports': {
                            'memory-b': {
                                'source_server': 'memory',
                                'export_name': 'memory',
                            }
                        },
                    },
                },
                'providers': {
                    'foundation': {
                        'standard': {
                            'components': ['base_a', 'base_b'],
                        }
                    }
                },
                'profiles': {
                    'default': {
                        'providers': {'foundation': 'standard'},
                    }
                },
                'gate': {
                    'base': {
                        'plan': ['filesystem'],
                    }
                },
            }
        )
