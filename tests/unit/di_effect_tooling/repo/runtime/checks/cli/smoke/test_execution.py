"""Tests for CLI smoke execution helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Tuple

import di_effect_tooling.repo.runtime.checks.cli.smoke.execution as module
from di_effect_tooling.cli.metadata.inventory.entry import CliEntry
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_should_check_version_rejects_value_option() -> None:
    output = """
    Options
      --version               TEXT  Resource version.
      --help                        Show this message and exit.
    """

    assert module._should_check_version(output) is False  # noqa: SLF001


def test_should_check_version_accepts_standalone_flag() -> None:
    output = """
    Options
      --version                     Show version and exit.
      --help                        Show this message and exit.
    """

    assert module._should_check_version(output) is True  # noqa: SLF001


def test_should_check_version_rejects_boolean_pair() -> None:
    output = """
    Options
      --version           --no-version  Enable or disable version checks.
    """

    assert module._should_check_version(output) is False  # noqa: SLF001


def test_default_jobs_large_scope_uses_mixed_startup_worker_count(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setattr(module.os, 'cpu_count', lambda: 18)

    assert module._default_jobs(333) == 24  # noqa: SLF001


def test_default_jobs_small_scope_keeps_small_cap(monkeypatch) -> None:  # noqa: ANN001
    monkeypatch.setattr(module.os, 'cpu_count', lambda: 18)

    assert module._default_jobs(7) == 4  # noqa: SLF001


def test_check_entries_records_worker_telemetry(monkeypatch, tmp_path) -> None:  # noqa: ANN001
    entry = CliEntry(command='di-effect demo', purpose='demo', source='unit')
    observed: Dict[str, int] = {}

    def _map_ordered_tasks(
        entries: Iterable[CliEntry],
        *,
        runner: Callable[[CliEntry], Any],
        workers: int,
    ) -> List[Any]:
        observed['workers'] = workers
        return [runner(item) for item in entries]

    def _check_entry(
        entry: CliEntry,
        **_kwargs: object,
    ) -> Tuple[List[object], List[object], Dict[str, object]]:
        return [], [], module._timing(entry)  # noqa: SLF001

    monkeypatch.setattr(module, 'map_ordered_tasks', _map_ordered_tasks)
    monkeypatch.setattr(module, '_check_entry', _check_entry)

    failures, logs, timings = module.check_entries(
        [entry],
        env={},
        root=tmp_path,
        args=TestNamespace(verbose=False, timeout=None, check_version=True),
        jobs=3,
        cache_entries=None,
        use_cache=False,
    )

    assert failures == []
    assert logs == []
    assert observed == {'workers': 3}
    assert timings == [{'command': 'di-effect demo', 'source': 'unit', 'calls': [], 'workers': 3}]
