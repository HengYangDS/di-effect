"""Tests for scripts.checks.check_mcp_render_contract."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.output as output_module
from scripts.checks import check_mcp_render_contract as check

# ============================================================================
# Tests
# ============================================================================


class _FakeAssembly(object):
    """Minimal assembly stub for render-cache tests."""

    contract_profiles = ('alpha', 'beta')

    def profile_exports(self, profile: str):
        if profile == 'alpha':
            return (
                {
                    'export_name': 'filesystem',
                    'resource': 'shared.json',
                    'source_server': 'filesystem',
                },
            )
        if profile == 'beta':
            return (
                {
                    'export_name': 'filesystem-alt',
                    'resource': 'shared.json',
                    'source_server': 'filesystem',
                },
            )
        raise AssertionError('unexpected profile')


class _FakeTargetRules(object):
    """Marker object for explicit target-rules reuse tests."""


def test_collect_unresolved_vars_finds_nested_placeholders():
    payload = {
        'mcpServers': {
            'memory-local': {
                'env': {'MEMORY_DB_PATH': '${MEMORY_DB_PATH}'},
                'args': ['${REPO_ROOT}'],
            }
        }
    }
    issues = check._collect_unresolved_vars(payload)  # noqa: SLF001
    assert ('$.mcpServers.memory-local.env.MEMORY_DB_PATH', 'MEMORY_DB_PATH') in issues
    assert ('$.mcpServers.memory-local.args[0]', 'REPO_ROOT') in issues


def test_validate_memory_db_path_rejects_repo_root_path(tmp_path: Path):
    payload = {
        'mcpServers': {
            'memory-local': {
                'command': 'npx',
                'env': {'MEMORY_DB_PATH': str(tmp_path / 'memory.db')},
            }
        }
    }
    issues = check._validate_memory_db_path(payload, tmp_path)  # noqa: SLF001
    assert issues
    assert 'must live under var/tools/mcp/memory/' in issues[0]


def test_validate_memory_db_path_accepts_canonical_repo_path(tmp_path: Path):
    payload = {
        'mcpServers': {
            'memory-local': {
                'command': 'npx',
                'env': {
                    'MEMORY_DB_PATH': str(
                        tmp_path / 'var' / 'tools' / 'mcp' / 'memory' / 'memory.db'
                    )
                },
            }
        }
    }
    issues = check._validate_memory_db_path(payload, tmp_path)  # noqa: SLF001
    assert issues == []


def test_validate_memory_db_path_rejects_repo_local_sqlite_database_url_outside_memory_dir(
    tmp_path: Path,
):
    payload = {
        'mcpServers': {
            'memory': {
                'command': 'npx',
                'env': {'DATABASE_URL': 'sqlite:///{0}'.format(tmp_path / 'scratch' / 'memory.db')},
            }
        }
    }
    issues = check._validate_memory_db_path(payload, tmp_path)  # noqa: SLF001
    assert issues
    assert 'mcpServers.memory.env.DATABASE_URL' in issues[0]
    assert 'must live under var/tools/mcp/memory/' in issues[0]


def test_validate_memory_db_path_accepts_repo_local_sqlite_database_url_under_memory_dir(
    tmp_path: Path,
):
    payload = {
        'mcpServers': {
            'memory': {
                'command': 'npx',
                'env': {
                    'DATABASE_URL': 'sqlite:///{0}'.format(
                        tmp_path / 'var' / 'tools' / 'mcp' / 'memory' / 'memory.db'
                    )
                },
            }
        }
    }
    issues = check._validate_memory_db_path(payload, tmp_path)  # noqa: SLF001
    assert issues == []


def test_validate_payload_requires_command_or_url():
    payload = {'mcpServers': {'broken': {'args': ['--help']}}}
    issues = check._validate_payload(payload, Path('/repo'))  # noqa: SLF001
    assert any('must define a non-empty "command" or "url"' in item for item in issues)


def test_validate_payload_ignores_runtime_secret_placeholders():
    payload = {
        'mcpServers': {
            'github': {
                'command': 'npx',
                'env': {'GITHUB_PERSONAL_ACCESS_TOKEN': '${GITHUB_PERSONAL_ACCESS_TOKEN}'},
            }
        }
    }
    issues = check._validate_payload(payload, Path('/repo'))  # noqa: SLF001
    assert issues == []


def test_validate_payload_requires_memory_backend_placeholders_to_be_resolved():
    payload = {
        'mcpServers': {
            'memory': {
                'command': 'npx',
                'env': {'DATABASE_URL': '${DATABASE_URL}', 'REDIS_URL': '${REDIS_URL}'},
            }
        }
    }
    issues = check._validate_payload(payload, Path('/repo'))  # noqa: SLF001
    assert any('DATABASE_URL' in issue for issue in issues)
    assert any('REDIS_URL' in issue for issue in issues)


def test_validate_payload_requires_data_platform_placeholders_to_be_resolved():
    payload = {
        'mcpServers': {
            'mysql': {
                'command': 'npx',
                'args': ['${DI_EFFECT_IT_MYSQL_CONNECTION_STRING}'],
                'env': {
                    'MYSQL_USER': '${DI_EFFECT_IT_MYSQL_USER}',
                    'MYSQL_PASSWORD': '${DI_EFFECT_IT_MYSQL_PASSWORD}',
                },
            }
        }
    }
    issues = check._validate_payload(payload, Path('/repo'))  # noqa: SLF001
    assert any('DI_EFFECT_IT_MYSQL_CONNECTION_STRING' in issue for issue in issues)
    assert any('DI_EFFECT_IT_MYSQL_USER' in issue for issue in issues)
    assert any('DI_EFFECT_IT_MYSQL_PASSWORD' in issue for issue in issues)


def test_validate_component_server_contract_detects_catalog_drift():
    payload = {
        'mcpServers': {
            'filesystem': {'command': 'npx'},
            'fetch': {'command': 'uvx'},
        }
    }

    issues = check._validate_component_server_contract(  # noqa: SLF001
        'shared_core',
        ('filesystem', 'github'),
        payload,
    )

    assert issues == [
        "[shared_core] catalog/rendered server drift: expected ['filesystem', 'github'], got ['fetch', 'filesystem']"
    ]


def test_validate_component_materialization_contract_detects_pkgdata_drift():
    issues = check._validate_component_materialization_contract(  # noqa: SLF001
        'shared_core',
        'mcp.shared.json',
        {'mcpServers': {'filesystem': {'command': 'npx'}}},
        {'mcpServers': {'filesystem': {'command': 'uvx'}}},
    )

    assert issues == [
        '[shared_core] pkgdata materialization drift for "mcp.shared.json"; run scripts/sync/sync_mcp_pkgdata.py'
    ]


def test_validate_profile_export_contract_detects_export_drift():
    payload = {
        'mcpServers': {
            'memory': {'command': 'npx'},
            'memory-local': {'command': 'npx'},
        }
    }

    issues = check._validate_profile_export_contract(  # noqa: SLF001
        'docs-memory',
        ('memory', 'memory-lite'),
        payload,
    )

    assert issues == [
        "[docs-memory] assembly/rendered export drift: expected ['memory', 'memory-lite'], got ['memory', 'memory-local']"
    ]


def test_validate_local_client_payload_contract_detects_unsanitized_payload():
    original = {
        'mcpServers': {
            'memory': {
                'command': 'npx',
                'args': ['-y', 'mcp-ai-memory@2.0.1'],
                'env': {'DATABASE_URL': 'sqlite:///tmp/memory.db'},
            },
            'desktop-commander': {'command': 'npx'},
        }
    }
    adapted = {
        'mcpServers': {
            'memory': {
                'command': 'npx',
                'args': ['-y', 'mcp-ai-memory@2.0.1'],
                'env': {'DATABASE_URL': 'sqlite:///tmp/memory.db'},
            },
            'desktop-commander': {'command': 'npx'},
        }
    }

    issues = check._validate_local_client_payload_contract(  # noqa: SLF001
        'agentic-memory',
        original,
        adapted,
    )

    assert '[agentic-memory] local-client target must replace semantic memory' in issues
    assert '[agentic-memory] local-client target still exposes semantic memory' in issues
    assert '[agentic-memory] local-client target must remove memory env override state' in issues


def test_validate_local_client_payload_contract_detects_missing_desktop_commander():
    original = {
        'mcpServers': {
            'memory': {
                'command': 'npx',
                'args': ['-y', '@modelcontextprotocol/server-memory@2026.1.26'],
            },
            'desktop-commander': {'command': 'npx'},
        }
    }
    adapted = {
        'mcpServers': {
            'memory': {
                'command': 'npx',
                'args': ['-y', '@modelcontextprotocol/server-memory@2026.1.26'],
            },
        }
    }

    issues = check._validate_local_client_payload_contract(  # noqa: SLF001
        'agentic-memory',
        original,
        adapted,
    )

    assert '[agentic-memory] local-client target must preserve desktop-commander' in issues


def test_validate_local_client_payload_contract_detects_server_meta():
    original = {
        'mcpServers': {
            'memory': {
                'command': 'npx',
                'args': ['-y', '@modelcontextprotocol/server-memory@2026.1.26'],
            },
        }
    }
    adapted = {
        'mcpServers': {
            'memory': {
                'command': 'npx',
                'args': ['-y', '@modelcontextprotocol/server-memory@2026.1.26'],
                '_meta': {'description': 'still here'},
            },
        }
    }

    issues = check._validate_local_client_payload_contract(  # noqa: SLF001
        'agentic-memory',
        original,
        adapted,
    )

    assert '[agentic-memory] local-client target must strip server _meta from memory' in issues


def test_render_profile_payload_reuses_base_and_component_render_cache(
    tmp_path: Path,
    monkeypatch,
):
    calls = []

    def render_template_text(template: str, repo_root: str, mcp_python: str):
        calls.append(template)
        rendered = template.replace('"${REPO_ROOT}"', json.dumps(repo_root))
        return json.loads(rendered)

    def read_mcp_pkgdata_text(resource_name: str, **kwargs):  # noqa: ANN001
        assert resource_name == 'shared.json'
        return '{"mcpServers":{"filesystem":{"command":"npx","args":["${REPO_ROOT}"]}}}'

    monkeypatch.setattr(
        check,
        'load_template_text',
        lambda: '{"mcpServers":{"base":{"command":"python"}}}',
    )  # noqa: SLF001
    monkeypatch.setattr(check, 'render_template_text', render_template_text)  # noqa: SLF001
    monkeypatch.setattr(check, 'read_mcp_pkgdata_text', read_mcp_pkgdata_text)  # noqa: SLF001

    context = check._build_render_context(  # noqa: SLF001
        tmp_path,
        assembly=_FakeAssembly(),
        target_rules=_FakeTargetRules(),
        mcp_python='python',
    )

    alpha = check._render_profile_payload(context, 'alpha')  # noqa: SLF001
    beta = check._render_profile_payload(context, 'beta')  # noqa: SLF001
    again = check._render_profile_payload(context, 'alpha')  # noqa: SLF001

    assert alpha['mcpServers']['filesystem']['args'] == [str(tmp_path)]
    assert beta['mcpServers']['filesystem-alt']['args'] == [str(tmp_path)]
    assert again is alpha
    assert len(calls) == 2


def test_check_local_client_target_contract_reuses_loaded_target_rules(
    tmp_path: Path,
    monkeypatch,
):
    calls = []

    def apply_mcp_target_payload(payload, *, target=None, rules=None, root=None):  # noqa: ANN001
        calls.append({'target': target, 'rules': rules, 'root': root})
        return payload

    monkeypatch.setattr(check, 'apply_mcp_target_payload', apply_mcp_target_payload)  # noqa: SLF001
    monkeypatch.setattr(
        check,
        '_render_profile_payload',
        lambda context, profile: {'mcpServers': {'filesystem': {'command': 'npx'}}},
    )  # noqa: SLF001

    context = check._build_render_context(  # noqa: SLF001
        tmp_path,
        assembly=_FakeAssembly(),
        target_rules=_FakeTargetRules(),
        mcp_python='python',
    )

    issues = check._check_local_client_target_contract(context, ['alpha'])  # noqa: SLF001

    assert issues == []
    assert calls == [{'target': 'local-client', 'rules': context.target_rules, 'root': None}]


def test_main_emits_failure_report(monkeypatch, tmp_path: Path, capsys):
    context = SimpleNamespace(
        assembly=SimpleNamespace(contract_profiles=('alpha', 'beta')),
        root=tmp_path,
    )
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check, '_build_render_context', lambda root: context)
    monkeypatch.setattr(check, '_check_catalog_contract', lambda _context: [])
    monkeypatch.setattr(
        check, '_check_profiles', lambda _context, _profiles: ['[alpha] payload drift']
    )
    monkeypatch.setattr(
        check, '_check_local_client_target_contract', lambda _context, _profiles: []
    )

    exit_code = check.main()
    output = capsys.readouterr().out

    assert exit_code == 1
    assert 'MCP Render Contract' in output
    assert 'Summary' in output
    assert 'Status' in output
    assert 'failed' in output
    assert 'Profiles' in output
    assert 'Issues' in output
    assert '[alpha] payload drift' in output
