"""Shared control-plane CLI test fixtures."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_cli.control_plane.__main__ as control_plane_cli_main
import di_effect_cli.control_plane.state.analysis.control.convergence as convergence_mod

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture(autouse=True)
def _stub_control_plane_governance_bootstrap(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep generic CLI tests focused by stubbing checkout governance materialization."""
    current_repo_local_mcp = {
        'status': 'current',
        'repair_required': False,
        'profile': '',
        'verification_available': True,
        'verification_error': '',
        'present_clients': [],
        'current_clients': [],
        'drifted_clients': [],
        'missing_clients': [],
        'unverified_clients': [],
        'repair_targets': [],
        'targets': [],
    }
    monkeypatch.setattr(
        control_plane_cli_main,
        'materialize_changed_scope_governance_facts_and_bind_env',
        lambda env, *, root, output_path, **kwargs: (
            {'schema_version': 1},
            str(output_path),
        ),
    )
    monkeypatch.setattr(
        control_plane_cli_main,
        'inspect_repo_local_configs',
        lambda **kwargs: dict(current_repo_local_mcp),
    )
    monkeypatch.setattr(
        control_plane_cli_main,
        'sync_repo_local_configs',
        lambda **kwargs: {'status': 'current', 'error': ''},
    )
    monkeypatch.setattr(
        convergence_mod,
        'inspect_repo_local_configs',
        lambda **kwargs: dict(current_repo_local_mcp),
    )
