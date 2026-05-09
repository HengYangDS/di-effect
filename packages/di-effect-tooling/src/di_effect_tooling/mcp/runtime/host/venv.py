"""Virtualenv helpers for MCP tooling.

Responsibility: Resolve MCP virtualenv and ensure runtime dependencies.
Usage: Call resolve_mcp_python from MCP CLI commands.
Boundary: Creates local venvs and installs packages only when requested.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import re
import sys
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.mcp.runtime.configuration.runtime_spec.loading import load_mcp_runtime_spec
from di_effect_tooling.mcp.runtime.configuration.runtime_spec.model import McpRuntimeSpec
from di_effect_tooling.packaging.project_dependencies import extract_project_dependencies
from di_effect_tooling.process.commands.discovery import find_executable
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.layout.spec import RepoLayout
from di_effect_tooling.repo.layout.spec import load_repo_layout
from di_effect_tooling.repo.package.inventory.loading import collect_package_records_strict
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from di_effect_tooling.repo.paths.packages import package_path
from di_effect_tooling.repo.paths.state.venv import resolve_venv_path

# ============================================================================
# Types and Constants
# ============================================================================

_INSTALL_SPEC_PATTERN = re.compile(
    r'^\s*(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]+\])?\s*(?P<specifier>.*)$'
)
_MIN_COMPATIBLE_RELEASE_PARTS = 2
_SPECIFIER_OPERATORS = ('===', '==', '!=', '>=', '<=', '~=', '>', '<')

# ============================================================================
# Public API
# ============================================================================


def resolve_mcp_python(
    repo_root_path: str,
    mcp_python: Optional[str],
    python_cmd: str,
    ensure_venv_flag: bool,
    *,
    layout: Optional[RepoLayout] = None,
    spec: Optional[McpRuntimeSpec] = None,
) -> str:
    """Resolve which Python executable should run MCP servers."""
    if mcp_python:
        return _resolve_explicit_python(mcp_python)
    layout_value = _resolve_layout(layout, repo_root_path)
    runtime_spec = _resolve_runtime_spec(spec, repo_root_path)
    venv_path = resolve_venv_path(
        Path(repo_root_path),
        'mcp',
        var_dirname=layout_value.var_dirname,
        venv_dirname=layout_value.venv_dirname,
    )
    venv_path_value = str(venv_path)
    candidate = _venv_python_path(venv_path_value)
    if Path(candidate).exists():
        if ensure_venv_flag:
            _ensure_mcp(candidate, runtime_spec.mcp_version)
            _ensure_repo_packages(candidate, repo_root_path, runtime_spec.repo_packages)
            _ensure_runtime_dependencies(
                candidate,
                runtime_spec.runtime_import_checks,
                runtime_spec.runtime_attr_checks,
            )
        return candidate
    if not ensure_venv_flag:
        return python_cmd
    major, minor = _python_version(python_cmd)
    if (major, minor) < (3, 10):
        raise SystemExit(
            'Python >= 3.10 required for MCP venv. '
            'Run with a 3.10+ interpreter or pass --mcp-python <path>.'
        )
    return _ensure_venv(
        venv_path_value,
        python_cmd,
        repo_root_path,
        runtime_spec=runtime_spec,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _python_version(python_cmd: str) -> Tuple[int, int]:
    """Return the major/minor version for a Python executable."""
    result = run_command(
        [python_cmd, '-c', "import sys; print('%s.%s' % sys.version_info[:2])"],
        capture_output=True,
    )
    if not command_ok(result):
        message = f'Failed to query python version: {python_cmd}'
        raise SystemExit(message)
    output = command_stdout(result).strip()
    major, minor = output.split('.')
    return int(major), int(minor)


def _resolve_explicit_python(python_cmd: str) -> str:
    if Path(python_cmd).is_absolute() or os.path.sep in python_cmd:
        candidate = Path(python_cmd).expanduser()
        if candidate.exists():
            return str(candidate.resolve())
        return python_cmd
    resolved = find_executable(python_cmd)
    return resolved or python_cmd


def _resolve_layout(layout: Optional[RepoLayout], repo_root_path: str) -> RepoLayout:
    if layout is not None:
        return layout
    return load_repo_layout(root=Path(repo_root_path))


def _resolve_runtime_spec(spec: Optional[McpRuntimeSpec], repo_root_path: str) -> McpRuntimeSpec:
    if spec is not None:
        return spec
    return load_mcp_runtime_spec(root=Path(repo_root_path))


def _venv_python_path(venv_path: str) -> str:
    platform = str(sys.platform)
    if platform.startswith('win'):
        return str(Path(venv_path) / 'Scripts' / 'python.exe')
    return str(Path(venv_path) / 'bin' / 'python')


def _ensure_venv(
    venv_path: str,
    python_cmd: str,
    repo_root_path: str,
    *,
    runtime_spec: McpRuntimeSpec,
    upgrade_pip: bool = True,
) -> str:
    python_path = _venv_python_path(venv_path)
    if Path(python_path).exists():
        _ensure_mcp(python_path, runtime_spec.mcp_version)
        _ensure_repo_packages(python_path, repo_root_path, runtime_spec.repo_packages)
        _ensure_runtime_dependencies(
            python_path,
            runtime_spec.runtime_import_checks,
            runtime_spec.runtime_attr_checks,
        )
        return python_path
    Path(venv_path).mkdir(parents=True, exist_ok=True)
    run_command([python_cmd, '-m', 'venv', venv_path], check=True)
    if upgrade_pip:
        run_command([python_path, '-m', 'pip', 'install', '--upgrade', 'pip'], check=True)
    _ensure_mcp(python_path, runtime_spec.mcp_version)
    _ensure_repo_packages(python_path, repo_root_path, runtime_spec.repo_packages)
    _ensure_runtime_dependencies(
        python_path,
        runtime_spec.runtime_import_checks,
        runtime_spec.runtime_attr_checks,
    )
    return python_path


def _ensure_repo_packages(python_path: str, repo_root_path: str, packages: Iterable[str]) -> None:
    resolved = _resolve_repo_packages(repo_root_path, packages)
    if not resolved:
        return
    for package_dir in resolved:
        run_command([python_path, '-m', 'pip', 'install', '-e', str(package_dir)], check=True)


def _ensure_mcp(python_path: str, mcp_version: str) -> None:
    if _check_import(python_path, 'mcp') and _check_install_spec(python_path, mcp_version):
        return
    _install_spec(python_path, mcp_version)
    if not _check_import(python_path, 'mcp'):
        _install_spec(python_path, 'anyio>=3.6')


def _check_import(python_path: str, module: str) -> bool:
    command = [python_path, '-c', f'import {module}']
    result = run_command(command, capture_output=True)
    return command_ok(result)


def _ensure_module_import(python_path: str, module: str, install_spec: str) -> None:
    if _check_import(python_path, module) and _check_install_spec(python_path, install_spec):
        return
    _install_spec(python_path, install_spec)


def _ensure_runtime_dependencies(
    python_path: str,
    import_checks: Iterable[Tuple[str, str]],
    attr_checks: Iterable[Tuple[str, str, str]],
) -> None:
    for module, spec in import_checks:
        _ensure_module_import(python_path, module, spec)
    for module, attr, spec in attr_checks:
        _ensure_module_attr(python_path, module, attr, spec)


def _ensure_module_attr(python_path: str, module: str, attr: str, install_spec: str) -> None:
    command = [
        python_path,
        '-c',
        f"import sys, {module} as mod; sys.exit(0 if hasattr(mod, '{attr}') else 1)",
    ]
    result = run_command(command, capture_output=True)
    if command_ok(result) and _check_install_spec(python_path, install_spec):
        return
    _install_spec(python_path, install_spec)


def _resolve_repo_packages(root: str, packages: Iterable[str]) -> Tuple[Path, ...]:
    root_path = Path(root)
    records = _repo_package_records(root_path)
    requested = _requested_repo_packages(packages, records, root_path)
    if not records:
        return tuple(package_path(package, root_path) for package in requested)

    ordered: List[str] = []
    visited: Dict[str, bool] = {}
    visiting: Dict[str, bool] = {}
    for package in requested:
        _append_repo_package_with_dependencies(
            package,
            records=records,
            ordered=ordered,
            visited=visited,
            visiting=visiting,
        )
    return tuple(records[name].directory for name in ordered if name in records)


def _repo_package_records(root: Path) -> Dict[str, PackageRecord]:
    records = collect_package_records_strict(root)
    return {record.name: record for record in records}


def _requested_repo_packages(
    packages: Iterable[str],
    records: Dict[str, PackageRecord],
    root: Path,
) -> Tuple[str, ...]:
    requested: List[str] = []
    for package in packages:
        name = _repo_package_name(package)
        if not name:
            continue
        if name not in records and not package_path(name, root).is_dir():
            continue
        if name not in requested:
            requested.append(name)
    return tuple(requested)


def _append_repo_package_with_dependencies(
    package: str,
    *,
    records: Dict[str, PackageRecord],
    ordered: List[str],
    visited: Dict[str, bool],
    visiting: Dict[str, bool],
) -> None:
    if visited.get(package) or package not in records:
        return
    if visiting.get(package):
        return
    visiting[package] = True
    record = records[package]
    for dependency in _internal_project_dependencies(record, records):
        _append_repo_package_with_dependencies(
            dependency,
            records=records,
            ordered=ordered,
            visited=visited,
            visiting=visiting,
        )
    visiting.pop(package, None)
    visited[package] = True
    if package not in ordered:
        ordered.append(package)


def _internal_project_dependencies(
    record: PackageRecord,
    records: Dict[str, PackageRecord],
) -> Tuple[str, ...]:
    dependencies = extract_project_dependencies(
        record.project,
        source_label=record.pyproject_path.as_posix(),
    )
    resolved: List[str] = []
    for dependency in dependencies:
        name = _repo_package_name(dependency)
        if name not in records or name in resolved:
            continue
        resolved.append(name)
    return tuple(resolved)


def _repo_package_name(value: object) -> str:
    parsed = _parse_install_spec(str(value))
    if parsed is not None:
        return parsed[0]
    return str(value).strip()


def _check_install_spec(python_path: str, install_spec: str) -> bool:
    parsed = _parse_install_spec(install_spec)
    if parsed is None:
        return False
    dist_name, specifier = parsed
    installed_version = _installed_distribution_version(python_path, dist_name)
    if installed_version is None:
        return False
    return _version_satisfies(installed_version, specifier)


def _parse_install_spec(install_spec: str) -> Optional[Tuple[str, str]]:
    match = _INSTALL_SPEC_PATTERN.match(str(install_spec))
    if match is None:
        return None
    name = match.group('name').strip()
    if not name:
        return None
    specifier = match.group('specifier').split(';', 1)[0].strip()
    if specifier.startswith('@'):
        return name, ''
    if specifier and not specifier.startswith(_SPECIFIER_OPERATORS):
        return None
    return name, specifier


def _parse_pip_show_version(output: str) -> Optional[str]:
    for raw_line in str(output).splitlines():
        line = raw_line.strip()
        if not line.lower().startswith('version:'):
            continue
        value = line.split(':', 1)[1].strip()
        if value:
            return value
    return None


def _installed_distribution_version(python_path: str, dist_name: str) -> Optional[str]:
    result = run_command([python_path, '-m', 'pip', 'show', dist_name], capture_output=True)
    if not command_ok(result):
        return None
    return _parse_pip_show_version(command_stdout(result))


def _version_satisfies(version: str, specifier: str) -> bool:
    if not specifier:
        return True
    for clause in [part.strip() for part in str(specifier).split(',') if part.strip()]:
        if not _specifier_clause_satisfied(version, clause):
            return False
    return True


def _specifier_clause_satisfied(version: str, clause: str) -> bool:
    parsed = _parse_specifier_clause(clause)
    if parsed is None:
        return False
    operator, target = parsed
    comparison = _compare_versions(version, target)
    if comparison is None:
        return False
    if operator in ('==', '==='):
        return comparison == 0
    if operator == '~=':
        upper_bound = _compatible_upper_bound(target)
        upper_comparison = _compare_versions(version, upper_bound) if upper_bound else None
        return comparison >= 0 and upper_comparison is not None and upper_comparison < 0
    outcomes = {
        '!=': comparison != 0,
        '>=': comparison >= 0,
        '<=': comparison <= 0,
        '>': comparison > 0,
        '<': comparison < 0,
    }
    return outcomes.get(operator, False)


def _parse_specifier_clause(clause: str) -> Optional[Tuple[str, str]]:
    text = str(clause).strip()
    for operator in _SPECIFIER_OPERATORS:
        if text.startswith(operator):
            target = text[len(operator) :].strip()
            if target:
                return operator, target
            return None
    return None


def _compare_versions(left: str, right: str) -> Optional[int]:
    left_parts = _parse_version_parts(left)
    right_parts = _parse_version_parts(right)
    if left_parts is None or right_parts is None:
        return None
    size = max(len(left_parts), len(right_parts))
    left_value = left_parts + (0,) * (size - len(left_parts))
    right_value = right_parts + (0,) * (size - len(right_parts))
    if left_value < right_value:
        return -1
    if left_value > right_value:
        return 1
    return 0


def _parse_version_parts(version: str) -> Optional[Tuple[int, ...]]:
    text = str(version).strip()
    if not text or not re.match(r'^\d+(?:\.\d+)*$', text):
        return None
    return tuple(int(part) for part in text.split('.'))


def _compatible_upper_bound(version: str) -> Optional[str]:
    parts = _parse_version_parts(version)
    if parts is None or len(parts) < _MIN_COMPATIBLE_RELEASE_PARTS:
        return None
    prefix = list(parts[:-1])
    prefix[-1] += 1
    return '.'.join(str(part) for part in prefix)


def _install_spec(python_path: str, install_spec: str) -> None:
    run_command([python_path, '-m', 'pip', 'install', install_spec], check=True)


# ============================================================================
# Module State
# ============================================================================

_INSTALL_SPEC_PATTERN = re.compile(
    r'^\s*(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]+\])?\s*(?P<specifier>.*)$'
)
_MIN_COMPATIBLE_RELEASE_PARTS = 2
_SPECIFIER_OPERATORS = ('===', '==', '!=', '>=', '<=', '~=', '>', '<')
