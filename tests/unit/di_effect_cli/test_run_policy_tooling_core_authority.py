"""Tests run_policy inclusion for tooling core-authority governance."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.cli.run as run_policy_module
from di_effect_tooling.repo.runtime.commands.checks.governance.repo import (
    build_repo_governance_check_command,
)

# ============================================================================
# Tests
# ============================================================================


def test_policy_steps_include_tooling_core_authority_check(tmp_path: Path) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=['.config/tooling/repo/tooling_core_authority.toml'],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'packages': True, 'policy': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )

    target = next(step for step in steps if step.get('label') == 'Check tooling core authority')
    assert target['command'] == build_repo_governance_check_command('tooling-core-authority')
