"""CI pipeline step planning helpers.

Responsibility: build CI stage rows, filter selected stages, and validate option combinations.
Usage: import from the CI pipeline control runtime and focused package tests.
Boundary: plan assembly only; no environment mutation or step execution.
"""

# ============================================================================
# Imports
# ============================================================================

import sys

from attrs import frozen

import di_effect_tooling.repo.runtime.commands.checks.docs.commands as docs_command_kernel
import di_effect_tooling.repo.runtime.commands.execution.builders as shared_command_kernel
from di_effect_tooling.process.commands.rows import build_command_row
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_module_command,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.commands.checks.repo.portability import (
    build_repo_portability_check_command,
)

# ============================================================================
# Types and Constants
# ============================================================================

_Step = dict[str, object]
VALID_MODES = {'full', 'fast'}
CROSS_PLATFORM_REPORT_PATH = 'var/reports/compliance/cross-platform-portability.json'

# ============================================================================
# Public API
# ============================================================================


@frozen
class BuildFlags:
    """Optional CI stages enabled for this pipeline run."""

    check_hosted_templates: bool = False
    auto_optimize_docs: bool = False
    auto_fix_cross_platform: bool = False
    hosted_templates_require_present: bool = False

    @classmethod
    def from_namespace(cls, args: object) -> 'BuildFlags':
        """Build flags from CLI/runtime namespace."""
        return cls(
            check_hosted_templates=bool(getattr(args, 'check_hosted_templates', False)),
            auto_optimize_docs=bool(getattr(args, 'auto_optimize_docs', False)),
            auto_fix_cross_platform=bool(getattr(args, 'auto_fix_cross_platform', False)),
            hosted_templates_require_present=bool(
                getattr(args, 'hosted_templates_require_present', False)
            ),
        )


@frozen
class SkipFlags:
    """CI stages explicitly skipped for this pipeline run."""

    skip_template_check: bool = False
    skip_docs_opportunity_scan: bool = False
    skip_cross_platform_autofix: bool = False
    skip_hosted_ci_lint: bool = False
    skip_pre_commit: bool = False
    skip_policy: bool = False
    skip_tests: bool = False

    @classmethod
    def from_namespace(cls, args: object) -> 'SkipFlags':
        """Build skip flags from CLI/runtime namespace."""
        return cls(
            skip_template_check=bool(getattr(args, 'skip_template_check', False)),
            skip_docs_opportunity_scan=bool(getattr(args, 'skip_docs_opportunity_scan', False)),
            skip_cross_platform_autofix=bool(getattr(args, 'skip_cross_platform_autofix', False)),
            skip_hosted_ci_lint=bool(getattr(args, 'skip_hosted_ci_lint', False)),
            skip_pre_commit=bool(getattr(args, 'skip_pre_commit', False)),
            skip_policy=bool(getattr(args, 'skip_policy', False)),
            skip_tests=bool(getattr(args, 'skip_tests', False)),
        )

    def as_name_map(self) -> dict[str, bool]:
        """Map skip flags to stage names."""
        return {
            'template_check': self.skip_template_check,
            'docs_opportunity_scan': self.skip_docs_opportunity_scan,
            'cross_platform_autofix': self.skip_cross_platform_autofix,
            'hosted_ci_lint': self.skip_hosted_ci_lint,
            'pre_commit': self.skip_pre_commit,
            'policy': self.skip_policy,
            'tests': self.skip_tests,
        }


def build_steps(
    mode: str,
    *,
    flags: BuildFlags | None = None,
    governance_facts_manifest: str | None = None,
) -> list[_Step]:
    """Build CI steps for a given mode."""
    effective_flags = flags or BuildFlags()
    steps: list[_Step] = []
    steps.extend(_build_optional_steps(mode, effective_flags))
    steps.extend(_build_core_steps(mode, governance_facts_manifest=governance_facts_manifest))
    return steps


