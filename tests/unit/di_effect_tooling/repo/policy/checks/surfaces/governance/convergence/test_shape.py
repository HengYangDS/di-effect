"""Tests for convergence-shape inspection."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Sequence
from typing import Tuple

import di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape as module
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _write_specs(root: Path, specs: Sequence[Tuple[str, str]]) -> None:
    """Write repository-relative fixture files."""
    for rel, text in specs:
        write_text_fixture(root / rel, text)


def _write_generated_docstring_fixtures(root: Path) -> None:
    """Write generated-docstring shape fixtures."""
    _write_specs(
        root,
        (
            (
                'pkg/generated_docstring.py',
                '\n'.join(
                    [
                        'def demo(root):',
                        '    """Demo.',
                        '',
                        '    Args:',
                        '        root (Path): ' + 'Value for ' + '`root`.',
                        '',
                        '    Returns:',
                        '        str: ' + 'Computed ' + 'result.',
                        '    """',
                        '    return ""',
                    ]
                )
                + '\n',
            ),
            (
                'pkg/generated_attribute_docstring.py',
                '\n'.join(
                    [
                        'class Demo:',
                        '    """Generated attribute docs.',
                        '',
                        '    ' + 'Attributes:',
                        '        name (str): ' + 'Stored ' + 'name.',
                        '    """',
                        '    name: str',
                    ]
                )
                + '\n',
            ),
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_collect_convergence_shape_snapshot_detects_structural_boilerplate(
    tmp_path: Path,
) -> None:
    """The shape scanner exposes boilerplate families that line-volume cannot name."""
    write_text_fixture(
        tmp_path / 'pkg' / 'manual.py',
        '\n'.join(
            [
                'class Manual:',
                '    def __init__(self, alpha, beta, gamma):',
                '        self.alpha = alpha',
                '        self.beta = beta',
                '        self.gamma = tuple(gamma)',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'args.py',
        'from types import SimpleNamespace\n\ndef _parse_args(argv):\n    return SimpleNamespace(argv=argv)\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'records.py',
        'from typing import NamedTuple\n\nclass Result(NamedTuple):\n    value: str\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'exports.py',
        "# Exports\n\n__all__ = ['run']\n\ndef run():\n    return None\n",
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'cache_copy.py',
        '\n'.join(
            [
                'from di_effect_tooling.cli.runtime_support.cache import load_cache_entries',
                'from di_effect_tooling.cli.runtime_support.cache import resolve_cache_enabled',
                'from di_effect_tooling.cli.runtime_support.cache import resolve_cache_path',
                'from di_effect_tooling.cli.runtime_support.cache import save_cache_entries',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'cache_option_copy.py',
        'CACHE_PATH = typer.Option(None, "--cache-path")\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'scoped_batch_cache_copy.py',
        'from di_effect_tooling.workflow.caching.scoped_batch_cache import run_cached_batches\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'preflight_binding_copy.py',
        '\n'.join(
            [
                'from pathlib import Path',
                'from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.model import PreflightCacheBindingSpec',
                '',
                'BINDING = PreflightCacheBindingSpec("CACHE", "CACHE_PATH", Path("cache.json"), 1)',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'evidence_option_copy.py',
        'EVIDENCE = typer.Option(None, "--evidence-dir")\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'env_file_option_copy.py',
        'ENV_FILE = typer.Option(None, "--env-file")\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'parse_int_copy.py',
        'from di_effect_tooling.cli.runtime_support.parsing.arguments import parse_integer_option_values\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'changed_scope_copy.py',
        'from di_effect_tooling.cli.runtime_support.parsing.arguments import parse_changed_scope_cli_args\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'no_arg_lifecycle_handle_copy.py',
        'from di_effect_tooling.cli.reporting.checks.command_lifecycle import handle_no_arg_check_cli\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'fingerprint_result_copy.py',
        'from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_issue_check_result\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'fingerprint_cache_copy.py',
        'from di_effect_tooling.cli.runtime_support.cache import resolve_fingerprint_cache_state\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'scoped_issue_cli_copy.py',
        'from di_effect_tooling.cli.reporting.checks.result.issues import emit_scoped_issue_check_result\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'scoped_issue_result_copy.py',
        '\n'.join(
            [
                'class LocalCheckResult:',
                '    scope_paths: tuple',
                '    issues: tuple',
                '    scope_notice: str',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'status_check_cli_copy.py',
        'from di_effect_tooling.cli.reporting.checks.result.status import emit_status_check_result\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'direct_issue_check_copy.py',
        'def run(subject):\n    return IssueCheck("Demo", collect_issues=lambda _: ()).evaluate(subject)\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'typer_argv_copy.py',
        '\n'.join(
            [
                'import sys',
                '',
                'def main(argv=None):',
                '    if argv is not None:',
                '        sys.argv = [sys.argv[0], *list(argv)]',
                '    return app()',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'typer_main_wrapper.py',
        '\n'.join(
            [
                'def main(argv=None):',
                '    """CLI entrypoint."""',
                '    return typer_app_main(app)(argv)',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'issue_main_wrapper.py',
        '\n'.join(
            [
                'def main(argv=None):',
                '    """CLI entrypoint."""',
                '    return CLI_CHECK.run(argv=argv)',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'issue_check_facade.py',
        'CLI_CHECK = RootIssueCheck("Demo", collect_issues=lambda root: [])\nmain = CLI_CHECK\n',
    )
    _write_specs(
        tmp_path,
        (
            (
                'packages/di-effect-tooling/src/di_effect_tooling/tests/cli/option_copy.py',
                'PYTEST_ARGS = typer.Option(None, "--pytest-args", help="pytest args")\n',
            ),
            (
                'packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/cli/copy.py',
                '\n'.join(
                    [
                        'import typer',
                        'EXPECTED = typer.Option(',
                        '    None,',
                        '    "--expected-primary-branch",',
                        '    help="Override the expected primary integration branch (default: dev).",',
                        ')',
                    ]
                )
                + '\n',
            ),
            (
                'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/copy.py',
                'REPORT = typer.Option("report.json", "--report-path")\n',
            ),
            (
                'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout/changed_scope_option_copy.py',
                'CHANGED = typer.Option(False, "--changed-only", help="Check changed files")\n',
            ),
            (
                'packages/di-effect-tooling/src/di_effect_tooling/tests/cli/main_copy.py',
                'def main():\n    """CLI entrypoint."""\n    return run_app(app)\n',
            ),
            (
                'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/direct_report.py',
                'from di_effect_tooling.cli.reporting.output import emit_report\n'
                'def main():\n'
                '    emit_report("failed", level="error")\n',
            ),
        ),
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'direct_container_plan.py',
        'def main(argv=None):\n    return run_container_plan(_PLAN, argv, command_name="demo")\n',
    )
    write_text_fixture(
        tmp_path
        / 'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog/slices/copy.py',
        'from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import build_required_command_plane_tool_command\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'command_required_lookup.py',
        '\n'.join(
            [
                'from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import build_command_plane_tool_command',
                '',
                'def build():',
                '    command = build_command_plane_tool_command("demo")',
                '    if command is None:',
                '        raise RuntimeError("tool is not registered on the command plane: demo")',
                '    return command',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'artifact_sync_copy.py',
        'from di_effect_stdlib.io.text import read_text_optional\n'
        'from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path\n'
        'def sync(path, expected):\n'
        '    if read_text_optional(path, encoding="utf-8") != expected:\n'
        '        emit_line("Artifact is out of date.")\n'
        '        write_text_path(path, expected, encoding="utf-8")\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'shape_normalizer_copy.py',
        'def _object_mapping(raw):\n    return {} if raw is None else dict(raw)\n',
    )
    _write_generated_docstring_fixtures(tmp_path)
    _write_specs(
        tmp_path,
        (
            (
                'pkg/structured_docstring.py',
                'def demo(root):\n'
                '    """Resolve demo path.\n\n'
                '    Args:\n'
                '        root: repository root.\n\n'
                '    Returns:\n'
                '        resolved path.\n'
                '    """\n'
                '    return root\n',
            ),
            (
                'pkg/wrappers.py',
                'import os\n'
                'from . import runtime as runtime_module\n'
                'from .policy import load_policy\n'
                'def _load():\n'
                '    return load_policy()\n'
                'def _run(args):\n'
                '    """Forward without adding behavior."""\n'
                '    return runtime_module.execute(args)\n'
                'def _env(key, default=None):\n'
                '    return os.environ.get(key, default)\n'
                'def _literal_format(title):\n'
                '    return "{}".format(title)\n',
            ),
            (
                'pkg/explicit_script_path.py',
                'from pathlib import Path\n'
                'from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command\n'
                'def command():\n'
                '    return run_local_prepared_command(locals(), runner=run, script_path=Path(__file__))\n',
            ),
            (
                'pkg/explicit_bootstrap.py',
                'from pathlib import Path\n'
                'from di_effect_tooling.repo.runtime.entrypoints.bootstrap import bootstrap_repo_paths\n'
                'ROOT = bootstrap_repo_paths(Path(__file__))\n',
            ),
            (
                'pkg/lazy_policy_annotation.py',
                "_LAZY_POLICY_ATTRIBUTE_NAMES = ('VALUE',)\nVALUE: str\n",
            ),
        ),
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'attrs_owned.py',
        '\n'.join(
            [
                'from di_effect_compat.runtime.attrs import frozen',
                '',
                '@frozen',
                'class Owned:',
                '    value: str',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        tmp_path / 'packages/demo/__init__.py',
        '\n'.join(
            [
                '"""Demo package boundary.',
                '',
                'Responsibility: declare this package namespace.',
                'Usage: import concrete child modules directly when behavior is needed.',
                'Boundary: package marker only; no forwarding imports or executable behavior.',
                '"""',
            ]
        )
        + '\n',
    )

    snapshot = module.collect_convergence_shape_snapshot(tmp_path, scan_roots=('pkg', 'packages'))

    assert snapshot.scanned_files == 43
    assert len(snapshot.manual_data_inits) == 1
    assert len(snapshot.simple_namespace_files) == 1
    assert len(snapshot.namedtuple_classes) == 1
    assert len(snapshot.local_parse_args) == 1
    assert len(snapshot.cache_protocol_copies) == 1
    assert snapshot.scoped_batch_cache_lifecycle_copies == ('pkg/scoped_batch_cache_copy.py',)
    assert snapshot.manual_preflight_cache_binding_copies == ('pkg/preflight_binding_copy.py',)
    assert snapshot.cache_cli_option_copies == ('pkg/cache_option_copy.py',)
    assert snapshot.evidence_cli_option_copies == ('pkg/evidence_option_copy.py',)
    assert snapshot.env_file_cli_contract_copies == ('pkg/env_file_option_copy.py',)
    assert len(snapshot.export_noise_files) == 1
    expected_findings = {
        'verbose_package_boundary_inits': ('packages/demo/__init__.py',),
        'compact_integer_parser_copies': ('pkg/parse_int_copy.py',),
        'changed_scope_lifecycle_copies': ('pkg/changed_scope_copy.py',),
        'direct_no_arg_lifecycle_handle_copies': ('pkg/no_arg_lifecycle_handle_copy.py',),
        'fingerprint_issue_result_copies': ('pkg/fingerprint_result_copy.py',),
        'fingerprint_cache_lifecycle_copies': ('pkg/fingerprint_cache_copy.py',),
        'scoped_issue_result_cli_copies': ('pkg/scoped_issue_cli_copy.py',),
        'local_scoped_issue_result_copies': ('pkg/scoped_issue_result_copy.py',),
        'status_check_result_cli_copies': ('pkg/status_check_cli_copy.py',),
        'direct_issue_check_evaluation_copies': ('pkg/direct_issue_check_copy.py',),
        'typer_argv_projection_copies': ('pkg/typer_argv_copy.py',),
        'typer_main_wrapper_copies': ('pkg/typer_main_wrapper.py',),
        'typer_run_app_main_wrapper_copies': (
            'packages/di-effect-tooling/src/di_effect_tooling/tests/cli/main_copy.py',
        ),
        'declared_issue_main_wrapper_copies': ('pkg/issue_main_wrapper.py',),
        'declared_issue_check_facade_copies': ('pkg/issue_check_facade.py',),
        'test_run_option_declaration_copies': (
            'packages/di-effect-tooling/src/di_effect_tooling/tests/cli/option_copy.py',
        ),
        'task_lifecycle_cli_contract_copies': (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/cli/copy.py',
        ),
        'temporal_runtime_cli_contract_copies': (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/copy.py',
        ),
        'changed_scope_cli_contract_copies': (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout/changed_scope_option_copy.py',
        ),
        'test_run_app_main_wrapper_copies': (
            'packages/di-effect-tooling/src/di_effect_tooling/tests/cli/main_copy.py',
        ),
        'direct_container_plan_calls': ('pkg/direct_container_plan.py',),
        'policy_catalog_command_builder_copies': (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog/slices/copy.py',
        ),
        'command_plane_required_lookup_copies': ('pkg/command_required_lookup.py',),
        'artifact_sync_lifecycle_copies': ('pkg/artifact_sync_copy.py',),
        'local_shape_normalizer_copies': ('pkg/shape_normalizer_copy.py',),
        'lazy_policy_attribute_annotation_copies': ('pkg/lazy_policy_annotation.py',),
        'generated_docstring_boilerplate_copies': (
            'pkg/generated_attribute_docstring.py',
            'pkg/generated_docstring.py',
        ),
        'structured_docstring_section_copies': ('pkg/structured_docstring.py',),
        'explicit_entrypoint_script_path_copies': ('pkg/explicit_script_path.py',),
        'explicit_bootstrap_repo_path_copies': ('pkg/explicit_bootstrap.py',),
        'direct_check_report_emission_copies': (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/direct_report.py',
        ),
    }
    for field, expected in expected_findings.items():
        assert getattr(snapshot, field) == expected
    assert set(snapshot.private_passthrough_functions) == {
        'pkg/wrappers.py:4: _load->.policy.load_policy',
        'pkg/wrappers.py:6: _run->.runtime.execute',
        'pkg/wrappers.py:9: _env->os.environ.get',
    }
    assert module.convergence_shape_issues(snapshot) == []


def test_convergence_shape_strict_budget_reports_findings(tmp_path: Path) -> None:
    """Strict mode turns advisory shape debt into a hard issue list."""
    write_text_fixture(
        tmp_path / 'pkg' / 'manual.py',
        '\n'.join(
            [
                'class Manual:',
                '    def __init__(self, alpha, beta, gamma):',
                '        self.alpha = alpha',
                '        self.beta = beta',
                '        self.gamma = gamma',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'local.py',
        '\n'.join(
            [
                'def _outer(root, args):',
                '    _inner(root, args)',
                '',
                'def _inner(root, args):',
                '    return None',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'parse_int_copy.py',
        'from di_effect_tooling.cli.runtime_support.parsing.arguments import parse_integer_option_values\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'cache_option_copy.py',
        'CACHE = typer.Option(None, "--cache/--no-cache")\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'scoped_batch_cache_copy.py',
        'from di_effect_tooling.workflow.caching.scoped_batch_cache import update_batch_cache_entries\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'preflight_binding_copy.py',
        '\n'.join(
            [
                'from pathlib import Path',
                'from di_effect_tooling.repo.policy.runtime.preflight.cache_hits.model import PreflightCacheBindingSpec',
                '',
                'BINDING = PreflightCacheBindingSpec("CACHE", "CACHE_PATH", Path("cache.json"), 1)',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'evidence_option_copy.py',
        'EVIDENCE = typer.Option(None, "--evidence-tag")\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'env_file_option_copy.py',
        'ENV_FILE = typer.Option(False, "--no-env-file")\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'changed_scope_copy.py',
        'from di_effect_tooling.cli.runtime_support.parsing.arguments import parse_changed_scope_cli_args\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'no_arg_lifecycle_handle_copy.py',
        'from di_effect_tooling.cli.reporting.checks.command_lifecycle import handle_no_arg_check_cli\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'fingerprint_result_copy.py',
        'from di_effect_tooling.cli.reporting.checks.result.cache import run_fingerprint_issue_check_result\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'fingerprint_cache_copy.py',
        'from di_effect_tooling.cli.runtime_support.cache import save_cache_fingerprint\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'scoped_issue_cli_copy.py',
        'from di_effect_tooling.cli.reporting.checks.result.issues import emit_scoped_issue_check_result\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'scoped_issue_result_copy.py',
        '\n'.join(
            [
                'class LocalCheckResult:',
                '    scope_paths: tuple',
                '    issues: tuple',
                '    scope_notice: str',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'status_check_cli_copy.py',
        'from di_effect_tooling.cli.reporting.checks.result.status import emit_status_check_result\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'direct_issue_check_copy.py',
        'def run(subject):\n    return IssueCheck("Demo", collect_issues=lambda _: ()).evaluate(subject)\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'typer_argv_copy.py',
        '\n'.join(
            [
                'import sys',
                '',
                'def main(argv=None):',
                '    if argv is not None:',
                '        sys.argv = [sys.argv[0], *list(argv)]',
                '    return app()',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'typer_main_wrapper.py',
        '\n'.join(
            [
                'def main(argv=None):',
                '    if argv is None:',
                '        return run_app(app)',
                '    return run_typer_app(app, argv)',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'issue_main_wrapper.py',
        'def main(argv=None):\n    return CLI_CHECK.run(argv=argv)\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'issue_check_facade.py',
        'CLI_CHECK = ScopedIssueCheck(title="Demo", collect_result=lambda root: None)\nmain = CLI_CHECK\n',
    )
    _write_specs(
        tmp_path,
        (
            (
                'packages/di-effect-tooling/src/di_effect_tooling/tests/cli/option_copy.py',
                'PYTEST_ARGS = typer.Option(None, "--pytest-args", help="pytest args")\n',
            ),
            (
                'packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/cli/copy.py',
                'EXPECTED = typer.Option(None, "--expected-primary-branch", help="Override the expected primary integration branch (default: dev).")\n',
            ),
            (
                'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/copy.py',
                'REPORT = typer.Option("report.json", "--report-path")\n',
            ),
            (
                'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout/changed_scope_option_copy.py',
                'BASE = typer.Option(None, "--base", help="Git base ref")\n',
            ),
            (
                'packages/di-effect-tooling/src/di_effect_tooling/tests/cli/main_copy.py',
                'def main():\n    return run_app(app)\n',
            ),
            (
                'packages/di-effect-tooling/src/di_effect_tooling/docs/governance/direct_report.py',
                'from di_effect_tooling.cli.reporting.output import emit_report\n'
                'def run():\n'
                '    emit_report("failed", level="error")\n',
            ),
        ),
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'direct_container_plan.py',
        'def main(argv=None):\n    return run_container_plan(_PLAN, argv, command_name="demo")\n',
    )
    write_text_fixture(
        tmp_path
        / 'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog/step_builder/copy.py',
        'from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import build_command_plane_module_command\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'command_required_lookup.py',
        '\n'.join(
            [
                'from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import build_command_plane_tool_command',
                '',
                'def build():',
                '    command = build_command_plane_tool_command("demo")',
                '    if command is None:',
                '        raise RuntimeError("tool is not registered on the command plane: demo")',
                '    return command',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'artifact_sync_copy.py',
        '\n'.join(
            [
                'from di_effect_stdlib.io.text import read_text',
                'from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path',
                '',
                'def sync(path, expected):',
                '    if read_text(path, encoding="utf-8") != expected:',
                '        emit_line("Artifact is up to date.")',
                '    write_text_path(path, expected, encoding="utf-8")',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        tmp_path / 'pkg' / 'shape_normalizer_copy.py',
        'def _optional_text(raw):\n    return str(raw or "").strip() or None\n',
    )
    _write_generated_docstring_fixtures(tmp_path)
    write_text_fixture(
        tmp_path / 'pkg' / 'structured_docstring.py',
        'def demo(root):\n    """Demo.\n\n    Args:\n        root: repository root.\n    """\n    return root\n',
    )
    write_text_fixture(
        tmp_path / 'packages/demo/__init__.py',
        '\n'.join(
            [
                '"""Demo package boundary.',
                '',
                'Responsibility: declare this package namespace.',
                'Usage: import concrete child modules directly when behavior is needed.',
                'Boundary: package marker only; no forwarding imports or executable behavior.',
                '"""',
            ]
        )
        + '\n',
    )
    snapshot = module.collect_convergence_shape_snapshot(tmp_path, scan_roots=('pkg', 'packages'))

    issues = module.convergence_shape_issues(
        snapshot,
        budget=module.ConvergenceShapeBudget(strict=True),
    )

    assert issues[0] == 'manual_data_inits:1: exceeds max 0'
    assert 'use di_effect_compat.runtime.attrs' in issues[1]
    assert 'private_passthrough_functions:1: exceeds max 0' in issues
    assert 'pkg/local.py:1: _outer->_inner' in issues
    expected_issue_fields = {
        'verbose_package_boundary_inits': ('packages/demo/__init__.py',),
        'cache_cli_option_copies': ('pkg/cache_option_copy.py',),
        'scoped_batch_cache_lifecycle_copies': ('pkg/scoped_batch_cache_copy.py',),
        'manual_preflight_cache_binding_copies': ('pkg/preflight_binding_copy.py',),
        'evidence_cli_option_copies': ('pkg/evidence_option_copy.py',),
        'env_file_cli_contract_copies': ('pkg/env_file_option_copy.py',),
        'compact_integer_parser_copies': ('pkg/parse_int_copy.py',),
        'changed_scope_lifecycle_copies': ('pkg/changed_scope_copy.py',),
        'direct_no_arg_lifecycle_handle_copies': ('pkg/no_arg_lifecycle_handle_copy.py',),
        'fingerprint_issue_result_copies': ('pkg/fingerprint_result_copy.py',),
        'fingerprint_cache_lifecycle_copies': ('pkg/fingerprint_cache_copy.py',),
        'scoped_issue_result_cli_copies': ('pkg/scoped_issue_cli_copy.py',),
        'local_scoped_issue_result_copies': ('pkg/scoped_issue_result_copy.py',),
        'status_check_result_cli_copies': ('pkg/status_check_cli_copy.py',),
        'direct_issue_check_evaluation_copies': ('pkg/direct_issue_check_copy.py',),
        'typer_argv_projection_copies': ('pkg/typer_argv_copy.py',),
        'typer_main_wrapper_copies': ('pkg/typer_main_wrapper.py',),
        'typer_run_app_main_wrapper_copies': (
            'packages/di-effect-tooling/src/di_effect_tooling/tests/cli/main_copy.py',
        ),
        'declared_issue_main_wrapper_copies': ('pkg/issue_main_wrapper.py',),
        'declared_issue_check_facade_copies': ('pkg/issue_check_facade.py',),
        'test_run_option_declaration_copies': (
            'packages/di-effect-tooling/src/di_effect_tooling/tests/cli/option_copy.py',
        ),
        'task_lifecycle_cli_contract_copies': (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/cli/copy.py',
        ),
        'temporal_runtime_cli_contract_copies': (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/copy.py',
        ),
        'changed_scope_cli_contract_copies': (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout/changed_scope_option_copy.py',
        ),
        'test_run_app_main_wrapper_copies': (
            'packages/di-effect-tooling/src/di_effect_tooling/tests/cli/main_copy.py',
        ),
        'direct_container_plan_calls': ('pkg/direct_container_plan.py',),
        'policy_catalog_command_builder_copies': (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog/step_builder/copy.py',
        ),
        'command_plane_required_lookup_copies': ('pkg/command_required_lookup.py',),
        'artifact_sync_lifecycle_copies': ('pkg/artifact_sync_copy.py',),
        'local_shape_normalizer_copies': ('pkg/shape_normalizer_copy.py',),
        'generated_docstring_boilerplate_copies': (
            'pkg/generated_attribute_docstring.py',
            'pkg/generated_docstring.py',
        ),
        'structured_docstring_section_copies': ('pkg/structured_docstring.py',),
        'direct_check_report_emission_copies': (
            'packages/di-effect-tooling/src/di_effect_tooling/docs/governance/direct_report.py',
        ),
    }
    for field, paths in expected_issue_fields.items():
        assert f'{field}:{len(paths)}: exceeds max 0' in issues
        for path in paths:
            assert path in issues


def test_changed_scope_lifecycle_status_owner_is_canonical(tmp_path: Path) -> None:
    """The shared status-returning report owner may compose error plus usage emission."""
    write_text_fixture(
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'cli'
        / 'reporting'
        / 'checks'
        / 'status.py',
        '\n'.join(
            [
                'from di_effect_tooling.cli.reporting.checks.report import emit_check_error',
                'from di_effect_tooling.cli.reporting.checks.report import emit_check_usage',
                '',
                'def emit_status():',
                '    emit_check_error("demo", reason="bad")',
                '    emit_check_usage("demo", usage="demo")',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'cli'
        / 'reporting'
        / 'checks'
        / 'command_lifecycle.py',
        '\n'.join(
            [
                'from di_effect_tooling.cli.reporting.checks.report import emit_check_error',
                'from di_effect_tooling.cli.reporting.checks.report import emit_check_usage',
                'from di_effect_tooling.cli.runtime_support.parsing.arguments import parse_changed_scope_cli_args',
                '',
                'def run_changed_scope_check_cli(tokens):',
                '    parsed = parse_changed_scope_cli_args(tokens)',
                '    if parsed.error:',
                '        emit_check_error("demo", reason=str(parsed.error))',
                '        emit_check_usage("demo", usage="demo")',
            ]
        )
        + '\n',
    )

    snapshot = module.collect_convergence_shape_snapshot(tmp_path, scan_roots=('packages',))

    assert snapshot.changed_scope_lifecycle_copies == ()


def test_convergence_shape_fingerprint_tracks_scan_sources(tmp_path: Path) -> None:
    target = tmp_path / 'packages/demo/src/demo/module.py'
    write_text_fixture(target, 'VALUE = 1\n')

    first = module.compute_convergence_shape_fingerprint(
        tmp_path,
        scan_roots=('packages',),
    )
    write_text_fixture(target, 'VALUE = 2\n')
    second = module.compute_convergence_shape_fingerprint(
        tmp_path,
        scan_roots=('packages',),
    )

    assert first
    assert second
    assert first != second
