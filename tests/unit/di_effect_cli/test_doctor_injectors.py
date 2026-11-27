"""Tests for the console entry and doctor injector loading."""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
import sys
from pathlib import Path

import pytest

import di_effect_cli.doctor.__main__ as doctor_main_module
import di_effect_cli.doctor.runtime.injectors as injectors
from di_effect_core.injector.variants.core import Injector
from tests._namespace import module_double
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_doctor_main_runs_the_app_on_process_arguments(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}

    def _run_app(app: object, argv: object) -> int:
        calls["app"] = app
        calls["argv"] = argv
        return 17

    monkeypatch.setattr(doctor_main_module, "build_app", lambda: "APP")
    monkeypatch.setattr(doctor_main_module, "run_app", _run_app)
    monkeypatch.setattr(sys, "argv", ["di-effect", "doctor", "plan"])

    assert doctor_main_module.main() == 17
    assert calls == {"app": "APP", "argv": ["doctor", "plan"]}


def test_installed_cli_keeps_its_package_in_another_checkout(tmp_path: Path) -> None:
    """Use installed code without bytecode writes or working-directory commands."""
    (tmp_path / ".git").mkdir()
    (tmp_path / "packages").mkdir()
    (tmp_path / ".config" / "tooling").mkdir(parents=True)
    write_toml_text_file(tmp_path / "pyproject.toml", '[project]\nname = "other-checkout"\n')
    uninstalled_command = tmp_path / "di-effect"
    uninstalled_command.write_text("Not an installed package entrypoint.\n", encoding="utf-8")
    uninstalled_command.chmod(0o755)
    environment = os.environ.copy()
    environment.pop("PYTHONPATH", None)
    bytecode_cache = tmp_path / "bytecode"
    result = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            "-X",
            f"pycache_prefix={bytecode_cache}",
            "-m",
            "di_effect_cli.doctor",
            "--help",
        ],
        cwd=tmp_path,
        env=environment,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "Usage:" in result.stdout
    assert not bytecode_cache.exists()


def test_load_injector_invalid_format() -> None:
    with pytest.raises(ValueError, match="factory must be in module:attribute format"):
        injectors.load_injector("invalid")


def test_load_injector_default() -> None:
    injector = injectors.load_injector(None)
    assert isinstance(injector, Injector)


def test_load_injector_accepts_injector_like_return(monkeypatch: pytest.MonkeyPatch) -> None:
    module = module_double("doctor_factory_module_like")

    class Graph:
        pass

    class InjectorLike:
        dependency_graph = Graph()

        def diagnostics(self) -> object:
            return {}

        def plan_cache_prune(self, *, strict: object = False) -> object:
            return {"strict": strict}

        def plan_cache_snapshot(self) -> object:
            return {"plans": []}

    def build() -> object:
        return InjectorLike()

    module.build = build
    monkeypatch.setitem(sys.modules, "doctor_factory_module_like", module)

    injector = injectors.load_injector("doctor_factory_module_like:build")

    assert isinstance(injector, InjectorLike)


def test_load_injector_requires_callable(monkeypatch: pytest.MonkeyPatch) -> None:
    module = module_double("doctor_factory_module")
    module.build = object()
    monkeypatch.setitem(sys.modules, "doctor_factory_module", module)
    with pytest.raises(TypeError):
        injectors.load_injector("doctor_factory_module:build")


def test_load_injector_requires_injector_return(monkeypatch: pytest.MonkeyPatch) -> None:
    module = module_double("doctor_factory_module_return")

    def build() -> object:
        return object()

    module.build = build
    monkeypatch.setitem(sys.modules, "doctor_factory_module_return", module)
    with pytest.raises(TypeError):
        injectors.load_injector("doctor_factory_module_return:build")
