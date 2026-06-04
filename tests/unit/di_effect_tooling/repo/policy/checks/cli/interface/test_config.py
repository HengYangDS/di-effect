"""Tests for the CLI config wiring CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.reporting.output as output_module
import di_effect_tooling.repo.policy.checks.cli.artifacts.backup_residue as artifact_backup_residue_module
import di_effect_tooling.repo.policy.checks.cli.artifacts.root as artifact_root_module
import di_effect_tooling.repo.policy.checks.cli.boundaries.callables.requirements as boundary_require_callable_module
import di_effect_tooling.repo.policy.checks.cli.boundaries.content.text as boundary_text_module
import di_effect_tooling.repo.policy.checks.cli.boundaries.execution.boundary as boundary_execution_module
import di_effect_tooling.repo.policy.checks.cli.boundaries.execution.surface_private_access as boundary_execution_surface_private_access_module
import di_effect_tooling.repo.policy.checks.cli.boundaries.privacy.generic_slabs as boundary_generic_private_slabs_module
import di_effect_tooling.repo.policy.checks.cli.command_surfaces.entrypoint_bootstrap as command_surface_entrypoint_bootstrap_module
import di_effect_tooling.repo.policy.checks.cli.command_surfaces.tool_shells as command_surface_tool_shells_module
import di_effect_tooling.repo.policy.checks.cli.dependencies.consistency as dependency_consistency_module
import di_effect_tooling.repo.policy.checks.cli.dependencies.floor as dependency_floor_module
import di_effect_tooling.repo.policy.checks.cli.dependencies.lock_markers as dependency_lock_markers_module
import di_effect_tooling.repo.policy.checks.cli.dependencies.optional.extras as dependency_optional_extras_module
import di_effect_tooling.repo.policy.checks.cli.dependencies.optional.usage as dependency_optional_usage_module
import di_effect_tooling.repo.policy.checks.cli.governance.policy.boundaries.residue as governance_residue_boundary_module
import di_effect_tooling.repo.policy.checks.cli.governance.policy.budget.exception as governance_exception_budget_module
import di_effect_tooling.repo.policy.checks.cli.governance.policy.public_api.registry as governance_public_api_registry_module
import di_effect_tooling.repo.policy.checks.cli.interface.config as module
import di_effect_tooling.repo.policy.checks.cli.interface.framework as cli_framework_module
import di_effect_tooling.repo.policy.checks.cli.layout.pyproject.package_pyproject as layout_package_pyproject_module
import di_effect_tooling.repo.policy.checks.cli.layout.python.governed_python as layout_governed_python_module
import di_effect_tooling.repo.policy.checks.cli.layout.python.python_blank_lines as layout_python_blank_lines_module
import di_effect_tooling.repo.policy.checks.cli.paths.glob_selectors as path_glob_selectors_module
import di_effect_tooling.repo.policy.checks.cli.paths.resolution_wrappers as path_resolution_wrappers_module
import di_effect_tooling.repo.policy.checks.cli.rendering.json as quality_json_rendering_module
import di_effect_tooling.repo.policy.checks.cli.worktree.primary_branch as worktree_primary_branch_module
import di_effect_tooling.repo.policy.checks.cli.worktree.primary_mutation as worktree_primary_mutation_module
import di_effect_tooling.repo.policy.checks.cli.worktree.single_writer as worktree_single_writer_module
import di_effect_tooling.repo.policy.checks.surfaces.cli._config.policy as policy_module
import di_effect_tooling.repo.policy.checks.surfaces.cli.config as inspection_module
from tests._policy_check_cli_reporting_support import assert_failure_report
from tests._policy_check_cli_reporting_support import capture_lines
from tests._policy_check_cli_reporting_support import capture_reports
from tests._policy_check_cli_reporting_support import patch_fingerprint_cache_hit
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Test Data
# ============================================================================

COMMAND_ROOT = Path('packages/di-effect-tooling/src/di_effect_tooling/repo/commands')

# ============================================================================
# Tests
# ============================================================================


def test_missing_tokens_only_requires_shared_cli_tokens() -> None:
    text = '\n'.join(policy_module.CLI_CONFIG_REQUIRED_TOKENS)

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == [
        'one of: prepare_cli_args, prepare_callback_args, run_local_prepared_command, '
        'run_prepared_command, run_cli_mcp_server_callback, run_cli_mcp_server_entrypoint, '
        'build_check_command, build_prepared_command_entrypoint, prepare_cyclopts_callback_args'
    ]
    assert inspection_module.CLI_CONFIG_SCRIPT_PATH_GUIDANCE not in missing


def test_missing_tokens_accepts_prepared_command_entrypoint_kernel() -> None:
    text = 'app, run, main = build_prepared_command_entrypoint(app_help="demo", runner=_run)'

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_missing_tokens_requires_explicit_prepared_command_entrypoint_runner() -> None:
    text = 'app, run, main = build_prepared_command_entrypoint(app_help="demo")'

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == ['explicit runner= or runner_attr= for build_prepared_command_entrypoint']


def test_missing_tokens_accepts_prepare_callback_args_kernel() -> None:
    text = '\n'.join([*policy_module.CLI_CONFIG_REQUIRED_TOKENS, 'prepare_callback_args(locals())'])

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_missing_tokens_accepts_cyclopts_prepare_kernel() -> None:
    text = '\n'.join(policy_module.CLI_CONFIG_CYCLOPTS_REQUIRED_TOKENS)

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_missing_tokens_requires_cyclopts_config_tokens() -> None:
    text = 'prepare_cyclopts_callback_args(locals())'

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == [
        "name='--config'",
        "name='--config-section'",
        "name='--log-json'",
        'explicit_options',
    ]


def test_cli_config_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_cli_framework_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(cli_framework_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_dependency_consistency_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(dependency_consistency_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_dependency_floor_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(dependency_floor_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_dependency_lock_markers_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(dependency_lock_markers_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_dependency_optional_extras_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(dependency_optional_extras_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_dependency_optional_usage_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(dependency_optional_usage_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_command_surface_entrypoint_bootstrap_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(command_surface_entrypoint_bootstrap_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_command_surface_tool_shells_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(command_surface_tool_shells_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_path_glob_selectors_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(path_glob_selectors_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_path_resolution_wrappers_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(path_resolution_wrappers_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_artifact_root_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(artifact_root_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_artifact_backup_residue_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(artifact_backup_residue_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_boundary_execution_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(boundary_execution_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_boundary_execution_surface_private_access_module_satisfies_cyclopts_config_contract() -> (
    None
):
    text = Path(boundary_execution_surface_private_access_module.__file__).read_text(
        encoding='utf-8'
    )

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_boundary_generic_private_slabs_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(boundary_generic_private_slabs_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_boundary_require_callable_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(boundary_require_callable_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_boundary_text_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(boundary_text_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_governance_public_api_registry_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(governance_public_api_registry_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_governance_exception_budget_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(governance_exception_budget_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_governance_residue_boundary_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(governance_residue_boundary_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_layout_governed_python_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(layout_governed_python_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_layout_python_blank_lines_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(layout_python_blank_lines_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_layout_package_pyproject_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(layout_package_pyproject_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_quality_json_rendering_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(quality_json_rendering_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_worktree_primary_branch_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(worktree_primary_branch_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_worktree_primary_mutation_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(worktree_primary_mutation_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_worktree_single_writer_module_satisfies_cyclopts_config_contract() -> None:
    text = Path(worktree_single_writer_module.__file__).read_text(encoding='utf-8')

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_missing_tokens_accepts_mcp_server_callback_kernel() -> None:
    text = '\n'.join(
        [*policy_module.CLI_CONFIG_REQUIRED_TOKENS, 'run_cli_mcp_server_callback(mcp=mcp)']
    )

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_missing_tokens_accepts_build_check_command_kernel() -> None:
    text = 'app, run = build_check_command(app_help="demo", runner=_run)'

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == []


def test_missing_tokens_requires_explicit_build_check_command_runner() -> None:
    text = 'app, run = build_check_command(app_help="demo")'

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == ['explicit runner= or runner_attr= for build_check_command']


def test_missing_tokens_requires_explicit_run_prepared_command_runner() -> None:
    text = '\n'.join([*policy_module.CLI_CONFIG_REQUIRED_TOKENS, 'run_prepared_command(locals())'])

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == ['explicit runner= or runner_attr= for run_prepared_command']


def test_missing_tokens_requires_explicit_run_local_prepared_command_runner() -> None:
    text = '\n'.join(
        [*policy_module.CLI_CONFIG_REQUIRED_TOKENS, 'run_local_prepared_command(locals())']
    )

    missing = inspection_module.missing_cli_config_tokens(text)

    assert missing == ['explicit runner= for run_local_prepared_command']


def test_collect_failures_reports_missing_doc(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(inspection_module, 'CLI_CONFIG_DOC_PATH', 'docs/missing.md')
    monkeypatch.setattr(inspection_module, 'iter_cli_command_sources', lambda _root: [])

    failures = inspection_module.collect_cli_config_failures(tmp_path)

    assert any('Missing CLI config doc' in issue for issue in failures)


def test_compute_fingerprint_tracks_policy_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    policy_path = tmp_path / 'cli_config.toml'
    write_toml_mapping_text_file(policy_path, '[rules]\nentrypoint_tokens = ["a"]\n')
    monkeypatch.setenv(inspection_module.CLI_CONFIG_POLICY_ENV, str(policy_path))
    monkeypatch.setattr(inspection_module, 'iter_cli_command_sources', lambda _root: [])

    first = inspection_module.compute_cli_config_fingerprint(tmp_path)
    write_toml_mapping_text_file(policy_path, '[rules]\nentrypoint_tokens = ["a", "b"]\n')
    second = inspection_module.compute_cli_config_fingerprint(tmp_path)

    assert first is not None
    assert second is not None
    assert first != second


def test_collect_failures_accepts_bootstrap_wrapper_delegating_to_package_cli(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    wrapper = tmp_path / COMMAND_ROOT / 'checks' / 'check_demo.py'
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    wrapper.write_text(
        '\n'.join(
            [
                'from pathlib import Path',
                'from repo_path_bootstrap import bootstrap_entrypoint',
                '',
                '_SCRIPT_PATH = Path(__file__).resolve()',
                'bootstrap_entrypoint(_SCRIPT_PATH)',
                '',
                'from di_effect_tooling.repo.policy.checks.cli.demo.wiring import main',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    delegate = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'policy'
        / 'checks'
        / 'cli'
        / 'demo'
        / 'wiring.py'
    )
    delegate.parent.mkdir(parents=True, exist_ok=True)
    delegate.write_text(
        '\n'.join(
            [
                'from di_effect_tooling.cli.runtime_support.command import run_prepared_command',
                'from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION',
                'from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION',
                'from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION',
                '',
                'def _run(_args=None):',
                '    return 0',
                '',
                (
                    'def run(ctx, config_path=CONFIG_OPTION, '
                    'config_section=CONFIG_SECTION_OPTION, log_json=LOG_JSON_OPTION):'
                ),
                '    return run_prepared_command(locals(), runner=_run)',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    doc_path = tmp_path / Path(policy_module.CLI_CONFIG_DOC_PATH)
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('# doc\n', encoding='utf-8')
    monkeypatch.setattr(inspection_module, 'iter_cli_command_sources', lambda _root: [wrapper])

    failures = inspection_module.collect_cli_config_failures(tmp_path)

    assert failures == []


def test_collect_failures_accepts_bootstrap_wrapper_delegating_to_package_app(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    wrapper = tmp_path / COMMAND_ROOT / 'git' / 'demo.py'
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    wrapper.write_text(
        '\n'.join(
            [
                'from pathlib import Path',
                'from repo_path_bootstrap import bootstrap_entrypoint',
                '',
                '_SCRIPT_PATH = Path(__file__).resolve()',
                'bootstrap_entrypoint(_SCRIPT_PATH)',
                '',
                'from di_effect_tooling.cli.runtime_support.entrypoint import run_app',
                'from di_effect_tooling.repo.policy.checks.cli.demo_app import app',
                '',
                "if __name__ == '__main__':",
                '    raise SystemExit(run_app(app))',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    delegate = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'policy'
        / 'checks'
        / 'cli'
        / 'demo_app.py'
    )
    delegate.parent.mkdir(parents=True, exist_ok=True)
    delegate.write_text(
        '\n'.join(
            [
                'from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command',
                'from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION',
                'from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION',
                'from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION',
                'from di_effect_tooling.cli.runtime_support.entrypoint import typer',
                '',
                "app = typer.Typer(help='demo', add_completion=False)",
                '',
                'def _run(_args=None):',
                '    return 0',
                '',
                '@app.command()',
                'def run(config_path=CONFIG_OPTION, config_section=CONFIG_SECTION_OPTION, log_json=LOG_JSON_OPTION):',
                '    return run_local_prepared_command(locals(), runner=_run)',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    doc_path = tmp_path / Path(policy_module.CLI_CONFIG_DOC_PATH)
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('# doc\n', encoding='utf-8')
    monkeypatch.setattr(inspection_module, 'iter_cli_command_sources', lambda _root: [wrapper])

    failures = inspection_module.collect_cli_config_failures(tmp_path)

    assert failures == []


def test_collect_failures_accepts_run_app_builder_wrapper(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    wrapper = (
        tmp_path / 'packages' / 'di-effect-cli' / 'src' / 'di_effect_cli' / 'doctor' / '__main__.py'
    )
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    wrapper.write_text(
        '\n'.join(
            [
                'from di_effect_cli.doctor.runtime.app import build_app',
                'from di_effect_tooling.cli.runtime_support.entrypoint import run_app',
                '',
                'def main():',
                '    app = build_app()',
                '    return run_app(app)',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    delegate = (
        tmp_path
        / 'packages'
        / 'di-effect-cli'
        / 'src'
        / 'di_effect_cli'
        / 'doctor'
        / 'runtime'
        / 'app.py'
    )
    delegate.parent.mkdir(parents=True, exist_ok=True)
    delegate.write_text(
        '\n'.join(
            [
                'from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION',
                'from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION',
                'from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION',
                'from di_effect_tooling.cli.runtime_support.config import prepare_cli_args',
                '',
                'def build_app():',
                '    prepare_cli_args(',
                '        ctx,',
                '        config_path=CONFIG_OPTION,',
                '        config_section=CONFIG_SECTION_OPTION,',
                '        log_json=LOG_JSON_OPTION,',
                '    )',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    doc_path = tmp_path / Path(policy_module.CLI_CONFIG_DOC_PATH)
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('# doc\n', encoding='utf-8')
    monkeypatch.setattr(inspection_module, 'iter_cli_command_sources', lambda _root: [wrapper])

    failures = inspection_module.collect_cli_config_failures(tmp_path)

    assert failures == []


def test_run_emits_cache_skip(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    messages = patch_fingerprint_cache_hit(monkeypatch, module)
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module._run_cli_config_wiring_check()  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['CLI config wiring skipped: cache hit.']


def test_run_emits_failure_report_for_wiring_failures(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)
    failures = [
        (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/demo.py '
            'missing: CONFIG_OPTION, LOG_JSON_OPTION'
        )
    ]

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'collect_cli_config_failures', lambda _root: failures)
    monkeypatch.setattr(module, 'compute_cli_config_fingerprint', lambda _root: 'abc')

    exit_code = module._run_cli_config_wiring_check()  # noqa: SLF001

    assert exit_code == 1
    assert_failure_report(
        reports,
        module,
        failures,
        rows=[('Documentation', Path(policy_module.CLI_CONFIG_DOC_PATH).as_posix())],
        require_sections=True,
    )


def test_run_emits_success_when_wiring_is_clean(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'collect_cli_config_failures', lambda _root: [])
    monkeypatch.setattr(module, 'compute_cli_config_fingerprint', lambda _root: 'abc')

    exit_code = module._run_cli_config_wiring_check()  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['CLI config wiring passed.']
