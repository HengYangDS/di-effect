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
from typing import Iterable
from typing import Optional
from typing import Tuple

from di_effect_tooling.mcp.runtime.spec import McpRuntimeSpec
from di_effect_tooling.mcp.runtime.spec import load_mcp_runtime_spec
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.layout_spec import RepoLayout
from di_effect_tooling.repo.layout_spec import load_repo_layout
from di_effect_tooling.repo.packages import package_path
from di_effect_tooling.repo.paths.venv import resolve_venv_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resolve_mcp_python',
]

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
    """Resolve which Python executable should run MCP servers.

    Args:
        repo_root_path (str): Repository root path.
        mcp_python (Optional[str]): Explicit MCP python path override.
        python_cmd (str): Default Python command to use.
        ensure_venv_flag (bool): Whether to ensure the MCP venv exists.
        layout (Optional[RepoLayout]): Optional layout overrides.
        spec (Optional[McpRuntimeSpec]): Optional runtime spec override.

    Returns:
        str: Python executable path for MCP runtime.

    Raises:
        SystemExit: When the Python runtime is too old or version checks fail.
    """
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
    if os.path.exists(candidate):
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
    """Return the major/minor version for a Python executable.

    Args:
        python_cmd (str): Python executable path.

    Returns:
        Tuple[int, int]: Major/minor version tuple.

    Raises:
        SystemExit: If the version cannot be determined.
    """
    result = run_command(
        [python_cmd, '-c', "import sys; print('%s.%s' % sys.version_info[:2])"],
        capture_output=True,
    )
    if result.returncode != 0:
        message = 'Failed to query python version: %s' % python_cmd
        raise SystemExit(message)
    output = (result.stdout or '').strip()
    major, minor = output.split('.')
    return int(major), int(minor)


def _resolve_explicit_python(python_cmd: str) -> str:
    """Resolve an explicit Python override as a path or PATH command.

    Args:
        python_cmd (str): Explicit Python executable or command token.

    Returns:
        str: Resolved executable path when found, else the original token.
    """
    if os.path.isabs(python_cmd) or os.path.sep in python_cmd:
        candidate = Path(python_cmd).expanduser()
        if candidate.exists():
            return str(candidate.resolve())
        return python_cmd
    resolved = find_executable(python_cmd)
    return resolved or python_cmd


def _resolve_layout(layout: Optional[RepoLayout], repo_root_path: str) -> RepoLayout:
    """Resolve the layout for the repo root.

    Args:
        layout (Optional[RepoLayout]): Layout override.
        repo_root_path (str): Repository root path.

    Returns:
        RepoLayout: Resolved layout.
    """
    if layout is not None:
        return layout
    return load_repo_layout(root=Path(repo_root_path))


def _resolve_runtime_spec(spec: Optional[McpRuntimeSpec], repo_root_path: str) -> McpRuntimeSpec:
    """Resolve the MCP runtime spec for the repo root.

    Args:
        spec (Optional[McpRuntimeSpec]): Runtime spec override.
        repo_root_path (str): Repository root path.

    Returns:
        McpRuntimeSpec: Resolved runtime spec.
    """
    if spec is not None:
        return spec
    return load_mcp_runtime_spec(root=Path(repo_root_path))


def _venv_python_path(venv_path: str) -> str:
    """Return the python path inside a venv.

    Args:
        venv_path (str): Virtualenv path.

    Returns:
        str: Python executable path inside the virtualenv.
    """
    platform = str(sys.platform)
    if platform.startswith('win'):
        return os.path.join(venv_path, 'Scripts', 'python.exe')
    return os.path.join(venv_path, 'bin', 'python')


def _ensure_venv(
    venv_path: str,
    python_cmd: str,
    repo_root_path: str,
    *,
    runtime_spec: McpRuntimeSpec,
    upgrade_pip: bool = True,
) -> str:
    """Ensure a virtual environment exists and return its python path.

    Args:
        venv_path (str): Virtualenv path.
        python_cmd (str): Python executable for venv creation.
        repo_root_path (str): Repository root path.
        runtime_spec (McpRuntimeSpec): Runtime spec requirements.
        upgrade_pip (bool): Whether to upgrade pip in the venv.

    Returns:
        str: Python executable path inside the virtualenv.
    """
    python_path = _venv_python_path(venv_path)
    if os.path.exists(python_path):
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
    """Install repo package dependencies into the MCP venv.

    Args:
        python_path (str): Python executable inside the venv.
        repo_root_path (str): Repository root path.
        packages (Iterable[str]): Package names to install.
    """
    resolved = _resolve_repo_packages(repo_root_path, packages)
    if not resolved:
        return
    for package_dir in resolved:
        run_command([python_path, '-m', 'pip', 'install', '-e', str(package_dir)], check=True)


