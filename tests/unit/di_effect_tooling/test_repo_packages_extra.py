"""Extra coverage tests for di_effect_tooling.repo.paths.packages."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.paths.packages import iter_package_dirs
from di_effect_tooling.repo.paths.packages import iter_package_pyprojects
from di_effect_tooling.repo.paths.packages import package_src_paths
from tests._toml import write_toml_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _write_package_topology(root: Path, rows: str) -> None:
    policy_path = root / '.config' / 'tooling' / 'repo' / 'package_metadata.toml'
    write_toml_text_file(
        policy_path,
        '\n'.join(
            [
                '[defaults]',
                'canonical_package = "pkg-a"',
                '',
                rows.strip(),
                '',
            ]
        ),
        ensure_parent=True,
    )


# ============================================================================
# Tests
# ============================================================================


class TestIterPackagePyprojects:
    def test_returns_only_existing_pyprojects(self, tmp_path: Path) -> None:
        pkgs = tmp_path / 'packages'
        pkgs.mkdir()
        (pkgs / 'pkg-a').mkdir()
        (pkgs / 'pkg-a' / 'pyproject.toml').touch()
        (pkgs / 'pkg-b').mkdir()  # no pyproject.toml
        result = list(iter_package_pyprojects(tmp_path))
        assert len(result) == 1
        assert result[0].name == 'pyproject.toml'

    def test_empty_packages_dir(self, tmp_path: Path) -> None:
        pkgs = tmp_path / 'packages'
        pkgs.mkdir()
        result = list(iter_package_pyprojects(tmp_path))
        assert result == []

    def test_missing_packages_dir(self, tmp_path: Path) -> None:
        result = list(iter_package_pyprojects(tmp_path))
        assert result == []

    def test_uses_package_topology_order_when_policy_exists(self, tmp_path: Path) -> None:
        pkgs = tmp_path / 'packages'
        pkgs.mkdir()
        (pkgs / 'pkg-b').mkdir()
        (pkgs / 'pkg-b' / 'pyproject.toml').touch()
        (pkgs / 'pkg-a').mkdir()
        (pkgs / 'pkg-a' / 'pyproject.toml').touch()
        (pkgs / 'pkg-c').mkdir()
        (pkgs / 'pkg-c' / 'pyproject.toml').touch()
        _write_package_topology(
            tmp_path,
            """
[[package]]
name = "pkg-b"
track = "shared"
role = "kernel"
disposition = "keep"
reason = "first kept package"

[[package]]
name = "pkg-a"
track = "shared"
role = "foundation"
disposition = "keep"
reason = "second kept package"
""",
        )

        result = [path.parent.name for path in iter_package_pyprojects(tmp_path)]

        assert result == ['pkg-b', 'pkg-a']


class TestIterPackageDirs:
    def test_filters_non_topology_directories_when_policy_exists(self, tmp_path: Path) -> None:
        pkgs = tmp_path / 'packages'
        pkgs.mkdir()
        (pkgs / 'pkg-b').mkdir()
        (pkgs / 'pkg-a').mkdir()
        (pkgs / 'pkg-retired').mkdir()
        _write_package_topology(
            tmp_path,
            """
[[package]]
name = "pkg-b"
track = "shared"
role = "kernel"
disposition = "keep"
reason = "first kept package"

[[package]]
name = "pkg-retired"
track = "shared"
role = "adapter"
disposition = "fold"
target = "pkg-a"
reason = "retired package"

[[package]]
name = "pkg-a"
track = "shared"
role = "foundation"
disposition = "keep"
reason = "second kept package"
""",
        )

        result = [path.name for path in iter_package_dirs(tmp_path)]

        assert result == ['pkg-b', 'pkg-a']


class TestPackageSrcPaths:
    def test_returns_existing_src_dirs(self, tmp_path: Path) -> None:
        pkgs = tmp_path / 'packages'
        pkgs.mkdir()
        (pkgs / 'pkg-a' / 'src').mkdir(parents=True)
        (pkgs / 'pkg-b').mkdir()  # no src
        result = package_src_paths(tmp_path)
        assert len(result) == 1
        assert result[0].name == 'src'

    def test_uses_package_topology_order_for_src_paths(self, tmp_path: Path) -> None:
        pkgs = tmp_path / 'packages'
        pkgs.mkdir()
        (pkgs / 'pkg-b' / 'src').mkdir(parents=True)
        (pkgs / 'pkg-a' / 'src').mkdir(parents=True)
        (pkgs / 'pkg-retired' / 'src').mkdir(parents=True)
        _write_package_topology(
            tmp_path,
            """
[[package]]
name = "pkg-b"
track = "shared"
role = "kernel"
disposition = "keep"
reason = "first kept package"

[[package]]
name = "pkg-retired"
track = "shared"
role = "adapter"
disposition = "fold"
target = "pkg-a"
reason = "retired package"

[[package]]
name = "pkg-a"
track = "shared"
role = "foundation"
disposition = "keep"
reason = "second kept package"
""",
        )

        result = [path.parent.name for path in package_src_paths(tmp_path)]

        assert result == ['pkg-b', 'pkg-a']
