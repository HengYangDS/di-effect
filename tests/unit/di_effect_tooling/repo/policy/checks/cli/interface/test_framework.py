"""Tests for the CLI framework check."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.reporting.output as output_module
import di_effect_tooling.repo.policy.checks.cli.interface.framework as module
import di_effect_tooling.repo.policy.checks.surfaces.cli._framework.policy as framework_policy
import di_effect_tooling.repo.policy.checks.surfaces.cli.framework as inspection_module
from tests._factories import write_text_fixture
from tests._namespace import TestNamespace
from tests._policy_check_cli_reporting_support import assert_failure_report
from tests._policy_check_cli_reporting_support import capture_lines
from tests._policy_check_cli_reporting_support import capture_reports
from tests._policy_check_cli_reporting_support import patch_fingerprint_cache_hit
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_path_matches_prefix_accepts_exact_and_nested() -> None:
    prefix = 'packages/di-effect-cli'

    assert inspection_module._path_matches_prefix(prefix, prefix)  # noqa: SLF001
    assert inspection_module._path_matches_prefix('packages/di-effect-cli/doctor.py', prefix)  # noqa: SLF001
    assert not inspection_module._path_matches_prefix(  # noqa: SLF001
        'packages/di-effect-cli-extra/doctor.py',
        prefix,
    )


def test_cli_framework_decision_keeps_cyclopts_as_bounded_pilot() -> None:
    assert framework_policy.CLI_FRAMEWORK_ACTIVE_FRAMEWORK == 'typer'
    assert framework_policy.CLI_FRAMEWORK_ACTIVE_ADAPTER == (
        'di_effect_tooling.cli.runtime_support.entrypoint'
    )
    assert framework_policy.CLI_FRAMEWORK_CANDIDATE_FRAMEWORK == 'cyclopts'
    assert (
        framework_policy.CLI_FRAMEWORK_CANDIDATE_STATUS == 'global-replacement-benchmark-required'
    )
    assert framework_policy.CLI_FRAMEWORK_PILOT_FRAMEWORK == 'cyclopts'
    assert framework_policy.CLI_FRAMEWORK_PILOT_STATUS == 'leaf-command-active'
    assert framework_policy.CLI_FRAMEWORK_PILOT_COMMAND_TOOL_IDS == (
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
    assert any(
        'command registry inventory parity' in item
        for item in framework_policy.CLI_FRAMEWORK_MIGRATION_REQUIRES
    )
    assert inspection_module.collect_cli_framework_migration_proof_gate_issues() == []


def test_cli_framework_migration_gate_check_flags_missing_or_unregistered_tools(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        inspection_module,
        'CLI_FRAMEWORK_MIGRATION_PROOF_GATES',
        (
            framework_policy.CliFrameworkMigrationProofGate(
                id='command-inventory-parity',
                covers=('wrong-coverage',),
                tool_ids=('docs.inventory.check', 'missing.tool'),
                evidence_scope='wrong-scope',
            ),
        ),
    )

    issues = inspection_module.collect_cli_framework_migration_proof_gate_issues()

    assert (
        '.config/tooling/repo/cli_framework.toml: missing Cyclopts migration proof gates: '
        'benchmark-evidence, help-exit-code-parity, shell-completion-parity'
    ) in issues
    assert (
        ".config/tooling/repo/cli_framework.toml: gate 'command-inventory-parity' "
        'covers missing: command-inventory-parity'
    ) in issues
    assert (
        ".config/tooling/repo/cli_framework.toml: gate 'command-inventory-parity' "
        'tool_ids unknown: missing.tool'
    ) in issues
    assert (
        ".config/tooling/repo/cli_framework.toml: gate 'command-inventory-parity' "
        "evidence_scope must be 'command-plane-registry'"
    ) in issues
    assert (
        ".config/tooling/repo/cli_framework.toml: gate 'command-inventory-parity' "
        "references unregistered command-plane tool id 'missing.tool'"
    ) in issues


def test_cli_framework_migration_gate_check_flags_help_contract_tool_regression(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    gates_by_id = {gate.id: gate for gate in framework_policy.CLI_FRAMEWORK_MIGRATION_PROOF_GATES}
    monkeypatch.setattr(
        inspection_module,
        'CLI_FRAMEWORK_MIGRATION_PROOF_GATES',
        (
            gates_by_id['command-inventory-parity'],
            framework_policy.CliFrameworkMigrationProofGate(
                id='help-exit-code-parity',
                covers=('help-text-parity', 'exit-code-parity', 'public-command-smoke'),
                tool_ids=('repo.check.cli.smoke',),
                evidence_scope='command-plane-registry',
            ),
            gates_by_id['shell-completion-parity'],
            gates_by_id['benchmark-evidence'],
        ),
    )

    issues = inspection_module.collect_cli_framework_migration_proof_gate_issues()

    assert issues == [
        ".config/tooling/repo/cli_framework.toml: gate 'help-exit-code-parity' "
        'tool_ids missing: repo.check.cli.help-contract'
    ]


def test_cli_framework_pilot_check_rejects_undeclared_cyclopts_binding(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    specs = tuple(inspection_module.iter_command_plane_command_specs())
    extra_spec = specs[0].__class__(
        path=('demo',),
        module='demo',
        help='Demo.',
        kind='cyclopts_app',
        prefix=(),
        tool_id='demo.cyclopts',
    )
    monkeypatch.setattr(
        inspection_module,
        'iter_command_plane_command_specs',
        lambda: (*specs, extra_spec),
    )

    issues = inspection_module.collect_cli_framework_pilot_issues()

    assert (
        '.config/tooling/repo/cli_framework.toml: undeclared Cyclopts command-plane bindings: '
        'demo.cyclopts'
    ) in issues


def test_collect_file_violations_flags_direct_click_import_in_enforced_prefix(
    tmp_path: Path,
) -> None:
    root = tmp_path
    target = root / 'packages' / 'di-effect-cli' / 'doctor.py'
    write_text_fixture(target, 'import click\n')

    violations = inspection_module._collect_file_violations(root, [target])  # noqa: SLF001

    assert violations == [
        ('packages/di-effect-cli/doctor.py', 1, 'direct click import: import click')
    ]


def test_collect_file_violations_allows_click_import_outside_enforced_prefix(
    tmp_path: Path,
) -> None:
    root = tmp_path
    target = root / 'packages' / 'di-effect-tooling' / 'runtime.py'
    write_text_fixture(target, 'import click\n')

    violations = inspection_module._collect_file_violations(root, [target])  # noqa: SLF001

    assert violations == []


def test_main_invokes_cyclopts_entrypoint_with_root_and_paths(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = []

    def fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(module, '_run_cli_framework_import_check', fake_run)

    exit_code = module.main(
        [
            '--root',
            '/tmp/repo',
            '--path',
            'packages/di-effect-cli',
            '--path',
            'tools',
        ]
    )

    assert exit_code == 0
    assert captured
    assert captured[0].root == '/tmp/repo'
    assert captured[0].paths == ['packages/di-effect-cli', 'tools']


def test_main_applies_cyclopts_config_defaults(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = []
    config_path = tmp_path / 'tooling.toml'
    write_toml_text_file(
        config_path,
        '\n'.join(
            [
                '[tools.cli_framework]',
                'root = "/tmp/config-root"',
                'paths = ["packages/di-effect-cli"]',
            ]
        )
        + '\n',
    )

    def fake_run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(module, '_run_cli_framework_import_check', fake_run)

    exit_code = module.main(
        [
            '--config',
            str(config_path),
            '--config-section',
            'tools.cli_framework',
            '--path',
            'tools',
        ]
    )

    assert exit_code == 0
    assert captured
    assert captured[0].root == '/tmp/config-root'
    assert captured[0].paths == ['tools']


def test_run_emits_cache_skip(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    messages = patch_fingerprint_cache_hit(monkeypatch, module)
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module._run_cli_framework_import_check(TestNamespace(root=None, paths=None))  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['CLI framework skipped: cache hit.']


def test_run_emits_failure_report_for_framework_violations(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'collect_cli_framework_violations',
        lambda _root, _pathspecs: (
            ('packages/di-effect-cli/doctor.py', 7, 'direct click import: import click'),
        ),
    )
    monkeypatch.setattr(module, 'compute_cli_framework_fingerprint', lambda _root, _paths: 'abc')

    exit_code = module._run_cli_framework_import_check(TestNamespace(root=None, paths=None))  # noqa: SLF001

    assert exit_code == 1
    assert_failure_report(
        reports,
        module,
        ['packages/di-effect-cli/doctor.py:7: direct click import: import click'],
        require_sections=True,
    )


def test_run_emits_success_when_framework_usage_is_clean(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'collect_cli_framework_violations', lambda _root, _pathspecs: ())
    monkeypatch.setattr(module, 'compute_cli_framework_fingerprint', lambda _root, _paths: 'abc')

    exit_code = module._run_cli_framework_import_check(TestNamespace(root=None, paths=None))  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['CLI framework passed.']
