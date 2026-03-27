"""Tests for scripts.sync.sync_internal_imports_policy compatibility wrapper."""

from types import SimpleNamespace

from scripts.sync import sync_internal_imports_policy


def test_run_is_a_compatibility_no_op():
    assert sync_internal_imports_policy._run(SimpleNamespace(check=True)) == 0  # noqa: SLF001
    assert sync_internal_imports_policy._run(SimpleNamespace(check=False)) == 0  # noqa: SLF001
