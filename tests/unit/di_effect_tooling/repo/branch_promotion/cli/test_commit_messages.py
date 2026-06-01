"""Tests for commit-message CLI wiring."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.branch_promotion.cli.commit_messages as module
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_main_applies_config_defaults(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls: dict[str, object] = {}
    config_path = tmp_path / 'tooling.toml'
    write_toml_text_file(
        config_path,
        '\n'.join(
            [
                '[tools.commit_messages]',
                'range_value = "origin/dev..HEAD"',
            ]
        )
        + '\n',
    )

    def _fake_run(args: RuntimeNamespace) -> int:
        calls['range_value'] = args.range_value
        return 0

    monkeypatch.setattr(module, '_run_commit_message_check', _fake_run)

    code = module.main(['--config', str(config_path), '--config-section', 'tools.commit_messages'])

    assert code == 0
    assert calls == {
        'range_value': 'origin/dev..HEAD',
    }


def test_main_preserves_explicit_cli_options_over_config(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls: dict[str, object] = {}
    config_path = tmp_path / 'tooling.toml'
    write_toml_text_file(
        config_path,
        '\n'.join(
            [
                '[tools.commit_messages]',
                'range_value = "origin/dev..HEAD"',
            ]
        )
        + '\n',
    )

    def _fake_run(args: RuntimeNamespace) -> int:
        calls['range_value'] = args.range_value
        return 0

    monkeypatch.setattr(module, '_run_commit_message_check', _fake_run)

    code = module.main(
        [
            '--config',
            str(config_path),
            '--config-section',
            'tools.commit_messages',
            '--range',
            'origin/master..HEAD',
        ]
    )

    assert code == 0
    assert calls == {
        'range_value': 'origin/master..HEAD',
    }