def _ensure_mcp(python_path: str, mcp_version: str) -> None:
    """Ensure the MCP package is installed in the target venv.

    Args:
        python_path (str): Python executable inside the venv.
        mcp_version (str): MCP package version spec.
    """
    if _check_import(python_path, 'mcp') and _check_install_spec(python_path, mcp_version):
        return
    _install_spec(python_path, mcp_version)
    if not _check_import(python_path, 'mcp'):
        _install_spec(python_path, 'anyio>=3.6')


def _check_import(python_path: str, module: str) -> bool:
    """Return whether a module import succeeds.

    Args:
        python_path (str): Python executable inside the venv.
        module (str): Module name to import.

    Returns:
        bool: True when the import succeeds.
    """
    command = [python_path, '-c', 'import %s' % module]
    result = run_command(command, capture_output=True)
    return result.returncode == 0


def _ensure_module_import(python_path: str, module: str, install_spec: str) -> None:
    """Ensure a module import is available by installing its spec.

    Args:
        python_path (str): Python executable inside the venv.
        module (str): Module name to import.
        install_spec (str): Pip install spec for the module.
    """
    if _check_import(python_path, module) and _check_install_spec(python_path, install_spec):
        return
    _install_spec(python_path, install_spec)


def _ensure_runtime_dependencies(
    python_path: str,
    import_checks: Iterable[Tuple[str, str]],
    attr_checks: Iterable[Tuple[str, str, str]],
) -> None:
    """Ensure MCP runtime dependencies are installed.

    Args:
        python_path (str): Python executable inside the venv.
        import_checks (Iterable[Tuple[str, str]]): Import checks (module, spec).
        attr_checks (Iterable[Tuple[str, str, str]]): Attribute checks (module, attr, spec).
    """
    for module, spec in import_checks:
        _ensure_module_import(python_path, module, spec)
    for module, attr, spec in attr_checks:
        _ensure_module_attr(python_path, module, attr, spec)


def _ensure_module_attr(python_path: str, module: str, attr: str, install_spec: str) -> None:
    """Ensure a module provides an expected attribute.

    Args:
        python_path (str): Python executable inside the venv.
        module (str): Module name to import.
        attr (str): Expected attribute name.
        install_spec (str): Pip install spec for the module.
    """
    command = [
        python_path,
        '-c',
        "import sys, {0} as mod; sys.exit(0 if hasattr(mod, '{1}') else 1)".format(module, attr),
    ]
    result = run_command(command, capture_output=True)
    if result.returncode == 0 and _check_install_spec(python_path, install_spec):
        return
    _install_spec(python_path, install_spec)


def _resolve_repo_packages(root: str, packages: Iterable[str]) -> Tuple[Path, ...]:
    """Resolve repo package paths from package names.

    Args:
        root (str): Repository root path.
        packages (Iterable[str]): Package names to resolve.

    Returns:
        Tuple[Path, ...]: Resolved package paths.
    """
    resolved = []
    for package in packages:
        path = package_path(package, Path(root))
        if path.is_dir():
            resolved.append(path)
    return tuple(resolved)


def _check_install_spec(python_path: str, install_spec: str) -> bool:
    """Return whether an install spec is already satisfied.

    Args:
        python_path (str): Python executable inside the venv.
        install_spec (str): Pip install spec (for example ``mcp>=1.0.0``).

    Returns:
        bool: True when the distribution exists and satisfies the specifier.
    """
    parsed = _parse_install_spec(install_spec)
    if parsed is None:
        return False
    dist_name, specifier = parsed
    installed_version = _installed_distribution_version(python_path, dist_name)
    if installed_version is None:
        return False
    return _version_satisfies(installed_version, specifier)


