"""Tests for scoped OpenSpec taxonomy overview policy wiring in run_policy."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.policy.change_flags as policy_change_flags
import di_effect_tooling.repo.policy.shared as policy_shared
from scripts.run import run_policy

# ============================================================================
# Tests
# ============================================================================


def test_policy_steps_skip_openspec_taxonomy_overview_without_relevant_changes(tmp_path):
    script_path = tmp_path / 'scripts' / 'run' / 'demo.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text('def demo() -> None:\n    return None\n', encoding='utf-8')
    changed_files = ['scripts/run/demo.py']
    flags = policy_change_flags._build_change_flags(changed_files)  # noqa: SLF001
    flags.update(policy_change_flags._resolve_cli_change_flags(tmp_path, changed_files))  # noqa: SLF001
    steps = run_policy.policy_step_builder._policy_steps(  # noqa: SLF001
        True,
        None,
        None,
        tmp_path,
        changed_files,
        changed_files,
        True,
        True,
        True,
        flags,
        'local',
        None,
        None,
        None,
    )
    taxonomy_step = {step['label']: step for step in steps}['Check OpenSpec taxonomy overview']

    assert (
        policy_shared._should_run_step(  # noqa: SLF001
            taxonomy_step,
            changed_only=True,
            flags=flags,
            changed_files=changed_files,
            policy_mode='local',
        )
        is False
    )
