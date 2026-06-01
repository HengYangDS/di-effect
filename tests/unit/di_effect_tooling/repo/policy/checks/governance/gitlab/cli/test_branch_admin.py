"""Tests for the GitLab branch-governance admin export CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.governance.gitlab.cli.branch_admin as module
from tests._json import parse_json_mapping_text
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_main_writes_output_file(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    output_path = tmp_path / 'gitlab-admin.md'
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.main(['--output', 'gitlab-admin.md'])

    assert exit_code == 0
    assert output_path.exists() is True
    assert output_path.read_text(encoding='utf-8').startswith(
        '# GitLab Branch Governance Admin Checklist\n'
    )
    assert capsys.readouterr().out.splitlines() == [f'Wrote {output_path}']


def test_main_check_reports_stale_output(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    output_path = tmp_path / 'gitlab-admin.json'
    output_path.write_text('{}\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.main(['--format', 'json', '--output', 'gitlab-admin.json', '--check'])

    assert exit_code == 1


def test_main_applies_config_defaults(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    config_path = tmp_path / 'tooling.toml'
    write_toml_text_file(
        config_path,
        '[tools.gitlab_admin]\nformat_name = "json"\n',
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.main(
        ['--config', str(config_path), '--config-section', 'tools.gitlab_admin']
    )
    out = capsys.readouterr().out

    assert exit_code == 0
    payload = parse_json_mapping_text(out)
    assert payload['release']['branches'] == ['master']


def test_main_preserves_explicit_cli_options_over_config(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    config_path = tmp_path / 'tooling.toml'
    write_toml_text_file(
        config_path,
        '[tools.gitlab_admin]\nformat_name = "json"\n',
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.main(
        [
            '--config',
            str(config_path),
            '--config-section',
            'tools.gitlab_admin',
            '--format',
            'markdown',
        ]
    )
    out = capsys.readouterr().out

    assert exit_code == 0
    assert out.startswith('# GitLab Branch Governance Admin Checklist\n')


def test_main_requires_output_when_checking(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.main(['--format', 'json', '--check'])
    err = capsys.readouterr().err

    assert exit_code == 2
    assert '--check requires --output' in err


def test_main_streams_stdout_when_output_is_omitted(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.main(['--format', 'json'])
    out = capsys.readouterr().out

    assert exit_code == 0
    payload = parse_json_mapping_text(out)
    assert payload['release']['branches'] == ['master']