def select_steps(steps: list[_Step], *, skip_flags: SkipFlags | None = None) -> list[_Step]:
    """Filter CI steps according to skip options."""
    selected_skip_flags = (skip_flags or SkipFlags()).as_name_map()
    return [step for step in steps if not selected_skip_flags.get(str(step.get('name')), False)]


def validate_options(args: object) -> None:
    """Validate inter-dependent CLI options."""
    require_present = bool(getattr(args, 'hosted_templates_require_present', False))
    check_templates = bool(getattr(args, 'check_hosted_templates', False))
    if require_present and not check_templates:
        raise ValueError('--hosted-templates-require-present requires --check-hosted-templates')


# ============================================================================
# Private Helpers
# ============================================================================


def _build_optional_steps(mode: str, flags: BuildFlags) -> list[_Step]:
    steps: list[_Step] = []
    if flags.check_hosted_templates:
        steps.extend(_build_template_check_steps(flags.hosted_templates_require_present))
    if flags.auto_optimize_docs:
        steps.append(_build_docs_opportunity_scan_step(mode))
    for enabled, builder in ((flags.auto_fix_cross_platform, _build_cross_platform_autofix_step),):
        if enabled:
            steps.append(builder())
    return steps


def _build_template_check_steps(require_present: bool) -> list[_Step]:
    template_check_args = ['--target', 'github,gitlab', '--check']
    if require_present:
        template_check_args.append('--require-present')
    template_sync_command = build_required_command_plane_module_command(
        'di_effect_tooling.repo.ci.cli.templates',
        *template_check_args,
        python_executable=sys.executable,
    )
    return [
        build_command_row(
            template_sync_command,
            name='template_check',
            label='Checking hosted CI template sync',
        ),
    ]


def _build_docs_opportunity_scan_step(mode: str) -> _Step:
    return build_command_row(
        docs_command_kernel.build_docs_automation_command(
            apply=False,
            checks=False,
            fallback_full_scope=mode == 'full',
            fail_on_unfixed=True,
        ),
        name='docs_opportunity_scan',
        label='Scanning docs opportunities',
    )


def _build_cross_platform_autofix_step() -> _Step:
    return build_command_row(
        build_repo_portability_check_command(
            'cross-platform',
            '--fix',
            '--report-path',
            CROSS_PLATFORM_REPORT_PATH,
        ),
        name='cross_platform_autofix',
        label='Applying cross-platform safe fixes',
    )


def _build_core_steps(
    mode: str,
    *,
    governance_facts_manifest: str | None = None,
) -> list[_Step]:
    pre_commit = build_required_command_plane_tool_command(
        'repo.pre-commit.run',
        python_executable=sys.executable,
    )
    if mode == 'full':
        pre_commit.extend(['--all-files', '--hook-stage', 'manual', '--color'])

    policy_profile = {'fast': 'fast-cached', 'full': 'full-cached'}.get(mode)
    policy = shared_command_kernel.build_policy_cli_command(
        policy_mode='local' if mode == 'fast' else mode,
        profile=policy_profile,
        changed_only=mode == 'fast',
        governance_facts_manifest=governance_facts_manifest,
        frontloaded_scope=mode == 'fast' and not governance_facts_manifest,
    )
    tests = _build_test_step_command(
        mode,
        governance_facts_manifest=governance_facts_manifest,
    )

    return [
        build_command_row(
            pre_commit,
            name='pre_commit',
            label='Running pre-commit',
        ),
        build_command_row(
            policy,
            name='policy',
            label=f'Running policy ({mode})',
        ),
        build_command_row(
            tests,
            name='tests',
            label=f'Running tests ({mode})',
        ),
    ]


def _build_test_step_command(
    mode: str,
    *,
    governance_facts_manifest: str | None = None,
) -> list[str]:
    if mode == 'fast':
        return shared_command_kernel.build_changed_tests_command(
            fast=True,
            fallback='none',
            governance_facts_manifest=governance_facts_manifest,
            frontloaded_scope=not governance_facts_manifest,
        )
    command = shared_command_kernel.build_test_command('full') or []
    command.append('--no-cov-fail')
    return command
