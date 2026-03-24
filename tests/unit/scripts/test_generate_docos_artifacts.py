"""Tests for the DocOS artifact generation CLI."""

from pathlib import Path

from typer.testing import CliRunner

from scripts.docs import generate_docos_artifacts as module


def test_generate_docos_artifacts_cli_invokes_generators(monkeypatch, tmp_path: Path):
    """The CLI should run both generators without apply_cli_options regressions."""
    calls = {}

    def fake_catalog(root: Path) -> Path:
        calls['catalog_root'] = root
        path = tmp_path / 'docs' / '_meta' / 'catalog.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('{}\n', encoding='utf-8')
        return path

    def fake_manifest(root: Path) -> Path:
        calls['manifest_root'] = root
        path = tmp_path / 'docs' / '_meta' / 'agent_manifest.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('{}\n', encoding='utf-8')
        return path

    monkeypatch.setattr(module, 'generate_catalog', fake_catalog)
    monkeypatch.setattr(module, 'generate_agent_manifest', fake_manifest)

    result = CliRunner().invoke(module.app, ['--root', str(tmp_path)])

    assert result.exit_code == 0, result.output
    assert calls['catalog_root'] == tmp_path
    assert calls['manifest_root'] == tmp_path
