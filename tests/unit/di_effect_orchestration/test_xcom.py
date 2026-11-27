"""Tests for di_effect_orchestration.platforms.xcom helpers."""

# ============================================================================
# Imports
# ============================================================================

import os
import time
from pathlib import Path
from typing import NoReturn

import pytest

from di_effect_orchestration.platforms.xcom import cleanup_external_payloads
from di_effect_orchestration.platforms.xcom import externalize_payload
from di_effect_orchestration.platforms.xcom import materialize_payload
from di_effect_orchestration.platforms.xcom import safe_path_component
from di_effect_orchestration.platforms.xcom import xcom_external_dir_from_env
from di_effect_orchestration.platforms.xcom import xcom_max_bytes_from_env
from di_effect_orchestration.platforms.xcom import xcom_ttl_hours_from_env

# ============================================================================
# Tests
# ============================================================================


def test_externalize_small_payload_returns_original(tmp_path: Path) -> None:
    payload = {"ok": True}
    output = externalize_payload(
        payload,
        base_dir=tmp_path,
        key="step",
        run_id="run-1",
        attempt=1,
        max_bytes=1024,
        external_dir=tmp_path / "xcom-root",
    )
    assert output == payload


def test_externalize_primitives_and_existing_ref(tmp_path: Path) -> None:
    assert externalize_payload(1, base_dir=tmp_path, key="k", run_id="r", attempt=1) == 1
    ref = {"__di_effect_ref__": "file", "path": "/tmp/x"}
    output = externalize_payload(ref, base_dir=tmp_path, key="k", run_id="r", attempt=1)
    assert output == ref


def test_externalize_materialize_large_payload(tmp_path: Path) -> None:
    payload = {"text": "x" * 200}
    output = externalize_payload(
        payload,
        base_dir=tmp_path,
        key="step",
        run_id="run-1",
        attempt=2,
        max_bytes=32,
        external_dir=tmp_path / "xcom-root",
    )
    assert isinstance(output, dict)
    assert output.get("__di_effect_ref__") == "file"
    restored = materialize_payload(output)
    assert restored == payload


def test_externalize_payload_pickle_small_returns_original(tmp_path: Path) -> None:
    payload = {"value": {1, 2}}
    output = externalize_payload(
        payload,
        base_dir=tmp_path,
        key="step",
        run_id="run-3",
        attempt=1,
        max_bytes=10_000,
        external_dir=tmp_path / "xcom-root",
    )
    assert output == payload


def test_externalize_payload_uses_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    root = tmp_path / "env-root"
    monkeypatch.setenv("DI_EFFECT_AIRFLOW_XCOM_MAX_BYTES", "512")
    monkeypatch.setenv("DI_EFFECT_AIRFLOW_XCOM_EXTERNAL_DIR", str(root))
    payload = {"text": "x" * 2000}
    output = externalize_payload(
        payload,
        base_dir=tmp_path,
        key="step",
        run_id="run-env",
        attempt=1,
        max_bytes=None,
        external_dir=None,
    )
    assert output.get("__di_effect_ref__") == "file"
    assert root.exists()


