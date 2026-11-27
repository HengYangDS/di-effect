"""File bootstrap helpers for the tick snapshot example."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from pathlib import Path

from di_effect_stdlib.config.loaders.formats.jsonl.lines import jsonl_document_line
from di_effect_stdlib.io.text import write_text
from examples.data_platform.quant._tick_snapshot.constants import SNAPSHOTS_FILENAME
from examples.data_platform.quant._tick_snapshot.constants import TICKS_FILENAME
from examples.data_platform.quant._tick_snapshot.types import Row

# ============================================================================
# Private Helpers
# ============================================================================


def _write_jsonl(path: Path, rows: Iterable[Row]) -> None:
    """Write jsonl."""
    content = "\n".join(jsonl_document_line(row) for row in rows)
    if content:
        content += "\n"
    write_text(path, content, ensure_parent=True)


def _bootstrap_files(base_dir: Path) -> None:
    """Bootstrap files."""
    ticks = [
        {
            "ts": "2024-01-02 09:31:00",
            "symbol": "000001.SZ",
            "price": 10.0,
            "volume": 100,
            "bid": 9.99,
            "ask": 10.01,
        },
        {
            "ts": "2024-01-02 09:31:01",
            "symbol": "000001.SZ",
            "price": 10.02,
            "volume": 200,
            "bid": 10.01,
            "ask": 10.03,
        },
        {
            "ts": "2024-01-02 09:31:00",
            "symbol": "600000.SH",
            "price": 12.0,
            "volume": 150,
            "bid": 11.99,
            "ask": 12.01,
        },
    ]
    snapshots = [
        {"ts": "2024-01-02 09:31:00", "symbol": "000001.SZ", "bid": 9.99, "ask": 10.01},
        {"ts": "2024-01-02 09:31:00", "symbol": "600000.SH", "bid": 11.99, "ask": 12.01},
    ]
    _write_jsonl(base_dir / TICKS_FILENAME, ticks)
    _write_jsonl(base_dir / SNAPSHOTS_FILENAME, snapshots)
