"""Tests for di_effect_tooling.repo.commands.benchmarks CLI wiring."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.tests.cli.benchmark_baseline as baseline
import di_effect_tooling.tests.cli.benchmark_compare as compare
from tests._factories import repository_root
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize('module', [baseline, compare])
def test_benchmark_callbacks_prepare_cli_args(
    monkeypatch: pytest.MonkeyPatch, module: object
) -> None:
    calls = {}
    ctx = TestNamespace()

    def _fake_prepare_cli_args(ctx_value: object, **kwargs: object) -> object:
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        return TestNamespace()

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args, raising=False)

    module._apply_config(
        ctx=ctx,
        config_path='tooling.toml',
        config_section='di_effect_tooling.repo.commands.benchmarks',
        log_json=True,
    )

    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs'] == {
        'config_path': 'tooling.toml',
        'config_section': 'di_effect_tooling.repo.commands.benchmarks',
        'log_json': True,
        'script_path': Path(module.__file__),
    }


def test_benchmark_command_modules_do_not_use_retired_option_kernel() -> None:
    root = repository_root()
    offenders = []
    token = ''.join(('apply_', 'cli_', 'options('))
    benchmark_root = (
        root / 'packages' / 'di-effect-tooling' / 'src' / 'di_effect_tooling' / 'tests' / 'cli'
    )

    for path in sorted(benchmark_root.glob('benchmark_*.py')):
        if token in path.read_text(encoding='utf-8'):
            offenders.append(path.relative_to(root).as_posix())

    assert offenders == []
