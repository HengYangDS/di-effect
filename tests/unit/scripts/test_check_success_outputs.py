"""Tests for success output governance in check scripts."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_handoff_recovery_contract
from scripts.checks import check_mcp_render_contract
from scripts.checks import check_plugin_manifest_schema
from scripts.checks import check_resource_schema

# ============================================================================
# Tests
# ============================================================================


def test_reporting_public_success_aliases_match_internal_behavior(monkeypatch):
    messages = []

    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    rendered = rendering_module.render_check_success(
        'MCP render contract',
        detail='validated 2 contract profile(s)',
    )
    reporting_module.emit_check_success(
        'MCP render contract',
        detail='validated 2 contract profile(s)',
    )

    assert rendered == 'MCP render contract passed: validated 2 contract profile(s).'
    assert messages == ['MCP render contract passed: validated 2 contract profile(s).']


def test_mcp_render_contract_emits_success_summary(monkeypatch, tmp_path):
    messages = []

    monkeypatch.setattr(check_mcp_render_contract, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_mcp_render_contract,
        '_build_render_context',
        lambda _root: SimpleNamespace(
            assembly=SimpleNamespace(contract_profiles=('alpha', 'beta'))
        ),
    )  # noqa: SLF001
    monkeypatch.setattr(
        check_mcp_render_contract,
        '_check_catalog_contract',
        lambda _context: [],
    )  # noqa: SLF001
    monkeypatch.setattr(
        check_mcp_render_contract,
        '_check_profiles',
        lambda _context, _profiles: [],
    )  # noqa: SLF001
    monkeypatch.setattr(
        check_mcp_render_contract,
        '_check_local_client_target_contract',
        lambda _context, _profiles: [],
    )  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_mcp_render_contract.main()

    assert exit_code == 0
    assert messages == ['MCP render contract passed: validated 2 contract profile(s).']


def test_plugin_manifest_schema_emits_success_when_schema_is_valid(monkeypatch, tmp_path):
    messages = []

    monkeypatch.setattr(check_plugin_manifest_schema, 'apply_sys_path', lambda _root: None)
    monkeypatch.setattr(check_plugin_manifest_schema, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_plugin_manifest_schema, '_resolve_cache_enabled', lambda: False)
    monkeypatch.setattr(check_plugin_manifest_schema, '_check_schema', lambda _errors: None)
    monkeypatch.setattr(check_plugin_manifest_schema, '_check_validation', lambda _errors: None)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_plugin_manifest_schema.main()

    assert exit_code == 0
    assert messages == ['Plugin manifest schema passed.']


def test_resource_schema_emits_success_when_all_payloads_are_valid(monkeypatch, tmp_path):
    messages = []

    monkeypatch.setattr(check_resource_schema, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_resource_schema, '_load_schema', lambda _path, _errors: {})
    monkeypatch.setattr(
        check_resource_schema,
        '_validate_pack_manifests',
        lambda _packs_root, _schema, _errors: None,
    )
    monkeypatch.setattr(
        check_resource_schema,
        '_validate_metadata_files',
        lambda _packs_root, _schema, _errors: None,
    )
    monkeypatch.setattr(
        check_resource_schema,
        '_validate_pack_sources',
        lambda _root, _schema, _errors: None,
    )
    monkeypatch.setattr(
        check_resource_schema,
        '_validate_registry',
        lambda _root, _schema, _errors: None,
    )
    monkeypatch.setattr(
        check_resource_schema, '_validate_lock', lambda _root, _schema, _errors: None
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_resource_schema.main()

    assert exit_code == 0
    assert messages == ['Resource schema passed.']


def test_handoff_recovery_contract_emits_success_when_contract_is_valid(monkeypatch, tmp_path):
    messages = []

    monkeypatch.setattr(check_handoff_recovery_contract, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_handoff_recovery_contract,
        '_load_contract',
        lambda _path: {'schema_version': 1},
    )  # noqa: SLF001
    monkeypatch.setattr(
        check_handoff_recovery_contract,
        '_collect_issues',
        lambda _payload, *, root: [],
    )  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_handoff_recovery_contract.main()

    assert exit_code == 0
    assert messages == ['Handoff recovery contract passed.']