def _parse_install_spec(install_spec: str) -> Optional[Tuple[str, str]]:
    """Parse an install spec into distribution name and specifier.

    Args:
        install_spec (str): Pip install spec.

    Returns:
        Optional[Tuple[str, str]]: Parsed ``(name, specifier)`` tuple.
    """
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
    """Return the version field from ``pip show`` output.

    Args:
        output (str): Raw ``pip show`` stdout.

    Returns:
        Optional[str]: Parsed version when present.
    """
    for raw_line in str(output).splitlines():
        line = raw_line.strip()
        if not line.lower().startswith('version:'):
            continue
        value = line.split(':', 1)[1].strip()
        if value:
            return value
    return None


def _installed_distribution_version(python_path: str, dist_name: str) -> Optional[str]:
    """Return installed distribution version from a target Python runtime.

    Args:
        python_path (str): Python executable inside the venv.
        dist_name (str): Distribution name.

    Returns:
        Optional[str]: Installed version string when available.
    """
    result = run_command([python_path, '-m', 'pip', 'show', dist_name], capture_output=True)
    if result.returncode != 0:
        return None
    return _parse_pip_show_version(result.stdout or '')


def _version_satisfies(version: str, specifier: str) -> bool:
    """Return whether a version satisfies a specifier string.

    Args:
        version (str): Installed version.
        specifier (str): Requirement specifier string.

    Returns:
        bool: True when the version satisfies the specifier.
    """
    if not specifier:
        return True
    for clause in [part.strip() for part in str(specifier).split(',') if part.strip()]:
        if not _specifier_clause_satisfied(version, clause):
            return False
    return True


def _specifier_clause_satisfied(version: str, clause: str) -> bool:
    """Return whether a version satisfies a single specifier clause.

    Args:
        version (str): Installed version string.
        clause (str): Individual specifier clause such as ``>=1.0``.

    Returns:
        bool: True when the version satisfies the clause.
    """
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
    """Parse a single specifier clause into operator and version target.

    Args:
        clause (str): Individual specifier clause.

    Returns:
        Optional[Tuple[str, str]]: Parsed ``(operator, target_version)`` tuple.
    """
    text = str(clause).strip()
    for operator in _SPECIFIER_OPERATORS:
        if text.startswith(operator):
            target = text[len(operator) :].strip()
            if target:
                return operator, target
            return None
    return None


def _compare_versions(left: str, right: str) -> Optional[int]:
    """Compare two dotted numeric version strings.

    Args:
        left (str): Left version string.
        right (str): Right version string.

    Returns:
        Optional[int]: ``-1``, ``0``, or ``1`` when comparable, else None.
    """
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
    """Parse a dotted numeric version string into integer parts.

    Args:
        version (str): Version string to parse.

    Returns:
        Optional[Tuple[int, ...]]: Parsed integer parts when supported.
    """
    text = str(version).strip()
    if not text or not re.match(r'^\d+(?:\.\d+)*$', text):
        return None
    return tuple(int(part) for part in text.split('.'))


def _compatible_upper_bound(version: str) -> Optional[str]:
    """Return the upper bound for a compatible-release specifier.

    Args:
        version (str): Lower-bound version from a ``~=`` clause.

    Returns:
        Optional[str]: Exclusive upper-bound version when derivable.
    """
    parts = _parse_version_parts(version)
    if parts is None or len(parts) < _MIN_COMPATIBLE_RELEASE_PARTS:
        return None
    prefix = list(parts[:-1])
    prefix[-1] += 1
    return '.'.join(str(part) for part in prefix)


def _install_spec(python_path: str, install_spec: str) -> None:
    """Install an explicit pip spec into the target runtime.

    Args:
        python_path (str): Python executable inside the venv.
        install_spec (str): Pip install spec.
    """
    run_command([python_path, '-m', 'pip', 'install', install_spec], check=True)


# ============================================================================
# Module State
# ============================================================================

_INSTALL_SPEC_PATTERN = re.compile(
    r'^\s*(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]+\])?\s*(?P<specifier>.*)$'
)
_MIN_COMPATIBLE_RELEASE_PARTS = 2
_SPECIFIER_OPERATORS = ('===', '==', '!=', '>=', '<=', '~=', '>', '<')
