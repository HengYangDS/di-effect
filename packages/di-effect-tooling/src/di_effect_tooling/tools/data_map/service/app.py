"""Data map service (FastAPI)."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Mapping
from pathlib import Path
from typing import Protocol
from typing import cast

# isort: split
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.repo.runtime.entrypoints.bootstrap import bootstrap_repo_paths

# ============================================================================
# Types and Constants
# ============================================================================

_REPO_ROOT = bootstrap_repo_paths()
_DEFAULT_PATH = _REPO_ROOT / 'var' / 'tools' / 'data_map' / 'data_map.json'
FASTAPI_MISSING_MESSAGE = 'fastapi is required to serve the data map API'

# ============================================================================
# Private Helpers
# ============================================================================


class _FastAPIApp(Protocol):
    def get(self, route: str) -> Callable[[object], object]:
        """Return a route decorator."""
        ...


class _FastAPIModule(Protocol):
    FastAPI: Callable[..., _FastAPIApp]


def _load_snapshot() -> Mapping[str, object]:
    configured_path = get_env('DI_EFFECT_DATA_MAP_PATH', default=None)
    path = Path(str(configured_path)) if configured_path else _DEFAULT_PATH
    if not path.exists():
        return {'snapshot_time': None, 'datasets': [], 'lineage': []}
    return load_json_mapping(path)


def _import_fastapi() -> _FastAPIModule:
    import importlib

    return cast('_FastAPIModule', importlib.import_module('fastapi'))


def _build_app() -> object:
    try:
        fastapi = _import_fastapi()
    except ImportError:
        return None
    fastapi_app = fastapi.FastAPI
    built_app = fastapi_app(title='di-effect data map')
    built_app.get('/data-map')(_load_snapshot)
    return built_app


# ============================================================================
# Module State
# ============================================================================

app: object = _build_app()
