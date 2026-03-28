"""Tests for scripts.checks.check_resource_schema."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.cli.output as output_module
from scripts.checks import check_resource_schema as module

# ============================================================================
# Tests
# ============================================================================


def test_main_emits_failure_report(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_load_schema', lambda path, errors: {})
    monkeypatch.setattr(
        module,
        '_validate_pack_manifests',
        lambda packs_root, schema, errors: errors.append('Manifest missing for pack: demo'),
    )
    monkeypatch.setattr(module, '_validate_metadata_files', lambda packs_root, schema, errors: None)
    monkeypatch.setattr(module, '_validate_pack_sources', lambda root, schema, errors: None)
    monkeypatch.setattr(module, '_validate_registry', lambda root, schema, errors: None)
    monkeypatch.setattr(module, '_validate_lock', lambda root, schema, errors: None)

    exit_code = module.main()
    output = capsys.readouterr().out

    assert exit_code == 1
    assert 'Resource Schema' in output
    assert 'Summary' in output
    assert 'Packs root' in output
    assert 'Issues' in output
    assert 'Manifest missing for pack: demo' in output
    assert 'Hint' in output
