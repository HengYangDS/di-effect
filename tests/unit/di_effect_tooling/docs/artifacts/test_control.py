"""Tests for DocOS artifact control runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.artifacts.control as module
from tests._json import render_json_mapping_text
from tests._json import write_json_mapping_file
from tests._namespace import TestNamespace
from tests._tooling_output_capture import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_run_generates_catalog_and_manifest(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = {}

    def _fake_catalog(root: Path) -> Path:
        calls['catalog_root'] = root
        path = tmp_path / 'docs' / '_meta' / 'catalog.json'
        write_json_mapping_file(path, {}, indent=None, ensure_parent=True)
        return path

    def _fake_manifest(root: Path) -> Path:
        calls['manifest_root'] = root
        path = tmp_path / 'docs' / '_meta' / 'agent_manifest.json'
        write_json_mapping_file(path, {}, indent=None, ensure_parent=True)
        return path

    def _fake_fact_ledger(root: Path) -> Path:
        calls['fact_ledger_root'] = root
        path = tmp_path / 'docs' / '_meta' / 'fact_ledger.json'
        write_json_mapping_file(path, {}, indent=None, ensure_parent=True)
        return path

    monkeypatch.setattr(module, 'generate_catalog', _fake_catalog)
    monkeypatch.setattr(module, 'generate_agent_manifest', _fake_manifest)
    monkeypatch.setattr(module, 'generate_fact_ledger', _fake_fact_ledger)

    code = module.run(TestNamespace(root=tmp_path, check=False))

    assert code == 0
    assert calls == {
        'catalog_root': tmp_path,
        'manifest_root': tmp_path,
        'fact_ledger_root': tmp_path,
    }


def test_run_check_mode_succeeds_when_outputs_match(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    catalog_text = render_json_mapping_text({'generated': True}, sort_keys=False)
    manifest_text = render_json_mapping_text({'stable_paths': []}, sort_keys=False)
    fact_ledger_text = render_json_mapping_text({'entry_count': 0}, sort_keys=False)
    meta_dir = tmp_path / 'docs' / '_meta'
    meta_dir.mkdir(parents=True, exist_ok=True)
    write_json_mapping_file(meta_dir / 'catalog.json', {'generated': True}, sort_keys=False)
    write_json_mapping_file(meta_dir / 'agent_manifest.json', {'stable_paths': []}, sort_keys=False)
    write_json_mapping_file(meta_dir / 'fact_ledger.json', {'entry_count': 0}, sort_keys=False)

    monkeypatch.setattr(module, 'render_catalog', lambda root: catalog_text)
    monkeypatch.setattr(module, 'render_agent_manifest', lambda root: manifest_text)
    monkeypatch.setattr(module, 'render_fact_ledger', lambda root: fact_ledger_text)

    code = module.run(TestNamespace(root=tmp_path, check=True))

    assert code == 0


def test_run_check_mode_reports_drift(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    catalog_text = render_json_mapping_text({'generated': True}, sort_keys=False)
    manifest_text = render_json_mapping_text({'stable_paths': []}, sort_keys=False)
    fact_ledger_text = render_json_mapping_text({'entry_count': 0}, sort_keys=False)
    meta_dir = tmp_path / 'docs' / '_meta'
    meta_dir.mkdir(parents=True, exist_ok=True)
    (meta_dir / 'catalog.json').write_text('stale\n', encoding='utf-8')

    monkeypatch.setattr(module, 'render_catalog', lambda root: catalog_text)
    monkeypatch.setattr(module, 'render_agent_manifest', lambda root: manifest_text)
    monkeypatch.setattr(module, 'render_fact_ledger', lambda root: fact_ledger_text)
    messages = capture_emit_lines(monkeypatch, module)

    code = module.run(TestNamespace(root=tmp_path, check=True))

    assert code == 1
    assert messages == [
        'Out of date: {}'.format(meta_dir / 'catalog.json'),
        'Out of date: {}'.format(meta_dir / 'agent_manifest.json'),
        'Out of date: {}'.format(meta_dir / 'fact_ledger.json'),
    ]
