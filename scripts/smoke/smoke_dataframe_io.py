"""Live smoke test for dataframe IO helpers (env-gated)."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
import tempfile
from pathlib import Path
from typing import Any
from typing import Callable
from typing import Tuple

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._script_utils import build_pythonpath
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)

# ============================================================================
# Helpers
# ============================================================================


def _apply_local_pythonpath() -> None:
    """Apply local pythonpath."""
    root = repo_root()
    for path in build_pythonpath(root).split(os.pathsep):
        if path and path not in sys.path:
            sys.path.insert(0, path)


def _is_enabled() -> bool:
    """Return whether enabled."""
    value = os.getenv('DI_EFFECT_SMOKE_ENABLE', '')
    return value.lower() in ('1', 'true', 'yes', 'on')


def _require(module_proxy, label: str, optional_available: Callable[[Any], bool]) -> Any:
    """Internal helper for require."""
    if not optional_available(module_proxy):
        raise RuntimeError(f'missing optional dependency: {label}')
    return module_proxy.require(label)


def _write_text(path: str, text: str) -> None:
    """Internal helper for write text."""
    with open(path, 'w', encoding='utf-8', newline='\n') as handle:
        handle.write(text)


def _smoke_csv(
    pandas_proxy,
    polars_proxy,
    *,
    create_pandas_frame,
    create_polars_frame,
    read_csv,
    write_csv,
    optional_available: Callable[[Any], bool],
) -> None:
    """Internal helper for smoke csv."""
    if optional_available(pandas_proxy):
        pandas = pandas_proxy.require('pandas')
        frame = create_pandas_frame({'x': [1, 2]}, pandas_module=pandas)
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = os.path.join(tmp, 'data.csv')
            write_csv(frame, csv_path, pandas_module=pandas, index=False)
            _ = read_csv(csv_path, pandas_module=pandas)
        return

    polars = _require(polars_proxy, 'polars', optional_available)
    frame = create_polars_frame({'x': [1, 2]}, polars_module=polars)
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = os.path.join(tmp, 'data.csv')
        write_csv(frame, csv_path, polars_module=polars)
        _ = read_csv(csv_path, polars_module=polars)


def _smoke_parquet_feather(
    arrow_proxy,
    *,
    write_parquet,
    read_parquet,
    write_feather,
    read_feather,
    optional_available: Callable[[Any], bool],
) -> None:
    """Internal helper for smoke parquet feather."""
    arrow = _require(arrow_proxy, 'pyarrow', optional_available)
    table = arrow.Table.from_pydict({'x': [1, 2]})
    with tempfile.TemporaryDirectory() as tmp:
        parquet_path = os.path.join(tmp, 'data.parquet')
        write_parquet(table, parquet_path, arrow_module=arrow)
        _ = read_parquet(parquet_path, arrow_module=arrow)

        feather_path = os.path.join(tmp, 'data.feather')
        write_feather(table, feather_path, arrow_module=arrow)
        _ = read_feather(feather_path, arrow_module=arrow)


def _load_dependencies() -> Tuple[Any, Any, Any, Any, Any, Any, Any, Any, Any, Any]:
    """Load dependencies."""
    _apply_local_pythonpath()
    from di_effect_core.optional import optional
    from di_effect_core.optional import optional_available
    from di_effect_dataframe.frames import create_polars_frame
    from di_effect_dataframe.io import create_pandas_frame
    from di_effect_dataframe.io import read_csv
    from di_effect_dataframe.io import read_feather
    from di_effect_dataframe.io import read_parquet
    from di_effect_dataframe.io import write_csv
    from di_effect_dataframe.io import write_feather
    from di_effect_dataframe.io import write_parquet

    return (
        optional,
        optional_available,
        create_polars_frame,
        create_pandas_frame,
        read_csv,
        read_feather,
        read_parquet,
        write_csv,
        write_feather,
        write_parquet,
    )


def main() -> int:
    if not _is_enabled():
        print('DI_EFFECT_SMOKE_ENABLE not set; skipping dataframe IO smoke.')
        return 0

    (
        optional,
        optional_available,
        create_polars_frame,
        create_pandas_frame,
        read_csv,
        read_feather,
        read_parquet,
        write_csv,
        write_feather,
        write_parquet,
    ) = _load_dependencies()

    pandas = optional('pandas')
    polars = optional('polars')
    arrow = optional('pyarrow')

    _smoke_csv(
        pandas,
        polars,
        create_pandas_frame=create_pandas_frame,
        create_polars_frame=create_polars_frame,
        read_csv=read_csv,
        write_csv=write_csv,
        optional_available=optional_available,
    )
    if optional_available(arrow):
        _smoke_parquet_feather(
            arrow,
            write_parquet=write_parquet,
            read_parquet=read_parquet,
            write_feather=write_feather,
            read_feather=read_feather,
            optional_available=optional_available,
        )
    else:
        _write_text(
            os.path.join(tempfile.gettempdir(), 'di_effect_smoke.txt'),
            'pyarrow missing; skipped parquet/feather',
        )

    print('dataframe IO smoke completed.')
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
