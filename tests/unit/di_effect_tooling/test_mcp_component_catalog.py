"""Tests for di_effect_tooling.mcp.runtime.configuration.component_catalog."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.mcp.runtime.configuration.component_catalog.loading import load_mcp_catalog
from di_effect_tooling.mcp.runtime.configuration.component_catalog.loading import (
    resolve_catalog_config_path,
)
from di_effect_tooling.mcp.runtime.configuration.component_catalog.schema.normalization import (
    normalize_catalog_components,
)
from di_effect_tooling.mcp.runtime.configuration.component_catalog.schema.validation import (
    normalize_catalog_schema_version,
)
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_load_mcp_catalog_reads_repo_components() -> None:
    catalog = load_mcp_catalog(root=repository_root())

    assert catalog.schema_version == 2
    assert catalog.servers['memory-semantic-graph']['source_server'] == 'memory'
    assert catalog.servers['memory-semantic-graph']['payload']['command'] == 'npx'
    assert 'shared_core' in catalog.components
    assert catalog.components['shared_core']['resource'] == 'mcp.shared.json'
    assert catalog.components['shared_core']['exports'][0] == {
        'id': 'filesystem',
        'server_id': 'filesystem',
        'source_server': 'filesystem',
        'export_name': 'filesystem',
        'replaces': (),
    }
    assert catalog.components['memory_semantic']['overrides'] == ('memory',)
    assert catalog.components['memory_semantic']['comment'] == (
        'Memory overlay additions for semantic and local persistent memory.'
    )
    assert catalog.components['memory_semantic']['required_env'] == (
        'DATABASE_URL',
        'REDIS_URL',
    )


def test_normalize_catalog_components_rejects_cross_export_name_replace() -> None:
    with pytest.raises(
        ConfigError,
        match='Component export replace target must share export_name',
    ):
        normalize_catalog_components(
            {
                'base': {
                    'resource': 'mcp.shared.json',
                    'exports': {
                        'filesystem': {
                            'source_server': 'filesystem',
                        },
                        'memory-fallback': {
                            'source_server': 'memory',
                            'replaces': ['filesystem'],
                        },
                    },
                }
            }
        )


def test_resolve_catalog_config_path_rejects_empty_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('DI_EFFECT_MCP_CATALOG_CONFIG', '   ')
    with pytest.raises(ConfigError, match='Empty MCP catalog config path override'):
        resolve_catalog_config_path()


def test_normalize_catalog_schema_version_rejects_retired_schema_one() -> None:
    with pytest.raises(ConfigError, match='Unsupported MCP catalog schema_version'):
        normalize_catalog_schema_version(1)
