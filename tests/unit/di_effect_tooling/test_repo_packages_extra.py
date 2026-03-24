"""Extra coverage tests for di_effect_tooling.repo.packages."""

from __future__ import annotations

from pathlib import Path

from di_effect_tooling.repo.packages import (
    iter_package_dirs,
    iter_package_pyprojects,
    package_src_paths,
)


class TestIterPackagePyprojects:
    def test_returns_only_existing_pyprojects(self, tmp_path: Path) -> None:
        pkgs = tmp_path / "packages"
        pkgs.mkdir()
        (pkgs / "pkg-a").mkdir()
        (pkgs / "pkg-a" / "pyproject.toml").touch()
        (pkgs / "pkg-b").mkdir()  # no pyproject.toml
        result = list(iter_package_pyprojects(tmp_path))
        assert len(result) == 1
        assert result[0].name == "pyproject.toml"

    def test_empty_packages_dir(self, tmp_path: Path) -> None:
        pkgs = tmp_path / "packages"
        pkgs.mkdir()
        result = list(iter_package_pyprojects(tmp_path))
        assert result == []

    def test_missing_packages_dir(self, tmp_path: Path) -> None:
        result = list(iter_package_pyprojects(tmp_path))
        assert result == []


class TestPackageSrcPaths:
    def test_returns_existing_src_dirs(self, tmp_path: Path) -> None:
        pkgs = tmp_path / "packages"
        pkgs.mkdir()
        (pkgs / "pkg-a" / "src").mkdir(parents=True)
        (pkgs / "pkg-b").mkdir()  # no src
        result = package_src_paths(tmp_path)
        assert len(result) == 1
        assert result[0].name == "src"
