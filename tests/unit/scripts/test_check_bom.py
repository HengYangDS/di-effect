"""Tests for scripts.checks.check_bom."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_bom as module

# ============================================================================
# Tests
# ============================================================================


def test_defaults_come_from_policy():
    assert module.CACHE_ENV == module.BOM_CACHE_ENABLE_ENV
    assert module.CACHE_PATH_ENV == module.BOM_CACHE_PATH_ENV
    assert module.DEFAULT_CACHE_PATH.as_posix() == module.BOM_DEFAULT_CACHE_PATH
    assert module.CACHE_VERSION == module.BOM_CACHE_VERSION


def test_resolve_cache_path_uses_policy_default(tmp_path: Path, monkeypatch):
    monkeypatch.delenv(module.CACHE_PATH_ENV, raising=False)
    cache_path = module._resolve_cache_path(tmp_path)  # noqa: SLF001
    assert cache_path == (tmp_path / module.BOM_DEFAULT_CACHE_PATH).resolve()


def test_compute_fingerprint_is_deterministic(tmp_path: Path):
    file_a = tmp_path / 'a.py'
    file_b = tmp_path / 'b.py'
    file_a.write_text('print(1)\n', encoding='utf-8')
    file_b.write_text('print(2)\n', encoding='utf-8')

    first = module._compute_fingerprint([file_a, file_b])  # noqa: SLF001
    second = module._compute_fingerprint([file_b, file_a])  # noqa: SLF001

    assert first == second
