"""Command-plane registration tests for canonical package-owned CLI entrypoints."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

from di_effect_tooling.repo.runtime.command_plane_registry.catalog import (
    iter_command_plane_command_specs,
)

# ============================================================================
# Test Data
# ============================================================================

MODULES = (
    'di_effect_tooling.docs.quality.strict.cli.audits',
    'di_effect_tooling.repo.ci.emulation.act',
    'di_effect_tooling.repo.ci.emulation.control',
    'di_effect_tooling.repo.ci.emulation.gitlab_local',
    'di_effect_tooling.repo.ci.quality.cli.advisory',
    'di_effect_tooling.repo.integration.cli.stack',
    'di_effect_tooling.repo.integration.cli.suite',
    'di_effect_tooling.repo.ci.pipeline.control',
    'di_effect_tooling.repo.package.build.control',
    'di_effect_tooling.repo.pre_commit.cli.scoped',
    'di_effect_tooling.tests.matrix.tox',
    'di_effect_tooling.repo.compliance.reporting.control',
    'di_effect_tooling.repo.compliance.reporting.diff',
    'di_effect_tooling.repo.compliance.reporting.format_migration',
    'di_effect_tooling.repo.policy.cli.run',
    'di_effect_tooling.workflow.execution.agentic_workflow',
    'di_effect_tooling.repo.autonomy.acceptance.problem_triggered.control',
    'di_effect_tooling.workflow.execution.examples',
    'di_effect_tooling.workflow.execution.snapshots.daily.control',
    'di_effect_tooling.workflow.execution.delivery.control',
    'di_effect_tooling.work_tracking.sync.reconcile',
    'di_effect_tooling.work_tracking.sync.project',
    'di_effect_tooling.workflow.execution.orchestration.cli.web_flask',
)
PATHS = (
    'packages/di-effect-tooling/src/di_effect_tooling/docs/quality/strict/cli/audits.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/ci/emulation/act.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/ci/emulation/gitlab_local.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/ci/quality/cli/advisory.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/integration/cli/stack.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/integration/cli/suite.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/package/build/control.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/pre_commit/cli/scoped.py',
    'packages/di-effect-tooling/src/di_effect_tooling/tests/matrix/tox.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/compliance/reporting/control.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/compliance/reporting/diff.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/compliance/reporting/format_migration.py',
    'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py',
    'packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/agentic_workflow.py',
    'packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/examples.py',
    'packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/snapshots/daily/control.py',
    'packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/delivery/control.py',
    'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/sync/reconcile.py',
    'packages/di-effect-tooling/src/di_effect_tooling/work_tracking/sync/project.py',
    'packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/orchestration/cli/web_flask.py',
)
DELIVERY_COMMAND_PATHS = (
    ('repo', 'workflow', 'examples'),
    ('repo', 'workflow', 'data-platform', 'golden-path'),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _registered_modules() -> set[str]:
    return {
        bound_module
        for spec in iter_command_plane_command_specs()
        for bound_module in spec.bound_modules
    }


def _registered_paths() -> set[tuple[str, ...]]:
    return {spec.path for spec in iter_command_plane_command_specs()}


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize('module_name', MODULES)
def test_canonical_modules_are_registered_and_importable(module_name: str) -> None:
    assert module_name in _registered_modules()
    imported = importlib.import_module(module_name)
    assert callable(getattr(imported, 'main', None)) or getattr(imported, 'app', None) is not None


@pytest.mark.parametrize('rel_path', PATHS)
def test_canonical_modules_do_not_depend_on_direct_path_guards(rel_path: str) -> None:
    text = Path(rel_path).read_text(encoding='utf-8')
    assert "if __name__ == '__main__':" not in text
    assert 'if __name__ == "__main__":' not in text


@pytest.mark.parametrize('command_path', DELIVERY_COMMAND_PATHS)
def test_delivery_subcommands_are_command_plane_paths(command_path: tuple[str, ...]) -> None:
    assert command_path in _registered_paths()
