"""Tests for local filesystem connector registration."""

# ============================================================================
# Imports
# ============================================================================

import tempfile
from pathlib import Path

from di_effect_data.io.connectors.registration.filesystem.local import register_file_io
from di_effect_data.io.runtime.manager import IOManager

# ============================================================================
# Tests
# ============================================================================


def test_register_file_io_csv_roundtrip() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        base_dir = Path(tmpdir)
        source_path = base_dir / 'orders.csv'
        source_path.write_text('order_id,amount\n1,10.5\n', encoding='utf-8')

        manager = IOManager()
        register_file_io(manager)
        rows = manager.read(
            {
                'source.type': 'file',
                'source.path': str(source_path),
                'source.format': 'csv',
                'source.params': {'infer_types': True},
            }
        )
        assert rows[0]['order_id'] == 1
        assert rows[0]['amount'] == 10.5

        sink_path = base_dir / 'orders_out.csv'
        written = manager.write(
            {
                'sink.type': 'file',
                'sink.path': str(sink_path),
                'sink.format': 'csv',
            },
            rows,
        )
        assert written == 1
        assert sink_path.exists()


def test_file_io_csv_escapechar_roundtrip() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        base_dir = Path(tmpdir)
        sink_path = base_dir / 'escaped.csv'
        rows = [{'order_id': 1, 'note': 'hello,world'}]

        manager = IOManager()
        register_file_io(manager)
        manager.write(
            {
                'sink.type': 'file',
                'sink.path': str(sink_path),
                'sink.format': 'csv',
            },
            rows,
        )
        raw = sink_path.read_text(encoding='utf-8')
        assert 'hello\\,world' in raw

        read_rows = manager.read(
            {
                'source.type': 'file',
                'source.path': str(sink_path),
                'source.format': 'csv',
            }
        )
        assert read_rows[0]['note'] == 'hello,world'
