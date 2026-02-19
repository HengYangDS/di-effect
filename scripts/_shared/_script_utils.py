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

from ._bootstrap import configure_pycache_prefix

# ============================================================================
# Helpers
# ============================================================================


def _configure_pycache_prefix() -> None:
    """Internal helper for configure pycache prefix."""
    repo = Path(__file__).resolve().parents[2]
    configure_pycache_prefix(repo)
    if hasattr(sys, 'pycache_prefix') and sys.pycache_prefix:
        os.environ.setdefault('PYTHONPYCACHEPREFIX', str(sys.pycache_prefix))


def _needs_benchmark_override(value: str) -> bool:
    """Return whether benchmark override."""
    normalized = value.replace('\\', '/')
    return '/.benchmarks' in normalized or normalized.endswith('.benchmarks')


def _needs_hypothesis_override(value: str) -> bool:
    """Return whether hypothesis override."""
    normalized = value.replace('\\', '/')
    return '/.hypothesis' in normalized or normalized.endswith('.hypothesis')


def _benchmark_storage_value(path: Path) -> str:
    return str(path)


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def package_src_paths(root: Optional[Path] = None) -> List[Path]:
    base = root or repo_root()
    packages_dir = base / 'packages'
    if not packages_dir.exists():
        return []
    paths: List[Path] = []
    for entry in sorted(packages_dir.iterdir()):
        if not entry.is_dir():
            continue
        src = entry / 'src'
        if src.is_dir():
            paths.append(src)
    return paths


def build_pythonpath(root: Optional[Path] = None, include_root: bool = True) -> str:
    base = root or repo_root()
    paths = []
    if include_root:
        paths.append(base)
    for src_path in package_src_paths(base):
        paths.append(src_path)
    return os.pathsep.join(str(path) for path in paths)


def apply_pythonpath(
    env: Optional[Dict[str, str]] = None, root: Optional[Path] = None
) -> Dict[str, str]:
    _configure_pycache_prefix()
    target_env = dict(env or os.environ)
    base = root or repo_root()
    target_env['PYTHONPATH'] = build_pythonpath(base)
    target_env.setdefault('PYTHONDONTWRITEBYTECODE', '1')
    pycache_root = base / 'var' / 'cache' / 'pycache'
    pycache_root.mkdir(parents=True, exist_ok=True)
    target_env.setdefault('PYTHONPYCACHEPREFIX', str(pycache_root))
    if hasattr(sys, 'pycache_prefix') and not sys.pycache_prefix:
        with suppress(AttributeError, TypeError, ValueError):
            sys.pycache_prefix = str(pycache_root)
    benchmark_root = base / 'var' / 'benchmarks'
    benchmark_root.mkdir(parents=True, exist_ok=True)
    current_storage = target_env.get('PYTEST_BENCHMARK_STORAGE')
    if not current_storage or _needs_benchmark_override(current_storage):
        target_env['PYTEST_BENCHMARK_STORAGE'] = _benchmark_storage_value(benchmark_root)
    hypothesis_root = base / 'var' / 'cache' / 'hypothesis'
    hypothesis_root.mkdir(parents=True, exist_ok=True)
    current_hypothesis = target_env.get('HYPOTHESIS_STORAGE_DIRECTORY')
    if not current_hypothesis or _needs_hypothesis_override(current_hypothesis):
        target_env['HYPOTHESIS_STORAGE_DIRECTORY'] = str(hypothesis_root)
    return target_env


def normalize_path(path: Path, base: Path) -> Path:
    expanded = path.expanduser()
    if expanded.is_absolute():
        return expanded
    return base / expanded


def as_list(values: Optional[Iterable[str]]) -> list:
    if not values:
        return []
    return list(values)


def parse_requirement_name(requirement: str) -> Optional[str]:
    base = requirement.split(';', 1)[0].strip()
    if not base:
        return None
    name = base.split('[', 1)[0].strip()
    for sep in ('==', '>=', '<=', '!=', '~=', '<', '>'):
        if sep in name:
            name = name.split(sep, 1)[0].strip()
            break
    return name.lower() if name else None


def load_env_file(path: Path) -> Dict[str, str]:
    values: Dict[str, str] = {}
    if not path.exists():
        return values
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        values[key.strip()] = value.strip()
    return values


def resolve_env_file(root: Path, env_file: Optional[str] = None) -> Optional[Path]:
    if env_file:
        return Path(env_file).expanduser().resolve()
    candidate = root / '.env.integration.local'
    if candidate.exists():
        return candidate
    candidate = root / '.env.integration.example'
    if candidate.exists():
        return candidate
    return None


def ensure_duckdb_path(env: Dict[str, str], root: Path) -> None:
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
