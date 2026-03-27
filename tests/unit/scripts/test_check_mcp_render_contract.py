"""Tests for scripts.checks.check_mcp_render_contract."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_mcp_render_contract as check

# ============================================================================
# Tests
# ============================================================================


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

    assert '[agentic-memory] local-client target must remove desktop-commander' in issues
    assert '[agentic-memory] local-client target must replace semantic memory' in issues
    assert '[agentic-memory] local-client target still exposes semantic memory' in issues
    assert '[agentic-memory] local-client target must remove memory env override state' in issues
