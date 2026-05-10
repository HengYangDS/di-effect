"""Tests for tracked agent git policy profiles."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from tests._factories import repository_root

# ============================================================================
# Private Helpers
# ============================================================================


def _load_profile(name: str) -> dict:
    root = repository_root()
    path = root / '.config' / 'tooling' / 'control_plane' / 'profiles' / f'{name}.toml'
    return load_toml_mapping(path)


# ============================================================================
# Tests
# ============================================================================


def test_interactive_profile_prepends_skill_activation_command() -> None:
    payload = _load_profile('interactive')

    assert payload['pre_commit_commands'][0] == (
        'di-effect control-plane check skill-activation --working-tree-scope'
    )
    assert payload['pre_commit_commands'][1:] == [
        'di-effect repo check layout python-blank-lines --changed-only',
        'di-effect repo check layout module-layout --changed-only --no-cache',
        'di-effect repo check boundaries private-imports --changed-only',
    ]


def test_unattended_profile_prepends_skill_activation_command() -> None:
    payload = _load_profile('unattended')

    assert payload['pre_commit_commands'][0] == (
        'di-effect control-plane check skill-activation --working-tree-scope'
    )
    assert payload['pre_commit_commands'][1:] == [
        'di-effect repo check layout python-blank-lines --changed-only',
        'di-effect repo check layout module-layout --changed-only --no-cache',
        'di-effect repo check boundaries private-imports --changed-only',
    ]
