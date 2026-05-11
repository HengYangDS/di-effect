"""Tests for shared portability-import contract helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.contracts.imports.portability as portability_imports
from tests._factories import write_text_fixture
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_resolve_scan_targets_uses_explicit_package_roots_and_extra_paths(tmp_path: Path) -> None:
    package_src = tmp_path / 'packages' / 'pkg-demo' / 'src'
    extra_dir = tmp_path / '.githooks'
    extra_file = tmp_path / 'conftest.py'
    package_src.mkdir(parents=True, exist_ok=True)
    extra_dir.mkdir(parents=True, exist_ok=True)
    write_text_fixture(extra_file, 'import typing\n')

    targets = portability_imports.resolve_scan_targets(
        tmp_path,
        None,
        package_roots=[package_src],
        extra_paths=('.githooks', 'conftest.py', 'missing.py'),
    )

    assert targets == [
        package_src,
        extra_dir,
        extra_file,
    ]


def test_compute_fingerprint_tracks_package_pyproject_for_directory_targets(
    tmp_path: Path,
) -> None:
    package_dir = tmp_path / 'packages' / 'pkg-demo'
    package_src = package_dir / 'src'
    write_text_fixture(
        package_src / 'pkg_demo' / 'protocols.py',
        'from typing_extensions import Protocol\n',
    )
    pyproject = write_text_fixture(
        package_dir / 'pyproject.toml',
        '\n'.join(
            [
                '[project]',
                'name = "pkg-demo"',
                'version = "0.1.0"',
                'dependencies = ["typing-extensions>=4.0"]',
                '',
            ]
        ),
    )
    script_path = write_text_fixture(
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'commands'
        / 'check_portability_imports.py',
        'print("ok")\n',
    )
    package_targets = [(package_src.resolve(), package_dir.resolve())]

    first = portability_imports.compute_fingerprint(
        tmp_path,
        [package_src],
        package_targets,
        script_path=script_path,
    )

    write_toml_text_file(
        pyproject,
        '\n'.join(
            [
                '[project]',
                'name = "pkg-demo"',
                'version = "0.1.0"',
                'dependencies = []',
                '',
            ]
        ),
    )

    second = portability_imports.compute_fingerprint(
        tmp_path,
        [package_src],
        package_targets,
        script_path=script_path,
    )

    assert first is not None
    assert second is not None
    assert first != second
