"""Shared helpers for repo scripts."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from contextlib import suppress
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_stdlib.io.paths import format_path as _format_path
from di_effect_stdlib.io.paths import normalize_path as _normalize_path
from di_effect_stdlib.io.text import read_text

from ._bootstrap import configure_pycache_prefix

# ============================================================================
# Config
# ============================================================================

PACKAGES_DIRNAME = 'packages'
DOCS_DIRNAME = 'docs'
SCRIPTS_DIRNAME = 'scripts'
TOOLS_DIRNAME = 'tools'
EXAMPLES_DIRNAME = 'examples'
TESTS_DIRNAME = 'tests'

CORE_PACKAGE = 'di-effect-core'
COMPAT_PACKAGE = 'di-effect-compat'
CLI_PACKAGE = 'di-effect-cli'
DATA_PACKAGE = 'di-effect-data'

# ============================================================================
# Public API
# ============================================================================


def repo_root() -> Path:
    """Return the repository root path.

    Returns:
        Path: Repository root.
    """
    return Path(__file__).resolve().parents[2]


def packages_root(root: Optional[Path] = None) -> Path:
    """Return the packages/ root.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        Path: Packages root path.
    """
    base = root or repo_root()
    return base / PACKAGES_DIRNAME


def iter_package_dirs(root: Optional[Path] = None) -> Iterable[Path]:
    """Iterate over package directories.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        Iterable[Path]: Package directory paths.
    """
    packages_dir = packages_root(root)
    if not packages_dir.exists():
        return []
    return [entry for entry in sorted(packages_dir.iterdir()) if entry.is_dir()]


def iter_package_pyprojects(root: Optional[Path] = None) -> Iterable[Path]:
    """Iterate over package pyproject.toml paths.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        Iterable[Path]: pyproject.toml paths.
    """
    paths: List[Path] = []
    for entry in iter_package_dirs(root):
        pyproject = entry / 'pyproject.toml'
        if pyproject.is_file():
            paths.append(pyproject)
    return paths


def package_path(package: str, root: Optional[Path] = None) -> Path:
    """Return the path to a package directory.

    Args:
        package (str): Package name.
        root (Optional[Path]): Repository root override.

    Returns:
        Path: Package directory path.
    """
    return packages_root(root) / package


def package_module_name(package: str) -> str:
    """Return the importable module name for a package.

    Args:
        package (str): Package name.

    Returns:
        str: Importable module name.
    """
    return package.replace('-', '_')


def package_src_path(package: str, root: Optional[Path] = None) -> Path:
    """Return the src/ directory for a package.

    Args:
        package (str): Package name.
        root (Optional[Path]): Repository root override.

    Returns:
        Path: Package src path.
    """
    return package_path(package, root) / 'src'


def package_module_path(package: str, root: Optional[Path] = None) -> Path:
    """Return the module path for a package.

    Args:
        package (str): Package name.
        root (Optional[Path]): Repository root override.

    Returns:
        Path: Package module path.
    """
    return package_src_path(package, root) / package_module_name(package)


def package_src_paths(root: Optional[Path] = None) -> List[Path]:
    """Return all package src/ directories.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        List[Path]: Package src directories.
    """
    base = root or repo_root()
    paths: List[Path] = []
    for entry in iter_package_dirs(base):
        src = entry / 'src'
        if src.is_dir():
            paths.append(src)
    return paths


def build_pythonpath(root: Optional[Path] = None, include_root: bool = True) -> str:
    """Build the PYTHONPATH string for the repo.

    Args:
        root (Optional[Path]): Repository root override.
        include_root (bool): Whether to include repo root.

    Returns:
        str: PYTHONPATH string.
    """
    base = root or repo_root()
    paths = []
    if include_root:
        paths.append(base)
    for src_path in package_src_paths(base):
        paths.append(src_path)
    return os.pathsep.join(str(path) for path in paths)


def apply_sys_path(root: Optional[Path] = None, include_root: bool = True) -> None:
    """Apply repo pythonpath entries to sys.path.

    Args:
        root (Optional[Path]): Repository root override.
        include_root (bool): Whether to include repo root.
    """
    base = root or repo_root()
    for entry in build_pythonpath(base, include_root=include_root).split(os.pathsep):
        if entry and entry not in sys.path:
            sys.path.insert(0, entry)


def apply_pythonpath(
    env: Optional[Dict[str, str]] = None, root: Optional[Path] = None
) -> Dict[str, str]:
    """Return an env mapping with repo PYTHONPATH applied.

    Args:
        env (Optional[Dict[str, str]]): Environment mapping to extend.
        root (Optional[Path]): Repository root override.

    Returns:
        Dict[str, str]: Environment mapping with PYTHONPATH configured.
    """
    target_env = dict(env or os.environ)
    base = root or repo_root()
    configure_pycache_prefix(base)
    target_env['PYTHONPATH'] = build_pythonpath(base)
    target_env.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    pycache_root = base / 'var' / 'cache' / 'pycache'
    pycache_root.mkdir(parents=True, exist_ok=True)
    target_env.setdefault('PYTHONPYCACHEPREFIX', str(pycache_root))
    if hasattr(sys, 'pycache_prefix') and not sys.pycache_prefix:
        with suppress(AttributeError, TypeError, ValueError):
            sys.pycache_prefix = str(pycache_root)
    hypothesis_root = base / 'var' / 'cache' / 'hypothesis'
    hypothesis_root.mkdir(parents=True, exist_ok=True)
    current_hypothesis = target_env.get('HYPOTHESIS_STORAGE_DIRECTORY')
    if not current_hypothesis or _needs_hypothesis_override(current_hypothesis):
        target_env['HYPOTHESIS_STORAGE_DIRECTORY'] = str(hypothesis_root)
    _add_warning_filter(target_env)
    return target_env


def ensure_output_dir(path: Path) -> Path:
    """Resolve and ensure an output directory exists.

    Args:
        path (Path): Output directory path.

    Returns:
        Path: Resolved output directory path.
    """
    output_path = Path(path).resolve()
    output_path.mkdir(parents=True, exist_ok=True)
    return output_path


def ensure_output_file(path: Path) -> Path:
    """Resolve and ensure an output file parent directory exists.

    Args:
        path (Path): Output file path.

    Returns:
        Path: Resolved output file path.
    """
    output_path = Path(path).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    return output_path


def normalize_path(path: Path, base: Path) -> Path:
    """Normalize a path relative to a base path.

    Args:
        path (Path): Path to normalize.
        base (Path): Base directory.

    Returns:
        Path: Normalized path.
    """
    return _normalize_path(path, base)


def format_path(path: Path, root: Path) -> str:
    """Return path relative to root when possible.

    Args:
        path (Path): Path to format.
        root (Path): Repository root.

    Returns:
        str: Formatted path.
    """
    return _format_path(path, root)


def normalize_slash_path(value: str) -> str:
    """Return a forward-slash normalized path string.

    Args:
        value (str): Path string.

    Returns:
        str: Normalized path string.
    """
    return value.replace('\\', '/')


def as_list(values: Optional[Iterable[str]]) -> list:
    """Return a list from an optional iterable.

    Args:
        values (Optional[Iterable[str]]): Input values.

    Returns:
        list: List of values.
    """
    if not values:
        return []
    return list(values)


def load_env_file(path: Path) -> Dict[str, str]:
    """Load key-value pairs from a .env file.

    Args:
        path (Path): .env file path.

    Returns:
        Dict[str, str]: Parsed environment mapping.
    """
    values: Dict[str, str] = {}
    if not path.exists():
        return values
    stdlib_values = _load_env_file_stdlib(path)
    if stdlib_values is not None:
        return stdlib_values
    for raw in read_text(path, encoding='utf-8').splitlines():
        line = raw.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        values[key.strip()] = value.strip()
    return values


def resolve_env_file(root: Path, env_file: Optional[str] = None) -> Optional[Path]:
    """Resolve the integration env file path.

    Args:
        root (Path): Repository root.
        env_file (Optional[str]): Explicit env file override.

    Returns:
        Optional[Path]: Resolved env file path.
    """
    if env_file:
        return Path(env_file).expanduser().resolve()
    config_env = root / '.config' / 'env' / 'integration'
    candidate = config_env / '.env.integration.local'
    if candidate.exists():
        return candidate
    candidate = config_env / '.env.integration.example'
    if candidate.exists():
        return candidate
    candidate = root / '.env.integration.local'
    if candidate.exists():
        return candidate
    candidate = root / '.env.integration.example'
    if candidate.exists():
        return candidate
    return None


def ensure_duckdb_path(env: Dict[str, str], root: Path) -> None:
    """Ensure the DuckDB path is resolved and created if needed.

    Args:
        env (Dict[str, str]): Environment mapping to update.
        root (Path): Repository root.
    """
    path = env.get('DI_EFFECT_IT_DUCKDB_PATH')
    if not path:
        return
    duckdb_path = Path(path)
    if not duckdb_path.is_absolute():
        duckdb_path = (root / duckdb_path).resolve()
        env['DI_EFFECT_IT_DUCKDB_PATH'] = str(duckdb_path)
    duckdb_path.parent.mkdir(parents=True, exist_ok=True)
    if duckdb_path.exists():
        return
    try:
        import duckdb  # type: ignore
    except ImportError:
        duckdb_path.touch()
        return
    duckdb.connect(str(duckdb_path)).close()


# ============================================================================
# Helpers
# ============================================================================


def _add_warning_filter(target_env: Dict[str, str]) -> None:
    """Add default warning filters for newer Python versions.

    Args:
        target_env (Dict[str, str]): Environment mapping to update.
    """
    if sys.version_info < (3, 14):
        return
    entry = 'ignore::SyntaxWarning'
    current = target_env.get('PYTHONWARNINGS')
    if not current:
        target_env['PYTHONWARNINGS'] = entry
        return
    if entry in current:
        return
    target_env['PYTHONWARNINGS'] = '{0},{1}'.format(current, entry)


def _configure_pycache_prefix() -> None:
    """Configure pycache prefix."""
    repo = Path(__file__).resolve().parents[2]
    configure_pycache_prefix(repo)
    if hasattr(sys, 'pycache_prefix') and sys.pycache_prefix:
        os.environ.setdefault('PYTHONPYCACHEPREFIX', str(sys.pycache_prefix))


def _needs_hypothesis_override(value: str) -> bool:
    """Return whether hypothesis override is needed.

    Args:
        value (str): Hypothesis storage path value.

    Returns:
        bool: Whether override is needed.
    """
    normalized = value.replace('\\', '/')
    return '/.hypothesis' in normalized or normalized.endswith('.hypothesis')


def _load_env_file_stdlib(path: Path) -> Optional[Dict[str, str]]:
    """Load .env via stdlib helpers when available.

    Args:
        path (Path): .env file path.

    Returns:
        Optional[Dict[str, str]]: Environment mapping when available.
    """
    try:
        from di_effect_stdlib.config.loaders.files import load_env_file_fallback
    except ImportError:
        return None
    return load_env_file_fallback(str(path))
