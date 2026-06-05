"""Help-smoke coverage for env entrypoints."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.repo.host_env.__main__ as host_env_main
import di_effect_tooling.repo.host_env.control as host_env_control
import di_effect_tooling.repo.requirements.__main__ as requirements_main
import di_effect_tooling.repo.requirements.control as requirements_control
from tests._tooling_entrypoints_support import assert_help_module

# ============================================================================
# Test Data
# ============================================================================

ENV_ENTRYPOINTS = (
    (
        host_env_main,
        'di_effect_tooling.repo.host_env',
    ),
    (
        requirements_main,
        'di_effect_tooling.repo.requirements',
    ),
)
BOOTSTRAP_CONTROL_HELP_CASES = (
    (
        host_env_control,
        ('doctor', '--help'),
        'di-effect env',
    ),
    (
        requirements_control,
        ('--help',),
        'di-effect env install',
    ),
)
BOOTSTRAP_SHARED_CONFIG_OPTION_CASES = (
    (
        host_env_control,
        ('doctor', '--config', 'config.toml'),
        'di-effect env',
    ),
    (
        host_env_control,
        ('doctor', '--config-section', 'tools.host_env'),
        'di-effect env',
    ),
    (
        host_env_control,
        ('doctor', '--log-json'),
        'di-effect env',
    ),
    (
        requirements_control,
        ('--config', 'config.toml', '--print-path'),
        'di-effect env install',
    ),
    (
        requirements_control,
        ('--config-section', 'tools.requirements', '--print-path'),
        'di-effect env install',
    ),
    (
        requirements_control,
        ('--log-json', '--print-path'),
        'di-effect env install',
    ),
)
BOOTSTRAP_SHARED_CONFIG_OPTIONS = ('--config', '--config-section', '--log-json')

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(('module', 'module_name'), ENV_ENTRYPOINTS)
def test_env_module_entrypoints_load_with_help(module: object, module_name: str) -> None:
    assert module.__file__ is not None
    assert_help_module(module_name)


@pytest.mark.parametrize(('module', 'argv', 'prog'), BOOTSTRAP_CONTROL_HELP_CASES)
def test_bootstrap_control_help_does_not_advertise_shared_config_noops(
    module: object,
    argv: tuple[str, ...],
    prog: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert module.main(list(argv), prog=prog) == 0

    output = capsys.readouterr().out
    for option in BOOTSTRAP_SHARED_CONFIG_OPTIONS:
        assert option not in output


@pytest.mark.parametrize(('module', 'argv', 'prog'), BOOTSTRAP_SHARED_CONFIG_OPTION_CASES)
def test_bootstrap_control_parsers_reject_shared_config_noops(
    module: object,
    argv: tuple[str, ...],
    prog: str,
) -> None:
    assert module.main(list(argv), prog=prog) == 2
