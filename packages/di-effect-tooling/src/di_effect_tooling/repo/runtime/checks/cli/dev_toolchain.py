"""Dev toolchain runtime check.

Responsibility: validate and optionally repair the baseline Python dev toolchain for the active interpreter.
Usage: invoke via the registered dev-toolchain check; repair drift through the canonical
host-env command plane when an explicit interpreter path is required.
Boundary: inspects interpreter readiness and optional repair commands only; it does not edit repo files.
"""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

import importlib
import importlib.util
import sys
from functools import partial
from pathlib import Path
from collections.abc import Sequence
from di_effect_tooling.cli.reporting.checks.command_lifecycle import parse_flag_check_args
from di_effect_tooling.cli.reporting.checks.report import emit_check_failure_report
from di_effect_tooling.cli.reporting.checks.report import emit_check_notice
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.reporting.checks.command_lifecycle import parsed_check_main
from di_effect_tooling.docs.runtime.mdformat import ensure_mdformat_runtime
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.repo.host_env.runtime.interpreter import query_env_python_path
from di_effect_tooling.repo.host_env.contract import load_host_env_contract
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.process.commands.results.access import command_stderr

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Dev toolchain runtime'
_USAGE = build_command_plane_tool_text('repo.check.runtime.dev-toolchain', '[--repair]')
_DESCRIPTION = 'Validate and optionally repair the baseline Python dev toolchain.'
_HOST_ENV_APPLY_COMMAND = build_command_plane_tool_text('env.apply')
_HOST_ENV_PYTHON_ENSURE_COMMAND = build_command_plane_tool_text('env.python', '--ensure')
DEV_REQUIREMENTS_LOCK = Path('.config/requirements/requirements-dev.lock')
DEV_REQUIREMENTS_TXT = Path('.config/requirements/requirements-dev.txt')
_EXTERNALLY_MANAGED_MARKERS = ('externally-managed-environment', 'externally managed')
_PYDOCLINT_COMPAT_LABEL = 'pydoclint command-plane compatibility'
REQUIRED_MODULES: tuple[tuple[str, str], ...] = (
    ('pytest', 'pytest'),
    ('mypy', 'mypy'),
)
VERSIONED_REQUIRED_MODULES: tuple[tuple[str, str, tuple[int, int]], ...] = (
    ('ruff', 'ruff', (3, 7)),
    ('build', 'build', (3, 9)),
    ('pre_commit', 'pre_commit', (3, 10)),
)
RUNTIME_IMPORT_PROBES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        _PYDOCLINT_COMPAT_LABEL,
        ('pydoclint.utils.doc', 'di_effect_tooling.python.cli.pydoclint'),
    ),
)
MDFORMAT_MIN_PYTHON = (3, 9)

# ============================================================================
# Private Helpers
# ============================================================================


