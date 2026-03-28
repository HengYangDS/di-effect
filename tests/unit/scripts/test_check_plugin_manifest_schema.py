"""Tests for scripts.checks.check_plugin_manifest_schema."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.cli.output as output_module
from scripts.checks import check_plugin_manifest_schema as module

# ============================================================================
# Tests
# ============================================================================


def test_main_emits_failure_report(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'apply_sys_path', lambda root: None)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_cache_enabled', lambda: False)
    monkeypatch.setattr(
        module, '_check_schema', lambda errors: errors.append('Schema must be a dict.')
    )
    monkeypatch.setattr(module, '_check_validation', lambda errors: None)

    exit_code = module.main()
    output = capsys.readouterr().out

    assert exit_code == 1
    assert 'Plugin Manifest Schema' in output
    assert 'Summary' in output
    assert 'Cache enabled' in output
    assert 'Issues' in output
    assert 'Schema must be a dict.' in output
    assert 'Hint' in output


def test_main_emits_cache_skip(monkeypatch, tmp_path):
    messages = []
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'apply_sys_path', lambda root: None)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)
    monkeypatch.setattr(module, '_resolve_cache_enabled', lambda: True)
    monkeypatch.setattr(module, '_resolve_cache_path', lambda root: tmp_path / 'cache.json')
    monkeypatch.setattr(
        module,
        '_load_cache',
        lambda path: {'plugin_manifest_schema': {'fingerprint': 'abc'}},
    )
    monkeypatch.setattr(module, '_compute_fingerprint', lambda root: 'abc')

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Plugin manifest schema skipped: cache hit.']
