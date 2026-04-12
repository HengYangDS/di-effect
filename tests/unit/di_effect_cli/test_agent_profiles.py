"""Tests for tracked agent git policy profiles."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.config.loaders.files import load_toml_mapping

# ============================================================================
# Helpers
# ============================================================================


def _load_profile(name: str) -> dict:
    root = Path(__file__).resolve().parents[3]
    path = root / '.config' / 'tooling' / 'agents' / 'profiles' / '{0}.toml'.format(name)
    return load_toml_mapping(path)


# ============================================================================
# Tests
# ============================================================================


def test_interactive_profile_prepends_universal_gate_command() -> None:
    payload = _load_profile('interactive')

    assert payload['pre_commit_commands'][0] == (
        'python -m scripts.run.run_universal_gate --stage commit --execute --source agent_profile_interactive'
    )
    assert payload['pre_commit_commands'][1:] == [
        'python -m scripts.checks.check_module_layout --changed-only',
        'python -m scripts.checks.check_visibility_paths --changed-only',
    ]


def test_unattended_profile_prepends_universal_gate_command() -> None:
    payload = _load_profile('unattended')

    assert payload['pre_commit_commands'][0] == (
        'python -m scripts.run.run_universal_gate --stage commit --execute --source agent_profile_unattended'
    )
    assert payload['pre_commit_commands'][1:] == [
        'python -m scripts.checks.check_module_layout --changed-only',
        'python -m scripts.checks.check_visibility_paths --changed-only',
    ]
