"""Virtualenv helpers for MCP tooling.

Responsibility: Resolve MCP virtualenv and ensure runtime dependencies.
Usage: Call resolve_mcp_python from MCP CLI commands.
Boundary: Creates local venvs and installs packages only when requested.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path
from typing import Iterable
from typing import Optional
from typing import Tuple

from di_effect_tooling.mcp.runtime.spec import McpRuntimeSpec
from di_effect_tooling.mcp.runtime.spec import load_mcp_runtime_spec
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
        return mcp_python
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


def _resolve_layout(layout: Optional[RepoLayout], repo_root_path: str) -> RepoLayout:
    """Resolve the layout for the repo root.

    Args:
        layout (Optional[RepoLayout]): Layout override.
        repo_root_path (str): Repository root path.

    Returns:
        RepoLayout: Resolved layout.

    Notes:
        Private helper.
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

    Notes:
        Private helper.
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

    Notes:
        Private helper.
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

    Notes:
        Private helper.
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

    Notes:
        Private helper.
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

    Notes:
        Private helper.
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

    Notes:
        Private helper.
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

    Notes:
        Private helper.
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

    Notes:
        Private helper.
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

    Notes:
        Private helper.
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

    Notes:
        Private helper.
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
    try:
        from packaging.requirements import InvalidRequirement
        from packaging.requirements import Requirement
    except ImportError:
        return None
    try:
        requirement = Requirement(install_spec)
    except InvalidRequirement:
        return None
    return requirement.name, str(requirement.specifier)


def _installed_distribution_version(python_path: str, dist_name: str) -> Optional[str]:
    """Return installed distribution version from a target Python runtime.

    Args:
        python_path (str): Python executable inside the venv.
        dist_name (str): Distribution name.

    Returns:
        Optional[str]: Installed version string when available.
    """
    script = '\n'.join(
        [
            'import importlib.metadata as metadata',
            'import sys',
            'name = sys.argv[1]',
            'try:',
            '    value = metadata.version(name)',
            'except metadata.PackageNotFoundError:',
            '    value = ""',
            'print(value, end="")',
        ]
    )
    result = run_command([python_path, '-c', script, dist_name], capture_output=True)
    if result.returncode != 0:
        return None
    value = (result.stdout or '').strip()
    if not value:
        return None
    return value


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
    try:
        from packaging.specifiers import InvalidSpecifier
        from packaging.specifiers import SpecifierSet
        from packaging.version import InvalidVersion
        from packaging.version import Version
    except ImportError:
        return False
    try:
        return Version(version) in SpecifierSet(specifier)
    except (InvalidSpecifier, InvalidVersion):
        return False


def _install_spec(python_path: str, install_spec: str) -> None:
    """Install an explicit pip spec into the target runtime.

    Args:
        python_path (str): Python executable inside the venv.
        install_spec (str): Pip install spec.
    """
    run_command([python_path, '-m', 'pip', 'install', install_spec], check=True)
