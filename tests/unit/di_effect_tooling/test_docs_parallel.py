"""Tests for di_effect_tooling.docs.runtime.parallel."""

# ============================================================================
# Imports
# ============================================================================

import time
from pathlib import Path

from di_effect_tooling.docs.runtime.parallel import map_doc_files

# ============================================================================
# Tests
# ============================================================================


def test_map_doc_files_preserves_input_order_with_parallel_jobs(tmp_path: Path) -> None:
    files = [
        tmp_path / 'first.md',
        tmp_path / 'second.md',
        tmp_path / 'third.md',
    ]
    delays = {
        'first.md': 0.03,
        'second.md': 0.02,
        'third.md': 0.01,
    }

    def _runner(path: Path) -> str:
        time.sleep(delays[path.name])
        return path.name

    assert map_doc_files(files, runner=_runner, jobs=3, default_max_jobs=8) == [
        'first.md',
        'second.md',
        'third.md',
    ]


def test_map_doc_files_uses_serial_runner_when_worker_count_is_one(tmp_path: Path) -> None:
    files = [
        tmp_path / 'alpha.md',
        tmp_path / 'beta.md',
    ]
    observed = []

    def _runner(path: Path) -> str:
        observed.append(('parallel', path.name))
        return path.name

    def _serial_runner(path: Path) -> str:
        observed.append(('serial', path.name))
        return path.name.upper()

    assert map_doc_files(
        files,
        runner=_runner,
        serial_runner=_serial_runner,
        jobs=1,
        default_max_jobs=8,
    ) == ['ALPHA.MD', 'BETA.MD']
    assert observed == [
        ('serial', 'alpha.md'),
        ('serial', 'beta.md'),
    ]
