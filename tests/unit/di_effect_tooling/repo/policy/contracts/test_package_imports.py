"""Tests for shared package-import contract helpers."""

# ============================================================================
# Imports
# ============================================================================

import inspect
from pathlib import Path

import di_effect_tooling.repo.policy.contracts.imports.packages as package_imports
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.metadata.package import collect_package_records_or_raise
from di_effect_tooling.repo.package.boundaries.imports import discovery as import_discovery
from di_effect_tooling.repo.package.boundaries.imports.discovery import collect_imports_from_text
from tests._toml import write_toml_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    write_text(path, content, encoding='utf-8')
    return path


def _seed_package(tmp_path: Path, package_name: str, source_text: str) -> Path:
    package_dir = tmp_path / 'packages' / package_name
    module_name = package_name.replace('di-effect-', 'di_effect_').replace('-', '_')
    write_toml_text_file(
        package_dir / 'pyproject.toml',
        '\n'.join(
            [
                '[project]',
                f'name = "{package_name}"',
                'version = "0.1.0"',
                'dependencies = []',
                '',
            ]
        ),
        ensure_parent=True,
    )
    write_text(
        package_dir / 'src' / module_name / '__init__.py',
        source_text,
        encoding='utf-8',
        ensure_parent=True,
    )
    return package_dir


# ============================================================================
# Tests
# ============================================================================


def test_resolve_selected_package_records_maps_source_and_pyproject_paths_once(
    tmp_path: Path,
) -> None:
    package_dir = _seed_package(tmp_path, 'di-effect-cli', 'import di_effect_tooling\n')
    package_records = collect_package_records_or_raise(root=tmp_path)

    resolved = package_imports.resolve_selected_package_records(
        tmp_path,
        package_records,
        [
            Path('packages/di-effect-cli/pyproject.toml'),
            Path('packages/di-effect-cli/src/di_effect_cli/__init__.py'),
        ],
    )

    assert [package.directory for package in resolved] == [package_dir]


def test_compute_fingerprint_tracks_package_pyproject_and_sources(tmp_path: Path) -> None:
    package_dir = _seed_package(tmp_path, 'di-effect-cli', 'print("ok")\n')
    pyproject = package_dir / 'pyproject.toml'
    script_path = _write(
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'package'
        / 'cli'
        / 'boundaries'
        / 'imports.py',
        'print("ok")\n',
    )

    first = package_imports.compute_fingerprint(
        tmp_path,
        [package_dir],
        script_path=script_path,
    )

    write_toml_text_file(
        pyproject,
        '\n'.join(
            [
                '[project]',
                'name = "di-effect-cli"',
                'version = "0.2.0"',
                'dependencies = []',
                '',
            ]
        ),
    )

    second = package_imports.compute_fingerprint(
        tmp_path,
        [package_dir],
        script_path=script_path,
    )

    assert first is not None
    assert second is not None
    assert first != second


def test_compute_fingerprint_tracks_assembly_dependency_contract_policy(
    tmp_path: Path,
) -> None:
    package_dir = _seed_package(tmp_path, 'di-effect-cli', 'print("ok")\n')
    policy_path = tmp_path / '.config' / 'tooling' / 'repo' / 'assembly_dependency_contracts.toml'
    write_toml_text_file(
        policy_path,
        '[[assembly]]\nassembly = "cli"\nallowed_dependency_ids = []\n',
        ensure_parent=True,
    )

    first = package_imports.compute_fingerprint(tmp_path, [package_dir])

    write_toml_text_file(
        policy_path,
        '[[assembly]]\nassembly = "cli"\nallowed_dependency_ids = ["pkg:data"]\n',
    )

    second = package_imports.compute_fingerprint(tmp_path, [package_dir])

    assert first is not None
    assert second is not None
    assert first != second


def test_collect_imports_from_text_tracks_optional_catalog_internal_dependencies() -> None:
    text = '\n'.join(
        [
            'from di_effect_core.optional.catalog import ecosystem_optional_dependency_descriptor',
            '',
            'DEPENDENCY = ecosystem_optional_dependency_descriptor(',
            "    'di-effect-stdlib',",
            "    dependency_id='stdlib-logging',",
            ')',
            '',
        ]
    )

    assert collect_imports_from_text(text) == {'di-effect-core', 'di-effect-stdlib'}


def test_package_import_literal_helper_uses_python312_ast_shape() -> None:
    source = inspect.getsource(import_discovery._string_literal_value)  # noqa: SLF001

    assert 'ast.Constant' in source
    assert "getattr(node, 's'" not in source
