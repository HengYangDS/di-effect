"""Tests for CLI framework policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.cli._framework.policy as cli_framework_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert cli_framework_policy.CLI_FRAMEWORK_DEFAULT_PATHS == (
        'tools',
        'packages/di-effect-cli',
    )
    assert 'packages/di-effect-cli' in cli_framework_policy.CLI_FRAMEWORK_ADAPTER_ENFORCED_PREFIXES
    assert cli_framework_policy.CLI_FRAMEWORK_EXCLUDED_DIRS
    assert cli_framework_policy.CLI_FRAMEWORK_PILOT_FRAMEWORK == 'cyclopts'
    assert cli_framework_policy.CLI_FRAMEWORK_PILOT_STATUS == 'leaf-command-active'
    assert cli_framework_policy.CLI_FRAMEWORK_PILOT_COMMAND_TOOL_IDS == (
        'repo.branch.audit-forbidden-remote',
        'repo.branch.commit-messages',
        'repo.branch.gitlab-admin',
        'repo.branch.gitlab-governance',
        'repo.branch.promotion-policy',
        'repo.changed-scope.paths',
        'repo.check.boundaries.execution',
        'repo.check.boundaries.execution-surface-private-access',
        'repo.check.boundaries.generic-private-slabs',
        'repo.check.boundaries.private-imports',
        'repo.check.boundaries.private-symbol-access',
        'repo.check.boundaries.require-callable',
        'repo.check.boundaries.text',
        'repo.check.cli.config',
        'repo.check.cli.framework',
        'repo.check.cli.completions',
        'repo.check.cli.help-contract',
        'repo.check.cli.smoke',
        'repo.check.dependencies.consistency',
        'repo.check.dependencies.floor',
        'repo.check.dependencies.lock-markers',
        'repo.check.dependencies.optional-extras',
        'repo.check.dependencies.optional-usage',
        'repo.check.governance.exception-budget',
        'repo.check.governance.agent-harness-status',
        'repo.check.governance.policy-registry',
        'repo.check.governance.principle-coverage',
        'repo.check.governance.principle-registry',
        'repo.check.governance.public-api-registry',
        'repo.check.governance.ai-signature-residue',
        'repo.check.governance.phase-selector-residue',
        'repo.check.governance.residue-boundary',
        'repo.check.governance.retired-terms',
        'repo.check.governance.stage-markers',
        'repo.check.governance.work-tracking-convergence',
        'repo.check.layout.governed-python',
        'repo.check.layout.module-layout',
        'repo.check.layout.package-pyproject',
        'repo.check.layout.python-blank-lines',
        'repo.check.layout.repo-root',
        'repo.check.layout.root-pyproject',
        'repo.check.layout.tests',
        'repo.check.layout.var',
        'repo.check.artifacts.backup-residue',
        'repo.check.artifacts.defaults',
        'repo.check.artifacts.noncanonical',
        'repo.check.artifacts.root',
        'repo.check.paths.glob-selectors',
        'repo.check.paths.resolution-wrappers',
        'repo.check.policy.entrypoint-bootstrap',
        'repo.check.policy.tool-shells',
        'repo.check.portability.imports',
        'repo.check.quality.bom',
        'repo.check.quality.diff-coverage',
        'repo.check.quality.docformatter',
        'repo.check.quality.docstr-coverage',
        'repo.check.quality.json-rendering',
        'repo.check.quality.mypy',
        'repo.check.quality.pydoclint',
        'repo.check.quality.ruff',
        'repo.check.quality.ty',
        'repo.check.worktree.primary-branch',
        'repo.check.worktree.primary-mutation',
        'repo.check.worktree.single-writer',
        'repo.normalize.module-layout',
        'repo.openspec.check.artifact-paths',
        'repo.openspec.check.capability-profiles',
        'repo.openspec.check.change-completeness',
        'repo.openspec.check.live-spec-diff',
        'repo.openspec.check.spec-deltas',
        'repo.openspec.check.toolchain-probe',
    )
    gate_ids = {gate.id for gate in cli_framework_policy.CLI_FRAMEWORK_MIGRATION_PROOF_GATES}
    assert gate_ids == {
        'benchmark-evidence',
        'command-inventory-parity',
        'help-exit-code-parity',
        'shell-completion-parity',
    }
    benchmark_gate = next(
        gate
        for gate in cli_framework_policy.CLI_FRAMEWORK_MIGRATION_PROOF_GATES
        if gate.id == 'benchmark-evidence'
    )
    help_gate = next(
        gate
        for gate in cli_framework_policy.CLI_FRAMEWORK_MIGRATION_PROOF_GATES
        if gate.id == 'help-exit-code-parity'
    )
    assert help_gate.tool_ids == ('repo.check.cli.smoke', 'repo.check.cli.help-contract')
    assert benchmark_gate.tool_ids == (
        'test.benchmarks',
        'test.benchmark.baseline',
        'test.benchmark.compare',
    )
    assert benchmark_gate.evidence_scope == 'python-portability-authority.runtime.portability-lanes'


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'cli_framework.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[scan]',
                'default_paths = ["./alpha", "beta"]',
                'adapter_enforced_prefixes = ["alpha", "beta"]',
                'excluded_dirs = ["cache", "tmp"]',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_CLI_FRAMEWORK_POLICY_PATH', str(policy_path))
    module = importlib.reload(cli_framework_policy)
    try:
        assert module.CLI_FRAMEWORK_DEFAULT_PATHS == ('alpha', 'beta')
        assert module.CLI_FRAMEWORK_ADAPTER_ENFORCED_PREFIXES == ('alpha', 'beta')
        assert module.CLI_FRAMEWORK_EXCLUDED_DIRS == ('cache', 'tmp')
    finally:
        monkeypatch.delenv('DI_EFFECT_CLI_FRAMEWORK_POLICY_PATH', raising=False)
        importlib.reload(module)
