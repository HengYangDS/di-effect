"""Tests run_policy static baseline and governance step selection."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

import di_effect_tooling.repo.policy.cli.run as run_policy_module
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.commands.assets.resources import build_resources_command
from di_effect_tooling.repo.runtime.commands.checks.control_plane.public import (
    build_control_plane_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.docs.commands import (
    build_docs_governance_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.governance.repo import (
    build_repo_governance_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.repo.boundaries import (
    build_repo_boundary_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.repo.dependencies import (
    build_repo_dependency_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.repo.runtime import (
    build_repo_runtime_check_command,
)
from di_effect_tooling.repo.runtime.commands.checks.repo.worktree import (
    build_repo_worktree_check_command,
)
from di_effect_tooling.workflow.execution.primitives.policy_runtime import should_run_step

# ============================================================================
# Tests
# ============================================================================


def test_policy_steps_use_public_entrypoints_for_static_baseline_checks(tmp_path: Path) -> None:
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

    expected_exact = {
        'Validate policy registry': [
            *build_repo_governance_check_command('policy-registry'),
        ],
        'Check surface migration closure': [
            *build_repo_governance_check_command('surface-migration-closure'),
        ],
        'Check shared allowlist runtime adoption': [
            *build_repo_governance_check_command('allowlist-runtime-adoption'),
        ],
        'Check tooling core authority': [
            *build_repo_governance_check_command('tooling-core-authority'),
        ],
        'Check entrypoint bootstrap': [
            *build_command_plane_tool_command(
                'repo.check.policy.entrypoint-bootstrap',
                python_executable=sys.executable,
            ),
        ],
        'Check tool shell surfaces': [
            *build_command_plane_tool_command(
                'repo.check.policy.tool-shells',
                python_executable=sys.executable,
            ),
        ],
        'Check skill activation contracts': [
            *build_control_plane_check_command('skill-activation'),
        ],
        'Check control-plane transport access': [
            *build_repo_governance_check_command('control-plane-transport-access'),
        ],
        'Check changed-scope reader access': [
            *build_repo_governance_check_command('changed-scope-access'),
        ],
        'Check optional requirement groups': [
            *build_command_plane_tool_command(
                'repo.requirements.optional-groups',
                '--check',
                python_executable=sys.executable,
            ),
        ],
        'Check package metadata policy tables': [
            *build_command_plane_tool_command(
                'repo.package.metadata.policy',
                '--check',
                python_executable=sys.executable,
            ),
        ],
        'Check format selection guide allowlist': [
            *build_command_plane_tool_command(
                'docs.sync.format-selection-guide',
                python_executable=sys.executable,
            ),
            '--check',
        ],
        'Check MCP example overlay sync': [
            *build_command_plane_tool_command(
                'workspace.mcp.sync-examples',
                python_executable=sys.executable,
            ),
            '--check',
        ],
        'Check dev requirements': [
            *build_command_plane_tool_command(
                'repo.requirements.dev',
                '--check',
                python_executable=sys.executable,
            ),
        ],
        'Check tooling lists': [
            *build_command_plane_tool_command(
                'repo.tool-stack.sync-lists',
                '--check',
                python_executable=sys.executable,
            ),
        ],
        'Check optional dependency usage': [
            *build_repo_dependency_check_command('optional-usage'),
        ],
        'Check optional extras': [
            *build_repo_dependency_check_command('optional-extras'),
        ],
        'Check config layout': [
            *build_command_plane_tool_command(
                'repo.check.config.layout',
                python_executable=sys.executable,
            ),
        ],
        'Check pyproject layout': [
            *build_command_plane_tool_command(
                'repo.check.layout.package-pyproject',
                python_executable=sys.executable,
            ),
        ],
        'Check dependency consistency': [
            *build_repo_dependency_check_command('consistency'),
        ],
        'Check dependency floors': [
            *build_repo_dependency_check_command('floor'),
        ],
        'Check lock platform markers': [
            *build_repo_dependency_check_command('lock-markers'),
        ],
        'Check package metadata': [
            *build_command_plane_tool_command(
                'repo.package.metadata.sync',
                '--check',
                python_executable=sys.executable,
            ),
        ],
        'Check package build targets': [
            *build_command_plane_tool_command(
                'repo.package.build-targets',
                '--check',
                python_executable=sys.executable,
            ),
        ],
        'Check CLI framework': [
            *build_command_plane_tool_command(
                'repo.check.cli.framework',
                python_executable=sys.executable,
            ),
        ],
        'Check CLI config wiring': [
            *build_command_plane_tool_command(
                'repo.check.cli.config',
                python_executable=sys.executable,
            ),
        ],
        'Check CLI help contract': [
            *build_command_plane_tool_command(
                'repo.check.cli.help-contract',
                python_executable=sys.executable,
            ),
        ],
        'Check CLI inventory': [
            *build_command_plane_tool_command(
                'docs.inventory.check',
                python_executable=sys.executable,
            ),
        ],
        'Check quality tooling inventory coverage': [
            *build_command_plane_tool_command(
                'repo.quality-inventory.check',
                python_executable=sys.executable,
            ),
        ],
        'Check governance principle registry': [
            *build_repo_governance_check_command('principle-registry'),
        ],
        'Check governance principle coverage': [
            *build_repo_governance_check_command('principle-coverage'),
        ],
        'Audit strict quality profiles': [
            *build_command_plane_tool_command(
                'repo.check.quality.strict-audits',
                '--cache',
                python_executable=sys.executable,
            ),
        ],
        'Audit advisory quality checks': [
            *build_command_plane_tool_command(
                'repo.check.quality.advisory',
                python_executable=sys.executable,
            ),
        ],
        'Check IDE settings': [
            *build_command_plane_tool_command(
                'workspace.ide.sync',
                python_executable=sys.executable,
            ),
            '--check',
            '--ide-dir',
            '.config/ide/pycharm',
        ],
        'Check plugin manifest schema': [
            *build_resources_command('plugin-manifest-schema'),
        ],
        'Check require_callable usage': [
            *build_repo_boundary_check_command('require-callable'),
        ],
        'Check python portability public exports': [
            *build_command_plane_tool_command(
                'repo.check.portability.public-api',
                python_executable=sys.executable,
            ),
        ],
        'Check python portability module boundary': [
            *build_command_plane_tool_command(
                'repo.check.portability.module-boundary',
                python_executable=sys.executable,
            ),
        ],
        'Check assembly dependency contracts': [
            *build_repo_dependency_check_command('assembly-contracts'),
        ],
        'Check import boundary contracts': [
            *build_repo_boundary_check_command('import-contracts'),
        ],
    }

    for label, command in expected_exact.items():
        assert by_label[label]['command'] == command

    assert by_label['Check TypeVar imports']['command'] == [
        *build_repo_boundary_check_command(
            'typevars',
            str(tmp_path / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core'),
        ),
    ]


def test_policy_steps_use_module_entrypoints_for_static_governance_checks(tmp_path: Path) -> None:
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

    expected_exact = {
        'Check doc naming': [
            *build_docs_governance_check_command(
                'naming',
                '--root',
                'docs',
            ),
        ],
        'Check doc filename casing': [
            *build_docs_governance_check_command('filename-casing'),
        ],
        'Check doc placeholders': [
            *build_command_plane_tool_command(
                'docs.placeholders',
                python_executable=sys.executable,
            ),
            '--root',
            'docs',
        ],
        'Check root artifacts': [
            *build_command_plane_tool_command(
                'repo.check.artifacts.root',
                python_executable=sys.executable,
            ),
        ],
        'Check repo root layout': [
            *build_command_plane_tool_command(
                'repo.check.layout.repo-root',
                python_executable=sys.executable,
            ),
        ],
        'Check AI signature residue': [
            *build_repo_governance_check_command('ai-signature-residue'),
        ],
        'Check MCP render contract': [
            *build_command_plane_tool_command(
                'repo.check.mcp.render',
                python_executable=sys.executable,
            ),
        ],
        'Check MCP/service invocation evidence': [
            *build_command_plane_tool_command(
                'repo.check.mcp.service-evidence',
                python_executable=sys.executable,
            ),
            '--refresh',
        ],
        'Check policy SSOT guard': [
            *build_repo_governance_check_command('policy-ssot'),
        ],
        'Check action profile contracts': [
            *build_repo_governance_check_command('action-profile-contracts'),
        ],
        'Check branch promotion policy': [
            *build_command_plane_tool_command(
                'repo.branch.promotion-policy',
                python_executable=sys.executable,
            ),
        ],
        'Check GitLab branch governance contract': [
            *build_command_plane_tool_command(
                'repo.branch.gitlab-governance',
                python_executable=sys.executable,
            ),
        ],
        'Check format template schema': [
            *build_command_plane_tool_command(
                'repo.check.quality.format-template-schema',
                python_executable=sys.executable,
            ),
        ],
        'Check var layout': [
            *build_command_plane_tool_command(
                'repo.check.layout.var',
                python_executable=sys.executable,
            ),
        ],
        'Check tools state': [*build_repo_runtime_check_command('tools-state')],
        'Check test layout': [
            *build_command_plane_tool_command(
                'repo.check.layout.tests',
                python_executable=sys.executable,
            ),
        ],
        'Check non-canonical artifact paths': [
            *build_command_plane_tool_command(
                'repo.check.artifacts.noncanonical',
                python_executable=sys.executable,
            ),
        ],
        'Check JSON rendering': [
            *build_command_plane_tool_command(
                'repo.check.quality.json-rendering',
                python_executable=sys.executable,
            ),
        ],
        'Check changed-scope guidance': [
            *build_repo_governance_check_command('changed-scope-guidance'),
        ],
        'Check agent harness trigger applicability': [
            *build_repo_governance_check_command('agent-harness-trigger-applicability'),
        ],
        'Check spec deltas': [
            *build_command_plane_tool_command(
                'repo.openspec.check.spec-deltas',
                python_executable=sys.executable,
            ),
        ],
        'Check OpenSpec live spec diff': [
            *build_command_plane_tool_command(
                'repo.openspec.check.live-spec-diff',
                python_executable=sys.executable,
            ),
        ],
        'Check OpenSpec spec topology': [
            *build_command_plane_tool_command(
                'repo.openspec.check.spec-topology',
                python_executable=sys.executable,
            ),
        ],
        'Check OpenSpec change completeness': [
            *build_command_plane_tool_command(
                'repo.openspec.check.change-completeness',
                python_executable=sys.executable,
            ),
        ],
        'Check primary worktree branch': [
            *build_repo_worktree_check_command('primary-branch'),
        ],
        'Check worktree single-writer isolation': [
            *build_repo_worktree_check_command('single-writer'),
        ],
    }

    for label, command in expected_exact.items():
        assert by_label[label]['command'] == command


def test_fast_policy_runs_openspec_live_spec_diff_guard(tmp_path: Path) -> None:
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base=None,
        head=None,
        root=tmp_path,
        changed_files=['openspec/specs/change-lifecycle/spec.md'],
        docs_scoped_files=None,
        docs_changed_only=False,
        mypy_changed_only=False,
        cli_changed_only=False,
        flags={},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    step = next(row for row in steps if row['label'] == 'Check OpenSpec live spec diff')

    assert step['command'] == [
        *build_command_plane_tool_command(
            'repo.openspec.check.live-spec-diff',
            python_executable=sys.executable,
        ),
    ]
    assert should_run_step(
        step,
        changed_only=True,
        flags={},
        changed_files=['openspec/specs/change-lifecycle/spec.md'],
        policy_mode='fast',
    )


def test_fast_policy_runs_config_layout_for_config_changes(tmp_path: Path) -> None:
    changed_files = ['.config/ci/scripts/new_bootstrap.sh']
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base=None,
        head=None,
        root=tmp_path,
        changed_files=changed_files,
        docs_scoped_files=None,
        docs_changed_only=False,
        mypy_changed_only=False,
        cli_changed_only=False,
        flags={'config': True, 'ci_templates': True},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    step = next(row for row in steps if row['label'] == 'Check config layout')

    assert step['command'] == [
        *build_command_plane_tool_command(
            'repo.check.config.layout',
            python_executable=sys.executable,
        ),
    ]
    assert step['requires'] == ['config']
    assert should_run_step(
        step,
        changed_only=True,
        flags={'config': True, 'ci_templates': True},
        changed_files=changed_files,
        policy_mode='fast',
    )
