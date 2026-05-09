"""Tests run_policy surface-specific governance step selection."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

import di_effect_tooling.repo.policy.cli.run as run_policy_module
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_POLICY_MODES
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.commands.checks.governance.repo import (
    build_repo_governance_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.repo.portability import (
    build_repo_portability_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.repo.runtime import (
    build_repo_runtime_check_command,
)

# ============================================================================
# Tests
# ============================================================================


def test_policy_steps_include_process_lifecycle_audit(tmp_path: Path) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=[
            'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules/__main__.py'
        ],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'text': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(
        step for step in steps if step.get('label') == 'Audit process lifecycle governance'
    )
    assert target['command'] == build_command_plane_tool_command(
        'repo.autonomy.lifecycle-audit',
        '--strict',
        python_executable=sys.executable,
    )


def test_policy_steps_include_temporal_runtime_governance_check(tmp_path: Path) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=[
            'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules/__main__.py'
        ],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'text': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(
        step for step in steps if step.get('label') == 'Check Temporal runtime governance'
    )
    command = target['command']
    assert command == build_repo_runtime_check_command('temporal.governance')


def test_policy_steps_include_temporal_domain_boundaries_check(tmp_path: Path) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=[
            'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/__main__.py'
        ],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'text': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(step for step in steps if step.get('label') == 'Check Temporal domain boundaries')
    command = target['command']
    assert command == build_repo_runtime_check_command('temporal.domain-boundaries')


def test_policy_steps_include_path_resolution_wrapper_check(tmp_path: Path) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=[
            'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules/__main__.py'
        ],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'scripts': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(step for step in steps if step.get('label') == 'Check path-resolution wrappers')
    assert target['command'] == build_command_plane_tool_command(
        'repo.check.paths.resolution-wrappers',
        python_executable=sys.executable,
    )


def test_policy_steps_include_governance_fact_access_check(tmp_path: Path) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=[
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/changed_scope/governance_facts/manifest.py'
        ],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'text': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(
        step for step in steps if step.get('label') == 'Check control-plane transport access'
    )
    assert target['command'] == build_repo_governance_check_command(
        'control-plane-transport-access'
    )


def test_policy_steps_include_changed_scope_access_check(tmp_path: Path) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=[
            'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/scope/changes.py'
        ],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'packages': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(
        step for step in steps if step.get('label') == 'Check changed-scope reader access'
    )
    assert target['command'] == build_repo_governance_check_command('changed-scope-access')


def test_policy_steps_include_surface_migration_closure_check(tmp_path: Path) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=[
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/surface_registry/projection.py'
        ],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'packages': True, 'scripts': True, 'policy': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(step for step in steps if step.get('label') == 'Check surface migration closure')
    assert target['command'] == build_repo_governance_check_command('surface-migration-closure')


def test_policy_steps_include_path_glob_selector_policy_check(tmp_path: Path) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=[
            'packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/model/selectors.py'
        ],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'packages': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(step for step in steps if step.get('label') == 'Check path-glob selector policy')
    assert target['command'] == build_command_plane_tool_command(
        'repo.check.paths.glob-selectors',
        python_executable=sys.executable,
    )


def test_policy_steps_include_python_portability_authority_check(tmp_path: Path) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=[
            'packages/di-effect-core/src/di_effect_core/injector/services/asyncio/resolver.py'
        ],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'packages': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(
        step for step in steps if step.get('label') == 'Check python portability authority'
    )
    assert target['command'] == build_repo_portability_check_command('capability-authority')


def test_policy_steps_include_artifact_path_defaults_check(tmp_path: Path) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=[
            'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/__main__.py'
        ],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'scripts': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(step for step in steps if step.get('label') == 'Check artifact path defaults')
    assert target['command'] == build_command_plane_tool_command(
        'repo.check.artifacts.defaults',
        python_executable=sys.executable,
    )


def test_policy_steps_include_execution_surface_private_access_check(tmp_path: Path) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=[
            'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules/__main__.py'
        ],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'scripts': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(
        step for step in steps if step.get('label') == 'Check execution-surface private-access'
    )
    assert target['command'] == build_command_plane_tool_command(
        'repo.check.boundaries.execution-surface-private-access',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules/__main__.py',
        python_executable=sys.executable,
    )


def test_policy_steps_include_generic_private_slab_check(tmp_path: Path) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=[
            'packages/di-effect-cli/src/di_effect_cli/control_plane/commands/tasking/tasks.py'
        ],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'python': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(step for step in steps if step.get('label') == 'Check generic private slabs')
    assert target['command'] == build_command_plane_tool_command(
        'repo.check.boundaries.generic-private-slabs',
        python_executable=sys.executable,
    )


def test_policy_steps_include_convergence_volume_check(tmp_path: Path) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=['packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py'],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'python': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(step for step in steps if step.get('label') == 'Check convergence volume')
    assert target['command'] == build_command_plane_tool_command(
        'repo.check.governance.convergence-volume',
        '--max-net-lines',
        '222237',
        '--max-changed-files',
        '9801',
        '--max-owner-net-lines',
        '219572',
        python_executable=sys.executable,
    )


def test_policy_steps_include_convergence_shape_baseline_budget(tmp_path: Path) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=['packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py'],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'python': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(step for step in steps if step.get('label') == 'Check convergence shape')
    assert target['command'] == build_command_plane_tool_command(
        'repo.check.governance.convergence-shape',
        '--max-manual-data-inits',
        '0',
        '--max-simple-namespace-files',
        '103',
        '--max-namedtuple-classes',
        '164',
        '--max-local-parse-args',
        '0',
        '--max-cache-protocol-copies',
        '0',
        '--max-private-passthrough-functions',
        '0',
        python_executable=sys.executable,
    )


def test_policy_steps_include_public_private_alias_boundary_check(tmp_path: Path) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=[
            'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime/loading.py'
        ],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={'python': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(
        step for step in steps if step.get('label') == 'Check public/private alias boundary'
    )
    assert target['command'] == build_repo_governance_check_command('public-private-alias-boundary')


def test_policy_steps_include_quality_inventory_check(tmp_path: Path) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=False,
        base=None,
        head=None,
        root=tmp_path,
        changed_files=None,
        docs_scoped_files=None,
        docs_changed_only=False,
        mypy_changed_only=False,
        cli_changed_only=False,
        flags={},
        policy_mode='full',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(step for step in steps if step.get('label') == 'Check quality tooling inventory')
    assert target['command'] == build_command_plane_tool_command(
        'repo.quality-inventory.generate',
        '--check',
        python_executable=sys.executable,
    )
    assert target['modes'] == list(QUALITY_INVENTORY_POLICY_MODES)


def test_policy_steps_include_repo_ontology_and_docos_artifact_checks(tmp_path: Path) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=False,
        base=None,
        head=None,
        root=tmp_path,
        changed_files=None,
        docs_scoped_files=None,
        docs_changed_only=False,
        mypy_changed_only=False,
        cli_changed_only=False,
        flags={},
        policy_mode='full',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    by_label = {step['label']: step for step in steps}

    assert by_label['Check Repo ontology compiled view']['command'] == (
        build_command_plane_tool_command(
            'repo.ontology.generate',
            '--check',
            python_executable=sys.executable,
        )
    )
    assert by_label['Check DocOS artifacts']['command'] == build_command_plane_tool_command(
        'docs.artifacts.control',
        '--check',
        python_executable=sys.executable,
    )
