"""Tests for CLI proof-gate Cyclopts entrypoints."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.runtime.checks.cli.completions as completions_module
import di_effect_tooling.repo.runtime.checks.cli.help_contract as help_contract_module
import di_effect_tooling.repo.runtime.checks.cli.smoke.control as smoke_module
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_help_contract_main_invokes_cyclopts_entrypoint_with_options(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = []

    def fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(help_contract_module, 'run', fake_run)

    exit_code = help_contract_module.main(
        [
            '--write',
            '--lock-path',
            'var/locks/cli-help.json',
            '--jobs',
            '2',
            '--timeout',
            '3.5',
        ]
    )

    assert exit_code == 0
    assert captured
    assert captured[0].write is True
    assert captured[0].lock_path == 'var/locks/cli-help.json'
    assert captured[0].jobs == 2
    assert captured[0].timeout == 3.5


def test_help_contract_main_applies_config_defaults(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: list[RuntimeNamespace] = []
    config_path = tmp_path / 'tooling.toml'
    write_toml_text_file(
        config_path,
        '[tools.help_contract]\njobs = 3\ntimeout = 4.25\nlock_path = "var/locks/from-config.json"'
        '\n',
    )

    def fake_run(args: RuntimeNamespace) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(help_contract_module, 'run', fake_run)

    exit_code = help_contract_module.main(
        ['--config', str(config_path), '--config-section', 'tools.help_contract']
    )

    assert exit_code == 0
    assert captured
    assert captured[0].jobs == 3
    assert captured[0].timeout == 4.25
    assert captured[0].lock_path == 'var/locks/from-config.json'


def test_smoke_main_invokes_cyclopts_entrypoint_with_paths_and_cache(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = []

    def fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(smoke_module, 'run', fake_run)

    exit_code = smoke_module.main(
        [
            'packages/demo/src/demo/cli.py',
            'tools/demo.py',
            '--verbose',
            '--jobs',
            '3',
            '--timeout',
            '4.5',
            '--no-version',
            '--no-cache',
            '--cache-path',
            'var/cache/cli_smoke.json',
        ]
    )

    assert exit_code == 0
    assert captured
    assert captured[0].paths == (
        Path('packages/demo/src/demo/cli.py'),
        Path('tools/demo.py'),
    )
    assert captured[0].verbose is True
    assert captured[0].jobs == 3
    assert captured[0].timeout == 4.5
    assert captured[0].check_version is False
    assert captured[0].cache is False
    assert captured[0].cache_path == 'var/cache/cli_smoke.json'


def test_smoke_main_applies_config_defaults(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: list[RuntimeNamespace] = []
    config_path = tmp_path / 'tooling.toml'
    write_toml_text_file(
        config_path,
        '[tools.cli_smoke]\nverbose = true\njobs = 4\ntimeout = 8.5\ncheck_version = false\ncache = false\ncache_path = "var/cache/from-config-smoke.json"'
        '\n',
    )

    def fake_run(args: RuntimeNamespace) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(smoke_module, 'run', fake_run)

    exit_code = smoke_module.main(
        ['--config', str(config_path), '--config-section', 'tools.cli_smoke']
    )

    assert exit_code == 0
    assert captured
    assert captured[0].verbose is True
    assert captured[0].jobs == 4
    assert captured[0].timeout == 8.5
    assert captured[0].check_version is False
    assert captured[0].cache is False
    assert captured[0].cache_path == 'var/cache/from-config-smoke.json'


def test_smoke_run_accepts_direct_runtime_namespace(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = []
    args = RuntimeNamespace(
        paths=(),
        verbose=False,
        jobs=None,
        timeout=None,
        check_version=True,
        cache=None,
        cache_path=None,
    )

    def fake_run(args: RuntimeNamespace) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(smoke_module, '_run_cli_smoke_check', fake_run)

    assert smoke_module.run(args) == 0
    assert captured == [args]


def test_completions_main_invokes_cyclopts_entrypoint_with_shells_and_cache(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = []

    def fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(completions_module, 'run', fake_run)

    exit_code = completions_module.main(
        [
            'packages/di-effect-cli/src',
            '--output-dir',
            'var/artifacts/completions-test',
            '--shell',
            'bash',
            '--shell',
            'zsh',
            '--no-cache',
            '--cache-path',
            'var/cache/cli_completions.json',
        ]
    )

    assert exit_code == 0
    assert captured
    assert captured[0].paths == (Path('packages/di-effect-cli/src'),)
    assert captured[0].output_dir == 'var/artifacts/completions-test'
    assert captured[0].shells == ['bash', 'zsh']
    assert captured[0].cache is False
    assert captured[0].cache_path == 'var/cache/cli_completions.json'


def test_completions_main_applies_config_defaults(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: list[RuntimeNamespace] = []
    config_path = tmp_path / 'tooling.toml'
    write_toml_text_file(
        config_path,
        '[tools.cli_completions]\noutput_dir = "var/artifacts/from-config-completions"\nshells = ["fish"]\ncache = false\ncache_path = "var/cache/from-config-completions.json"'
        '\n',
    )

    def fake_run(args: RuntimeNamespace) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(completions_module, 'run', fake_run)

    exit_code = completions_module.main(
        ['--config', str(config_path), '--config-section', 'tools.cli_completions']
    )

    assert exit_code == 0
    assert captured
    assert captured[0].output_dir == 'var/artifacts/from-config-completions'
    assert captured[0].shells == ['fish']
    assert captured[0].cache is False
    assert captured[0].cache_path == 'var/cache/from-config-completions.json'
