"""Tests for module-executed entrypoint helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.surfaces.execution._boundary.surfaces.modules.entrypoints as module
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _canonical_issue(module_name: str, callsite: str) -> str:
    return (
        f'repo-owned module "{module_name}" is invoked via python -m callsites; use the canonical '
        f'di-effect command-plane surface instead; callsites: {callsite}'
    )


def _builder_issue(module_name: str, callsite: str) -> str:
    return (
        f'repo-owned module "{module_name}" is used as a command-builder target; use the canonical '
        f'di-effect command-plane tool id or public command surface instead; callsites: {callsite}'
    )


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_builder_target_missing_module_guard(tmp_path: Path) -> None:
    source = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/runtime.py'
    target = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/cli/control.py'

    write_text_fixture(
        source,
        'from di_effect_tooling.process.commands.argv import build_module_command\n'
        "COMMAND = build_module_command('di_effect_tooling.repo.demo.cli.control')\n",
    )
    write_text_fixture(target, 'def main() -> int:\n    return 0\n')

    issues = module.collect_module_execution_entrypoint_issues(tmp_path)

    assert issues == [
        _builder_issue(
            'di_effect_tooling.repo.demo.cli.control',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/runtime.py:2 '
            '[command builder]',
        )
    ]


def test_collect_issues_scans_all_package_src_roots(tmp_path: Path) -> None:
    source = tmp_path / 'packages/di-effect-core/src/di_effect_core/demo/runtime.py'
    target = tmp_path / 'packages/di-effect-core/src/di_effect_core/demo/cli/control.py'

    write_text_fixture(
        source,
        'from di_effect_tooling.process.commands.argv import build_module_command\n'
        "COMMAND = build_module_command('di_effect_core.demo.cli.control')\n",
    )
    write_text_fixture(target, 'def main() -> int:\n    return 0\n')

    issues = module.collect_module_execution_entrypoint_issues(tmp_path)

    assert issues == [
        _builder_issue(
            'di_effect_core.demo.cli.control',
            'packages/di-effect-core/src/di_effect_core/demo/runtime.py:2 [command builder]',
        )
    ]


def test_collect_issues_rejects_guarded_file_module_from_command_array(
    tmp_path: Path,
) -> None:
    source = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/runtime.py'
    target = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/cli/control.py'

    write_text_fixture(
        source,
        'import sys\n'
        "COMMAND = [sys.executable, '-m', 'di_effect_tooling.repo.demo.cli.control', '--check']\n",
    )
    write_text_fixture(
        target,
        "def main() -> int:\n    return 0\n\n\nif __name__ == '__main__':\n    raise SystemExit(main())\n",
    )

    assert module.collect_module_execution_entrypoint_issues(tmp_path) == [
        _canonical_issue(
            'di_effect_tooling.repo.demo.cli.control',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/runtime.py:2 '
            '[command array]',
        )
    ]


def test_collect_issues_rejects_package_main_targets_from_guidance_strings(
    tmp_path: Path,
) -> None:
    source = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/reporting.py'
    target = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/__main__.py'

    write_text_fixture(
        source,
        "TIP = 'Run `python -m di_effect_tooling.repo.demo --apply` to sync state.'\n",
    )
    write_text_fixture(target, 'print("demo")\n')

    assert module.collect_module_execution_entrypoint_issues(tmp_path) == [
        _canonical_issue(
            'di_effect_tooling.repo.demo',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/reporting.py:1 '
            '[guidance string]',
        )
    ]


def test_collect_issues_ignores_placeholder_guidance_module_fragments(
    tmp_path: Path,
) -> None:
    source = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/reporting.py'
    target = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/__init__.py'

    write_text_fixture(
        source,
        "TIP = 'Run `python -m di_effect_tooling.repo.demo.<name>` to execute one subcommand.'\n",
    )
    write_text_fixture(target, '"""Demo package."""\n')

    assert module.collect_module_execution_entrypoint_issues(tmp_path) == []


def test_collect_issues_flags_missing_guard_from_justfile_surface(tmp_path: Path) -> None:
    justfile = tmp_path / 'justfile'
    target = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/cli/control.py'

    write_text_fixture(
        justfile,
        'setup-git:\n    python -m di_effect_tooling.repo.demo.cli.control --check\n',
    )
    write_text_fixture(target, 'def main() -> int:\n    return 0\n')

    issues = module.collect_module_execution_entrypoint_issues(tmp_path)

    assert issues == [
        _canonical_issue(
            'di_effect_tooling.repo.demo.cli.control',
            'justfile:2 [justfile]',
        )
    ]


def test_collect_issues_flags_missing_guard_from_tooling_toml_surface(
    tmp_path: Path,
) -> None:
    source = tmp_path / '.config/tooling/repo/demo.toml'
    target = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/cli/control.py'

    write_text_fixture(
        source,
        '[commands]\nrun = "python -m di_effect_tooling.repo.demo.cli.control --check"\n',
    )
    write_text_fixture(target, 'def main() -> int:\n    return 0\n')

    issues = module.collect_module_execution_entrypoint_issues(tmp_path)

    assert issues == [
        _canonical_issue(
            'di_effect_tooling.repo.demo.cli.control',
            '.config/tooling/repo/demo.toml:2 [tooling toml]',
        )
    ]


def test_collect_issues_flags_missing_guard_from_pkgdata_toml_surface(
    tmp_path: Path,
) -> None:
    source = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/demo/runtime.toml'
    target = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/cli/control.py'

    write_text_fixture(
        source,
        'command = "`python -m di_effect_tooling.repo.demo.cli.control --check`"\n',
    )
    write_text_fixture(target, 'def main() -> int:\n    return 0\n')

    issues = module.collect_module_execution_entrypoint_issues(tmp_path)

    assert issues == [
        _canonical_issue(
            'di_effect_tooling.repo.demo.cli.control',
            'packages/di-effect-tooling/src/di_effect_tooling/pkgdata/demo/runtime.toml:1 '
            '[pkgdata toml]',
        )
    ]


def test_collect_issues_flags_package_without_main_from_run_configuration_surface(
    tmp_path: Path,
) -> None:
    source = tmp_path / '.config/ide/pycharm/runConfigurations/run_demo.xml'
    target = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/__init__.py'

    write_text_fixture(
        source,
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<component name="ProjectRunConfigurationManager">\n'
        '  <configuration name="demo" type="PythonConfigurationType" factoryName="Python">\n'
        '    <option name="SCRIPT_NAME" value="di_effect_tooling.repo.demo" />\n'
        '    <option name="MODULE_MODE" value="true" />\n'
        '  </configuration>\n'
        '</component>\n',
    )
    write_text_fixture(target, '"""Demo package."""\n')

    issues = module.collect_module_execution_entrypoint_issues(tmp_path)

    assert issues == [
        _canonical_issue(
            'di_effect_tooling.repo.demo',
            '.config/ide/pycharm/runConfigurations/run_demo.xml:4 [run configuration]',
        )
    ]


def test_collect_issues_ignores_wrapper_and_external_modules(tmp_path: Path) -> None:
    source = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/runtime.py'

    write_text_fixture(
        source,
        'from di_effect_tooling.process.commands.argv import build_module_command\n'
        "WRAPPER = build_module_command('di_effect_tooling.repo.commands.maintenance.demo')\n"
        "EXTERNAL = build_module_command('pytest')\n",
    )

    assert module.collect_module_execution_entrypoint_issues(tmp_path) == [
        _builder_issue(
            'di_effect_tooling.repo.commands.maintenance.demo',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/demo/runtime.py:2 '
            '[command builder]',
        )
    ]


def test_collect_issues_rejects_wrapper_modules_but_ignores_external_modules_in_operational_surfaces(
    tmp_path: Path,
) -> None:
    justfile = tmp_path / 'justfile'
    tooling = tmp_path / '.config/tooling/repo/demo.toml'
    run_config = tmp_path / '.config/ide/pycharm/runConfigurations/run_demo.xml'

    write_text_fixture(
        justfile, 'demo:\n    python -m di_effect_tooling.repo.commands.maintenance.demo\n'
    )
    write_text_fixture(tooling, 'command = "python -m pytest -q"\n')
    write_text_fixture(
        run_config,
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<component name="ProjectRunConfigurationManager">\n'
        '  <configuration name="ruff" type="PythonConfigurationType" factoryName="Python">\n'
        '    <option name="SCRIPT_NAME" value="ruff" />\n'
        '    <option name="MODULE_MODE" value="true" />\n'
        '  </configuration>\n'
        '</component>\n',
    )

    assert module.collect_module_execution_entrypoint_issues(tmp_path) == [
        _canonical_issue(
            'di_effect_tooling.repo.commands.maintenance.demo',
            'justfile:2 [justfile]',
        )
    ]