def test_materialize_payload_errors(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        materialize_payload(
            {"__di_effect_ref__": "file", "format": "json", "path": str(tmp_path / "missing.json")}
        )


def test_materialize_payload_passthrough() -> None:
    assert materialize_payload(["a", "b"]) == ["a", "b"]
    assert materialize_payload({"value": 1}) == {"value": 1}


def test_materialize_payload_pickle_roundtrip(tmp_path: Path) -> None:
    payload = {"value": {1, 2}}
    output = externalize_payload(
        payload,
        base_dir=tmp_path,
        key="step",
        run_id="run-2",
        attempt=1,
        max_bytes=1,
        external_dir=tmp_path / "xcom-root",
    )
    assert output.get("format") == "pickle"
    assert materialize_payload(output) == payload


def test_cleanup_external_payloads_removes_old_runs(tmp_path: Path) -> None:
    root = tmp_path / "xcom-root"
    current = root / "run_current"
    old = root / "run_old"
    current.mkdir(parents=True, exist_ok=True)
    old.mkdir(parents=True, exist_ok=True)
    past = time.time() - 3 * 3600
    os.utime(old, (past, past))
    removed = cleanup_external_payloads(
        base_dir=tmp_path,
        run_id="run_current",
        ttl_hours=1,
        external_dir=root,
    )
    assert removed == 1
    assert current.exists()
    assert not old.exists()


def test_cleanup_external_payloads_root_missing(tmp_path: Path) -> None:
    removed = cleanup_external_payloads(
        base_dir=tmp_path, run_id="run", ttl_hours=1, external_dir=tmp_path / "missing"
    )
    assert removed == 0


def test_cleanup_external_payloads_skips_recent_and_files(tmp_path: Path) -> None:
    root = tmp_path / "xcom-root"
    root.mkdir(parents=True, exist_ok=True)
    (root / "not_a_dir.txt").write_text("skip", encoding="utf-8")
    recent = root / "recent_run"
    recent.mkdir()
    removed = cleanup_external_payloads(
        base_dir=tmp_path, run_id="current", ttl_hours=1, external_dir=root
    )
    assert removed == 0
    assert recent.exists()


def test_cleanup_external_payloads_ttl_disabled(tmp_path: Path) -> None:
    removed = cleanup_external_payloads(base_dir=tmp_path, run_id="run", ttl_hours=0)
    assert removed == 0


def test_cleanup_external_payloads_ttl_from_env(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    root = tmp_path / "xcom-root"
    root.mkdir(parents=True, exist_ok=True)
    old = root / "run_old"
    old.mkdir(parents=True, exist_ok=True)
    past = time.time() - 3 * 3600
    os.utime(old, (past, past))
    monkeypatch.setenv("DI_EFFECT_AIRFLOW_XCOM_TTL_HOURS", "1")
    removed = cleanup_external_payloads(
        base_dir=tmp_path, run_id="run_current", ttl_hours=None, external_dir=root
    )
    assert removed == 1


def test_xcom_env_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DI_EFFECT_AIRFLOW_XCOM_MAX_BYTES", raising=False)
    monkeypatch.delenv("DI_EFFECT_AIRFLOW_XCOM_TTL_HOURS", raising=False)
    monkeypatch.delenv("DI_EFFECT_AIRFLOW_XCOM_EXTERNAL_DIR", raising=False)
    assert xcom_max_bytes_from_env(default=2048) == 2048
    assert xcom_ttl_hours_from_env(default=2) == 2
    assert xcom_external_dir_from_env() is None


def test_cleanup_external_payloads_external_dir_from_env(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    root = tmp_path / "xcom-root"
    old = root / "run_old"
    old.mkdir(parents=True, exist_ok=True)
    past = time.time() - 3 * 3600
    os.utime(old, (past, past))
    monkeypatch.setenv("DI_EFFECT_AIRFLOW_XCOM_TTL_HOURS", "1")
    monkeypatch.setenv("DI_EFFECT_AIRFLOW_XCOM_EXTERNAL_DIR", str(root))
    removed = cleanup_external_payloads(
        base_dir=tmp_path, run_id="run_current", ttl_hours=None, external_dir=None
    )
    assert removed == 1


def test_cleanup_external_payloads_handles_stat_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    root = tmp_path / "xcom-root"
    bad = root / "bad"
    bad.mkdir(parents=True, exist_ok=True)
    original = Path.stat

    def _stat(self: Path, *args: object, **kwargs: object) -> object:
        if self == bad:
            raise OSError("boom")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "stat", _stat)
    removed = cleanup_external_payloads(
        base_dir=tmp_path, run_id="run_current", ttl_hours=1, external_dir=root
    )
    assert removed == 0


def test_cleanup_external_payloads_handles_entry_stat_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    root = tmp_path / "xcom-root"
    root.mkdir(parents=True, exist_ok=True)
    original_iterdir = Path.iterdir

    class DummyEntry:
        def __init__(self, name: str) -> None:
            self.name = name

        def is_dir(self) -> bool:
            return True

        def stat(self) -> NoReturn:
            raise OSError("boom")

    def _iterdir(self: Path) -> object:
        if self == root:
            return iter([DummyEntry("old")])
        return original_iterdir(self)

    monkeypatch.setattr(Path, "iterdir", _iterdir)
    removed = cleanup_external_payloads(
        base_dir=tmp_path, run_id="run_current", ttl_hours=1, external_dir=root
    )
    assert removed == 0


def test_xcom_env_helpers(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("DI_EFFECT_AIRFLOW_XCOM_MAX_BYTES", "bad")
    assert xcom_max_bytes_from_env(default=2048) == 2048
    monkeypatch.setenv("DI_EFFECT_AIRFLOW_XCOM_MAX_BYTES", "512")
    assert xcom_max_bytes_from_env(default=2048) == 1024

    monkeypatch.setenv("DI_EFFECT_AIRFLOW_XCOM_TTL_HOURS", "bad")
    assert xcom_ttl_hours_from_env(default=2) == 2
    monkeypatch.setenv("DI_EFFECT_AIRFLOW_XCOM_TTL_HOURS", "-1")
    assert xcom_ttl_hours_from_env(default=2) == 0

    monkeypatch.setenv("DI_EFFECT_AIRFLOW_XCOM_EXTERNAL_DIR", str(tmp_path))
    assert xcom_external_dir_from_env() == tmp_path


def test_safe_path_component() -> None:
    assert safe_path_component("  demo/run  ") == "demo_run"
    assert safe_path_component("") == "unknown"
