"""Source-loading guards for ACP/MCP-critical runtime modules."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

# ============================================================================
# Test Data
# ============================================================================

_SOURCE_CRITICAL_MODULES = (
    'di_effect_tooling.mcp.runtime.operations.render_contract',
    'di_effect_tooling.mcp.runtime.operations.smoke.run',
    'di_effect_tooling.mcp.servers.control_plane',
    'di_effect_tooling.repo.task_execution.transitions',
    'di_effect_cli.control_plane.__main__',
)
_IMPLEMENTATION_MODULES = (
    'di_effect_cli.control_plane.wiring.commit',
    'di_effect_cli.control_plane.wiring.context',
    'di_effect_cli.control_plane.wiring.root',
    'di_effect_cli.control_plane.wiring.task',
    'di_effect_tooling.mcp.runtime.configuration.component_catalog.schema.keys',
    'di_effect_tooling.mcp.runtime.configuration.component_catalog.loading',
    'di_effect_tooling.mcp.runtime.configuration.component_catalog.catalog',
    'di_effect_tooling.mcp.runtime.configuration.component_catalog.schema.normalization',
    'di_effect_tooling.mcp.runtime.host.clients',
    'di_effect_tooling.mcp.runtime.configuration.payload.templates',
    'di_effect_tooling.mcp.runtime.configuration.payload.host_commands',
    'di_effect_tooling.mcp.runtime.configuration.payload.payloads',
    'di_effect_tooling.mcp.runtime.configuration.payload.payloads',
    'di_effect_tooling.mcp.runtime.configuration.payload.templates',
    'di_effect_tooling.mcp.runtime.host.jetbrains_paths',
    'di_effect_tooling.mcp.runtime.templating.materialization',
    'di_effect_tooling.mcp.runtime.templating.pkgdata_access',
    'di_effect_tooling.mcp.runtime.host.pycharm',
    'di_effect_tooling.mcp.runtime.operations.smoke.run',
    'di_effect_tooling.mcp.runtime.operations.smoke.diagnostics',
    'di_effect_tooling.mcp.runtime.configuration.runtime_spec.loading',
    'di_effect_tooling.mcp.runtime.configuration.runtime_spec.model',
    'di_effect_tooling.mcp.runtime.configuration.runtime_spec.schema',
    'di_effect_tooling.mcp.runtime.configuration.target_rules',
    'di_effect_tooling.mcp.runtime.templating.template_contract',
    'di_effect_tooling.mcp.runtime.templating.template_env',
    'di_effect_tooling.mcp.runtime.templating.templates',
    'di_effect_tooling.mcp.runtime.host.venv',
    'di_effect_tooling.mcp.runtime.host.work_provider_probe',
    'di_effect_tooling.mcp.runtime.operations.render_contract',
    'di_effect_tooling.mcp.runtime.operations.service_evidence',
)
_IMPLEMENTATION_SYMBOLS = (
    (
        'di_effect_tooling.mcp.runtime.configuration.component_catalog.loading',
        'load_mcp_catalog',
    ),
    (
        'di_effect_tooling.mcp.runtime.configuration.payload.templates',
        'render_template_text',
    ),
    (
        'di_effect_tooling.mcp.runtime.configuration.payload.templates',
        'build_template_vars',
    ),
    (
        'di_effect_tooling.mcp.runtime.operations.smoke.run',
        '_ensure_control_plane_layout',
    ),
    (
        'di_effect_tooling.mcp.runtime.configuration.runtime_spec.model',
        'McpRuntimeSpec',
    ),
    ('di_effect_tooling.mcp.runtime.operations.smoke.run', 'run_smoke_sync'),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _assert_module_loads_from_source(module_name: str) -> None:
    module = importlib.import_module(module_name)
    origin = Path(str(module.__file__ or '')).resolve()

    assert origin.is_file()
    assert origin.suffix == '.py'
    assert '__pycache__' not in origin.parts


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize('module_name', _SOURCE_CRITICAL_MODULES)
def test_acp_mcp_critical_modules_load_from_source_files(module_name: str) -> None:
    _assert_module_loads_from_source(module_name)


@pytest.mark.parametrize('module_name', _IMPLEMENTATION_MODULES)
def test_acp_mcp_implementation_modules_load_from_source_files(
    module_name: str,
) -> None:
    _assert_module_loads_from_source(module_name)


@pytest.mark.parametrize(('module_name', 'attribute_name'), _IMPLEMENTATION_SYMBOLS)
def test_acp_mcp_implementation_modules_expose_expected_symbols(
    module_name: str,
    attribute_name: str,
) -> None:
    module = importlib.import_module(module_name)

    assert hasattr(module, attribute_name)
