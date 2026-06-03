"""Tests for the module-layout normalizer Cyclopts entrypoint."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.reporting.output as output_module
import di_effect_tooling.repo.module_layout.normalization.cli as module
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_normalizer_main_invokes_cyclopts_entrypoint_with_paths(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = []

    def fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(module, 'run', fake_run)

    exit_code = module.main(
        [
            'packages/demo/src/demo/safe.py',
            'tests/unit/demo/test_safe.py',
        ]
    )

    assert exit_code == 0
    assert captured
    assert captured[0].paths == (
        Path('packages/demo/src/demo/safe.py'),
        Path('tests/unit/demo/test_safe.py'),
    )


def test_normalizer_main_preserves_apply_changed_scope_flags(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = []

    def fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(module, 'run', fake_run)

    exit_code = module.main(['--apply', '--changed-only'])

    assert exit_code == 0
    assert captured
    assert captured[0].apply is True
    assert captured[0].changed_only is True
    assert captured[0].all_files is False


def test_normalizer_main_preserves_all_and_large_migration_flags(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = []

    def fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(module, 'run', fake_run)

    exit_code = module.main(['--all', '--allow-large-migration'])

    assert exit_code == 0
    assert captured
    assert captured[0].all_files is True
    assert captured[0].allow_large_migration is True
    assert captured[0].changed_only is False


def test_normalizer_main_preserves_changed_scope_refs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = []

    def fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(module, 'run', fake_run)

    exit_code = module.main(['--base', 'origin/dev', '--head', 'HEAD'])

    assert exit_code == 0
    assert captured
    assert captured[0].base == 'origin/dev'
    assert captured[0].head == 'HEAD'


def test_normalizer_main_preserves_rebuild_flag(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = []

    def fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(module, 'run', fake_run)

    exit_code = module.main(['--rebuild'])

    assert exit_code == 0
    assert captured
    assert captured[0].rebuild is True


def test_normalizer_main_applies_config_defaults_and_accepts_log_json(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = []
    config_path = tmp_path / 'tooling.toml'
    write_toml_text_file(
        config_path,
        '\n'.join(
            [
                '[tools.module_layout_normalizer]',
                'base = "origin/dev"',
                'head = "HEAD"',
                'rebuild = true',
            ]
        )
        + '\n',
    )

    def fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(module, 'run', fake_run)

    try:
        exit_code = module.main(
            [
                '--config',
                str(config_path),
                '--config-section',
                'tools.module_layout_normalizer',
                '--log-json',
            ]
        )
    finally:
        output_module.configure_logging(False)

    assert exit_code == 0
    assert captured
    assert captured[0].base == 'origin/dev'
    assert captured[0].head == 'HEAD'
    assert captured[0].rebuild is True
