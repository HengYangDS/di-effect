"""Live smoke test for dataframe IO helpers (env-gated)."""

import os
import sys
import tempfile
from pathlib import Path
from typing import Any

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

sys.dont_write_bytecode = True
_PYCACHE_ROOT = SCRIPT_ROOT / 'var' / 'cache' / 'pycache'
if hasattr(sys, 'pycache_prefix') and sys.version_info < (3, 14):
    if sys.pycache_prefix:
        sys.dont_write_bytecode = False
    else:
        try:
            _PYCACHE_ROOT.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        else:
            try:
                sys.pycache_prefix = str(_PYCACHE_ROOT)
            except Exception:
                pass
            else:
                sys.dont_write_bytecode = False


from scripts._shared._script_utils import build_pythonpath  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402


def _apply_local_pythonpath() -> None:
    root = repo_root()
    for path in build_pythonpath(root).split(os.pathsep):
        if path and path not in sys.path:
            sys.path.insert(0, path)


_apply_local_pythonpath()

from di_effect_core.optional import optional  # noqa: E402
from di_effect_core.optional import optional_available  # noqa: E402
from di_effect_dataframe.frames import create_polars_frame  # noqa: E402
from di_effect_dataframe.io import create_pandas_frame  # noqa: E402
from di_effect_dataframe.io import read_csv  # noqa: E402
from di_effect_dataframe.io import read_feather  # noqa: E402
from di_effect_dataframe.io import read_parquet  # noqa: E402
from di_effect_dataframe.io import write_csv  # noqa: E402
from di_effect_dataframe.io import write_feather  # noqa: E402
from di_effect_dataframe.io import write_parquet  # noqa: E402


def _is_enabled() -> bool:
    value = os.getenv('DI_EFFECT_SMOKE_ENABLE', '')
    return value.lower() in ('1', 'true', 'yes', 'on')


def _require(module_proxy, label: str) -> Any:
    if not optional_available(module_proxy):
        raise RuntimeError(f'missing optional dependency: {label}')
    return module_proxy.require(label)


def _write_text(path: str, text: str) -> None:
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(text)


def _smoke_csv(pandas_proxy, polars_proxy) -> None:
    if optional_available(pandas_proxy):
        pandas = pandas_proxy.require('pandas')
        frame = create_pandas_frame({'x': [1, 2]}, pandas_module=pandas)
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = os.path.join(tmp, 'data.csv')
            write_csv(frame, csv_path, pandas_module=pandas, index=False)
            _ = read_csv(csv_path, pandas_module=pandas)
        return

    polars = _require(polars_proxy, 'polars')
    frame = create_polars_frame({'x': [1, 2]}, polars_module=polars)
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = os.path.join(tmp, 'data.csv')
        write_csv(frame, csv_path, polars_module=polars)
        _ = read_csv(csv_path, polars_module=polars)


def _smoke_parquet_feather(arrow_proxy) -> None:
    arrow = _require(arrow_proxy, 'pyarrow')
    table = arrow.Table.from_pydict({'x': [1, 2]})
    with tempfile.TemporaryDirectory() as tmp:
        parquet_path = os.path.join(tmp, 'data.parquet')
        write_parquet(table, parquet_path, arrow_module=arrow)
        _ = read_parquet(parquet_path, arrow_module=arrow)

        feather_path = os.path.join(tmp, 'data.feather')
        write_feather(table, feather_path, arrow_module=arrow)
        _ = read_feather(feather_path, arrow_module=arrow)


def main() -> int:
    if not _is_enabled():
        print('DI_EFFECT_SMOKE_ENABLE not set; skipping dataframe IO smoke.')
        return 0

    pandas = optional('pandas')
    polars = optional('polars')
    arrow = optional('pyarrow')

    _smoke_csv(pandas, polars)
    if optional_available(arrow):
        _smoke_parquet_feather(arrow)
    else:
        _write_text(os.path.join(tempfile.gettempdir(), 'di_effect_smoke.txt'), 'pyarrow missing; skipped parquet/feather')

    print('dataframe IO smoke completed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