def _module_available(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def _check_mdformat_runtime(root: Path) -> str | None:
    if not _python_at_least(MDFORMAT_MIN_PYTHON):
        return None
    try:
        ensure_mdformat_runtime(
            root,
            probe_path=root / 'docs' / '_toolchain_probe.md',
            content='# Toolchain Probe\n',
        )
    except Exception as exc:  # pragma: no cover - defensive path  # noqa: BLE001
        return f'mdformat runtime unavailable: {exc}'
    return None


def _prepare_runtime_import_probe(label: str) -> str | None:
    if label != _PYDOCLINT_COMPAT_LABEL:
        return None
    try:
        from di_effect_tooling.python.docstring_parser.runtime import (
            install_docstring_parser_runtime_adapter,
        )

        install_docstring_parser_runtime_adapter()
    except Exception as exc:  # noqa: BLE001
        return f'import failed for {label}: compatibility adapter: {exc}'
    return None


def _runtime_import_issue(label: str, module_names: Sequence[str]) -> str | None:
    prepare_issue = _prepare_runtime_import_probe(label)
    if prepare_issue:
        return prepare_issue
    for module_name in module_names:
        try:
            importlib.import_module(module_name)
        except Exception as exc:  # noqa: BLE001
            return f'import failed for {label}: {module_name}: {exc}'
    return None


def _active_python_version() -> tuple[int, int]:
    """Return the active interpreter major/minor version."""
    return sys.version_info[:2]


def _python_at_least(minimum: tuple[int, int]) -> bool:
    """Return whether the active interpreter satisfies a minimum major/minor version."""
    return _active_python_version() >= minimum


def _required_modules_for_version(version: tuple[int, int]) -> tuple[tuple[str, str], ...]:
    """Return required dev-toolchain modules for one interpreter version."""
    modules = list(REQUIRED_MODULES)
    for label, module_name, minimum in VERSIONED_REQUIRED_MODULES:
        if version >= minimum:
            modules.append((label, module_name))
    return tuple(modules)


def _collect_issues(root: Path) -> list[str]:
    issues: list[str] = []
    for label, module_name in _required_modules_for_version(_active_python_version()):
        if _module_available(module_name):
            continue
        issues.append(f'missing module for {label}: {module_name}')
    for label, module_names in RUNTIME_IMPORT_PROBES:
        issue = _runtime_import_issue(label, module_names)
        if issue:
            issues.append(issue)
    mdformat_issue = _check_mdformat_runtime(root)
    if mdformat_issue:
        issues.append(mdformat_issue)
    return issues


def _resolve_requirements_source(root: Path) -> Path:
    lock_path = root / DEV_REQUIREMENTS_LOCK
    if lock_path.is_file():
        return lock_path
    txt_path = root / DEV_REQUIREMENTS_TXT
    if txt_path.is_file():
        return txt_path
    message = f'missing canonical requirements source: {DEV_REQUIREMENTS_LOCK.as_posix()} or {DEV_REQUIREMENTS_TXT.as_posix()}'
    raise FileNotFoundError(message)


def _build_repair_command(root: Path) -> Sequence[str]:
    requirements_path = _resolve_requirements_source(root)
    return [
        sys.executable,
        '-m',
        'pip',
        'install',
        '-r',
        requirements_path.relative_to(root).as_posix(),
    ]


def _render_rows(issues: Sequence[str]) -> list[tuple[str, object]]:
    return [
        ('Python', sys.version.split()[0]),
        ('Interpreter', sys.executable),
        ('Broken entries', len(issues)),
    ]


def _render_repair_failure(issue: str, result: object) -> list[str]:
    issues = [issue, f'repair command failed with exit code {command_exit_code(result)}']
    stderr = str(command_stderr(result) or '').strip()
    stdout = str(command_stdout(result) or '').strip()
    if stderr:
        issues.append(f'stderr: {stderr.splitlines()[-1]}')
    elif stdout:
        issues.append(f'stdout: {stdout.splitlines()[-1]}')
    return issues


def _host_env_refresh_hint() -> str:
    return (
        f'run "{_HOST_ENV_APPLY_COMMAND}" to reconcile the canonical host env, then rerun this check '
        f'with the interpreter from "{_HOST_ENV_PYTHON_ENSURE_COMMAND}"'
    )


def _active_interpreter_matches_canonical_host_env(root: Path) -> bool:
    try:
        contract = load_host_env_contract(root)
    except (RuntimeError, TypeError, ValueError):
        return False
    python_path = query_env_python_path(contract, contract.manager)
    if not python_path:
        return False
    return Path(sys.executable).resolve() == Path(python_path).resolve()


def _incomplete_toolchain_hint(root: Path) -> str:
    if not _active_interpreter_matches_canonical_host_env(root):
        return _host_env_refresh_hint()
    repair_command = build_command_plane_tool_text('repo.check.runtime.dev-toolchain', '--repair')
    return (
        f'run "{repair_command}" inside the active canonical host env, or recreate it with '
        f'"{_HOST_ENV_APPLY_COMMAND}"'
    )


def _repair_failed_due_to_externally_managed_env(result: object) -> bool:
    output = '\n'.join(
        part.strip()
        for part in (
            str(command_stderr(result) or ''),
            str(command_stdout(result) or ''),
        )
        if str(part or '').strip()
    ).lower()
    return any(marker in output for marker in _EXTERNALLY_MANAGED_MARKERS)


def _repair_failure_hint(root: Path, result: object) -> str:
    if _repair_failed_due_to_externally_managed_env(result):
        return _host_env_refresh_hint()
    if not _active_interpreter_matches_canonical_host_env(root):
        return _host_env_refresh_hint()
    return (
        'repair the active interpreter manually, or recreate the canonical host env with '
        f'"{_HOST_ENV_APPLY_COMMAND}", then rerun this check'
    )


def _repair_incomplete_hint(root: Path) -> str:
    if not _active_interpreter_matches_canonical_host_env(root):
        return _host_env_refresh_hint()
    return (
        'repair completed but the active interpreter is still incomplete; '
        f'recreate the canonical host env with "{_HOST_ENV_APPLY_COMMAND}"'
    )


def _run(args: object) -> int:
    root = repo_root()
    issues = _collect_issues(root)
    if not issues:
        emit_check_success(CHECK_TITLE, detail='active interpreter is ready')
        return 0

    repair = bool(getattr(args, 'repair', False))
    if not repair:
        emit_check_failure_report(
            CHECK_TITLE,
            rows=_render_rows(issues),
            issues=issues,
            hint=_incomplete_toolchain_hint(root),
            issue_title='Broken entries',
        )
        return 1

    try:
        command = list(_build_repair_command(root))
    except FileNotFoundError as exc:
        all_issues = list(issues)
        all_issues.append(str(exc))
        emit_check_failure_report(
            CHECK_TITLE,
            rows=_render_rows(all_issues),
            issues=all_issues,
            hint='restore the generated dev requirements files before retrying repair',
            issue_title='Broken entries',
        )
        return 1

    emit_check_notice(CHECK_TITLE, notice='repairing active interpreter toolchain')
    result = run_command(command, cwd=root, capture_output=True)
    if command_exit_code(result) != 0:
        failure_issues = _render_repair_failure(
            'repair command: {}'.format(' '.join(command)),
            result,
        )
        emit_check_failure_report(
            CHECK_TITLE,
            rows=_render_rows(failure_issues),
            issues=failure_issues,
            hint=_repair_failure_hint(root, result),
            issue_title='Broken entries',
        )
        return command_exit_code(result) or 1

    remaining_issues = _collect_issues(root)
    if remaining_issues:
        emit_check_failure_report(
            CHECK_TITLE,
            rows=_render_rows(remaining_issues),
            issues=remaining_issues,
            hint=_repair_incomplete_hint(root),
            issue_title='Broken entries',
        )
        return 1

    emit_check_success(CHECK_TITLE, detail='active interpreter repaired')
    return 0


# ============================================================================
# Main
# ============================================================================

main = parsed_check_main(
    CHECK_TITLE,
    usage=_USAGE,
    description=_DESCRIPTION,
    parse_args=partial(parse_flag_check_args, flag='--repair', attr='repair'),
    run_check=_run,
)
