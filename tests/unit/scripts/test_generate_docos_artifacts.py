"""Tests for the DocOS artifact generation CLI."""

from pathlib import Path

from typer.testing import CliRunner

from scripts.docs import generate_docos_artifacts as module
from tests._json import render_json_mapping_text
from tests._json import write_json_mapping_file


def test_generate_docos_artifacts_cli_invokes_generators(monkeypatch, tmp_path: Path):
    """The CLI should run both generators without command-kernel regressions."""
    calls = {}

    def fake_catalog(root: Path) -> Path:
        calls['catalog_root'] = root
        path = tmp_path / 'docs' / '_meta' / 'catalog.json'
        write_json_mapping_file(path, {}, indent=None, ensure_parent=True)
        return path

    def fake_manifest(root: Path) -> Path:
        calls['manifest_root'] = root
        path = tmp_path / 'docs' / '_meta' / 'agent_manifest.json'
        write_json_mapping_file(path, {}, indent=None, ensure_parent=True)
        return path

    monkeypatch.setattr(module, 'generate_catalog', fake_catalog)
    monkeypatch.setattr(module, 'generate_agent_manifest', fake_manifest)

    result = CliRunner().invoke(module.app, ['--root', str(tmp_path)])

    assert result.exit_code == 0, result.output
    assert calls['catalog_root'] == tmp_path
    assert calls['manifest_root'] == tmp_path


def test_generate_docos_artifacts_check_mode_succeeds_when_outputs_match(
    monkeypatch,
    tmp_path: Path,
):
    """Check mode should pass when tracked outputs already match expected renders."""
    catalog_text = render_json_mapping_text({'generated': True}, sort_keys=False)
    manifest_text = render_json_mapping_text({'stable_paths': []}, sort_keys=False)
    meta_dir = tmp_path / 'docs' / '_meta'
    meta_dir.mkdir(parents=True, exist_ok=True)
    write_json_mapping_file(meta_dir / 'catalog.json', {'generated': True}, sort_keys=False)
    write_json_mapping_file(meta_dir / 'agent_manifest.json', {'stable_paths': []}, sort_keys=False)

    monkeypatch.setattr(module, 'render_catalog', lambda root: catalog_text)
    monkeypatch.setattr(module, 'render_agent_manifest', lambda root: manifest_text)

    result = CliRunner().invoke(module.app, ['--root', str(tmp_path), '--check'])

    assert result.exit_code == 0, result.output


def test_generate_docos_artifacts_check_mode_reports_drift(monkeypatch, tmp_path: Path):
    """Check mode should fail when one generated output is stale or missing."""
    catalog_text = render_json_mapping_text({'generated': True}, sort_keys=False)
    manifest_text = render_json_mapping_text({'stable_paths': []}, sort_keys=False)
    meta_dir = tmp_path / 'docs' / '_meta'
    meta_dir.mkdir(parents=True, exist_ok=True)
    (meta_dir / 'catalog.json').write_text('stale\n', encoding='utf-8')

    monkeypatch.setattr(module, 'render_catalog', lambda root: catalog_text)
    monkeypatch.setattr(module, 'render_agent_manifest', lambda root: manifest_text)

    result = CliRunner().invoke(module.app, ['--root', str(tmp_path), '--check'])

    assert result.exit_code == 1, result.output
