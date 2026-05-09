"""Tests for tracked release version bumps."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Sequence

import pytest

import di_effect_tooling.docs.release.bump as module
import di_effect_tooling.repo.package.release_history as release_history_module
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.command_kernel import assert_main_delegates_to_run_app
from tests.unit.di_effect_tooling.support.command_kernel import (
    assert_run_prepares_cli_args_before_dispatch,
)
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines
from tests.unit.di_effect_tooling.support.reporting import silence_emit_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _write_pyproject(
    path: Path,
    *,
    name: str,
    version: str,
    dependencies: Sequence[str] = (),
    optional_dependencies: Optional[Dict[str, Sequence[str]]] = None,
) -> None:
    """Write one minimal pyproject file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        '[project]',
        f'name = "{name}"',
        f'version = "{version}"',
    ]
    if dependencies:
        lines.append('dependencies = [')
        lines.extend(f'  "{dependency}",' for dependency in dependencies)
        lines.append(']')
    if optional_dependencies:
        lines.append('[project.optional-dependencies]')
        for group_name, requirements in optional_dependencies.items():
            lines.append(f'{group_name} = [')
            lines.extend(f'  "{requirement}",' for requirement in requirements)
            lines.append(']')
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def _package_record(
    root: Path,
    directory_name: str,
    package_name: str,
    *,
    version: str,
    dependencies: Sequence[str] = (),
    optional_dependencies: Optional[Dict[str, Sequence[str]]] = None,
) -> PackageRecord:
    """Return one tracked package record backed by a minimal pyproject."""
    pyproject_path = root / 'packages' / directory_name / 'pyproject.toml'
    _write_pyproject(
        pyproject_path,
        name=package_name,
        version=version,
        dependencies=dependencies,
        optional_dependencies=optional_dependencies,
    )
    project: Dict[str, object] = {'name': package_name, 'version': version}
    if dependencies:
        project['dependencies'] = list(dependencies)
    if optional_dependencies:
        project['optional-dependencies'] = {
            group_name: list(requirements)
            for group_name, requirements in optional_dependencies.items()
        }
    return PackageRecord(
        name=package_name,
        directory=pyproject_path.parent,
        pyproject_path=pyproject_path,
        project=project,
        data={'project': project},
    )


def _write_root_pyproject(root: Path, *, version: str) -> None:
    """Write one minimal repo-root pyproject."""
    _write_pyproject(root / 'pyproject.toml', name='di-effect', version=version)


def _write_changelog(root: Path, *, versions: object = ()) -> None:
    """Write one minimal release changelog surface."""
    changelog = root / 'docs' / 'operations' / 'release' / 'CHANGELOG.md'
    changelog.parent.mkdir(parents=True, exist_ok=True)
    lines = ['# Changelog', '', '## [Unreleased]', '']
    for version in versions:
        lines.extend(
            [
                f'## [{version}] - 2026-04-18',
                '',
                f'### {release_history_module.PACKAGE_RELEASE_HISTORY_SUMMARY_HEADING}',
                '',
            ]
        )
    changelog.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def _configure_repo(monkeypatch: pytest.MonkeyPatch, root: Path, package_records: object) -> None:
    """Point the module helpers at one temporary repository."""
    canonical_package = next(
        package for package in package_records if package.name == 'di-effect-core'
    )
    ordered_packages = [canonical_package]
    ordered_packages.extend(
        package
        for package in sorted(package_records, key=lambda item: item.name)
        if package.pyproject_path != canonical_package.pyproject_path
    )
    monkeypatch.setattr(module, 'repo_root', lambda: root)
    monkeypatch.setattr(
        module,
        'package_records',
        lambda _root: (tuple(ordered_packages), canonical_package.pyproject_path),
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_dry_run_reports_bump_plan(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _write_root_pyproject(tmp_path, version='0.3.0')
    _write_changelog(tmp_path)
    core_package = _package_record(
        tmp_path,
        'di-effect-core',
        'di-effect-core',
        version='0.3.1',
    )
    compat_package = _package_record(
        tmp_path,
        'compat-local',
        'di-effect-compat',
        version='0.3.1',
    )
    _configure_repo(monkeypatch, tmp_path, [compat_package, core_package])
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            target='patch',
            update_root=True,
            allow_downgrade=False,
            dry_run=True,
        )
    )

    assert code == 0
    assert messages == [
        'DRY RUN: release bump v0.3.1 -> v0.3.2.',
        '- packages/di-effect-core/pyproject.toml: 0.3.1 -> 0.3.2',
        '- packages/compat-local/pyproject.toml: 0.3.1 -> 0.3.2',
        '- pyproject.toml: 0.3.0 -> 0.3.2',
        f'Next: add {release_history_module.PACKAGE_RELEASE_HISTORY_CHANGELOG_PATH} release section for 0.3.2, then run '
        'di-effect docs release prepare 0.3.2.',
    ]


def test_run_updates_packages_and_root(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _write_root_pyproject(tmp_path, version='0.3.0')
    _write_changelog(tmp_path, versions=('0.4.0',))
    core_package = _package_record(
        tmp_path,
        'di-effect-core',
        'di-effect-core',
        version='0.3.1',
    )
    compat_package = _package_record(
        tmp_path,
        'compat-local',
        'di-effect-compat',
        version='0.3.1',
    )
    _configure_repo(monkeypatch, tmp_path, [compat_package, core_package])
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            target='0.4.0',
            update_root=True,
            allow_downgrade=False,
            dry_run=False,
        )
    )

    assert code == 0
    assert module.read_project_version(core_package.pyproject_path) == '0.4.0'
    assert module.read_project_version(compat_package.pyproject_path) == '0.4.0'
    assert module.read_project_version(tmp_path / 'pyproject.toml') == '0.4.0'
    assert messages == [
        'Bumping tracked release version v0.3.1 -> v0.4.0.',
        'Updated packages/di-effect-core/pyproject.toml: 0.3.1 -> 0.4.0',
        'Updated packages/compat-local/pyproject.toml: 0.3.1 -> 0.4.0',
        'Updated pyproject.toml: 0.3.0 -> 0.4.0',
        'Next: run di-effect docs release prepare 0.4.0.',
    ]


def test_run_aligns_root_without_rebumping_canonical_version(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _write_root_pyproject(tmp_path, version='0.3.0')
    _write_changelog(tmp_path, versions=('0.3.1',))
    core_package = _package_record(
        tmp_path,
        'di-effect-core',
        'di-effect-core',
        version='0.3.1',
    )
    compat_package = _package_record(
        tmp_path,
        'compat-local',
        'di-effect-compat',
        version='0.3.1',
    )
    _configure_repo(monkeypatch, tmp_path, [compat_package, core_package])
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            target='0.3.1',
            update_root=True,
            allow_downgrade=False,
            dry_run=False,
        )
    )

    assert code == 0
    assert module.read_project_version(core_package.pyproject_path) == '0.3.1'
    assert module.read_project_version(compat_package.pyproject_path) == '0.3.1'
    assert module.read_project_version(tmp_path / 'pyproject.toml') == '0.3.1'
    assert messages == [
        'Aligning tracked release version to v0.3.1.',
        'Updated pyproject.toml: 0.3.0 -> 0.3.1',
        'Next: run di-effect docs release prepare 0.3.1.',
    ]


def test_run_aligns_internal_dependency_floors_and_regenerates_requirements(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _write_root_pyproject(tmp_path, version='0.3.1')
    _write_changelog(tmp_path, versions=('0.4.0',))
    core_package = _package_record(
        tmp_path,
        'di-effect-core',
        'di-effect-core',
        version='0.3.1',
    )
    cli_package = _package_record(
        tmp_path,
        'cli-local',
        'di-effect-cli',
        version='0.3.1',
        dependencies=('di-effect-core>=0.3.1', 'attrs>=24'),
        optional_dependencies={'observability': ('di-effect-core[graph]>=0.3.1',)},
    )
    requirements_path = tmp_path / 'packages' / 'cli-local' / 'requirements.txt'
    requirements_path.write_text('# stale\n', encoding='utf-8')
    _configure_repo(monkeypatch, tmp_path, [cli_package, core_package])
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            target='0.4.0',
            update_root=False,
            allow_downgrade=False,
            dry_run=False,
        )
    )

    assert code == 0
    pyproject_text = cli_package.pyproject_path.read_text(encoding='utf-8')
    requirements_text = requirements_path.read_text(encoding='utf-8')
    assert module.read_project_version(core_package.pyproject_path) == '0.4.0'
    assert module.read_project_version(cli_package.pyproject_path) == '0.4.0'
    assert '"di-effect-core>=0.4.0",' in pyproject_text
    assert '"di-effect-core[graph]>=0.4.0",' in pyproject_text
    assert 'di-effect-core>=0.4.0' in requirements_text
    assert 'di-effect-core>=0.3.1' not in requirements_text
    assert 'attrs>=24' in requirements_text
    assert messages == [
        'Bumping tracked release version v0.3.1 -> v0.4.0.',
        'Updated packages/di-effect-core/pyproject.toml: 0.3.1 -> 0.4.0',
        'Updated packages/cli-local/pyproject.toml: 0.3.1 -> 0.4.0',
        'Updated packages/cli-local/pyproject.toml: aligned 2 internal dependency floors to >=0.4.0',
        'Updated packages/cli-local/requirements.txt: regenerated from project.dependencies',
        'Next: run di-effect docs release prepare 0.4.0.',
    ]


def test_run_writes_package_updates_via_shared_text_helper(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _write_root_pyproject(tmp_path, version='0.3.1')
    _write_changelog(tmp_path, versions=('0.4.0',))
    core_package = _package_record(
        tmp_path,
        'di-effect-core',
        'di-effect-core',
        version='0.3.1',
    )
    cli_package = _package_record(
        tmp_path,
        'cli-local',
        'di-effect-cli',
        version='0.3.1',
        dependencies=('di-effect-core>=0.3.1',),
    )
    requirements_path = tmp_path / 'packages' / 'cli-local' / 'requirements.txt'
    captured = []

    def _fake_write_text_path(path: object, content: object, **kwargs: object) -> object:  # noqa: ANN001
        captured.append((path, content, kwargs))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
        return path

    _configure_repo(monkeypatch, tmp_path, [cli_package, core_package])
    monkeypatch.setattr(module, 'write_text_path', _fake_write_text_path)
    silence_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            target='0.4.0',
            update_root=False,
            allow_downgrade=False,
            dry_run=False,
        )
    )

    assert code == 0
    assert [(path, kwargs) for path, _content, kwargs in captured] == [
        (core_package.pyproject_path, {'encoding': 'utf-8', 'newline': '\n'}),
        (cli_package.pyproject_path, {'encoding': 'utf-8', 'newline': '\n'}),
        (requirements_path, {'encoding': 'utf-8', 'newline': '\n'}),
    ]
    assert 'version = "0.4.0"' in captured[0][1]
    assert 'version = "0.4.0"' in captured[1][1]
    assert 'di-effect-core>=0.4.0' in captured[2][1]


def test_run_skips_root_when_requested(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _write_root_pyproject(tmp_path, version='0.3.0')
    _write_changelog(tmp_path)
    core_package = _package_record(
        tmp_path,
        'di-effect-core',
        'di-effect-core',
        version='0.3.1',
    )
    compat_package = _package_record(
        tmp_path,
        'compat-local',
        'di-effect-compat',
        version='0.3.1',
    )
    _configure_repo(monkeypatch, tmp_path, [compat_package, core_package])

    code = module._run(  # noqa: SLF001
        TestNamespace(
            target='0.3.2',
            update_root=False,
            allow_downgrade=False,
            dry_run=False,
        )
    )

    assert code == 0
    assert module.read_project_version(core_package.pyproject_path) == '0.3.2'
    assert module.read_project_version(compat_package.pyproject_path) == '0.3.2'
    assert module.read_project_version(tmp_path / 'pyproject.toml') == '0.3.0'


def test_run_rejects_unalignable_internal_dependency_floor(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    core_package = _package_record(
        tmp_path,
        'di-effect-core',
        'di-effect-core',
        version='0.3.1',
    )
    cli_package = _package_record(
        tmp_path,
        'cli-local',
        'di-effect-cli',
        version='0.3.1',
        dependencies=('di-effect-core==0.3.1',),
    )
    _configure_repo(monkeypatch, tmp_path, [cli_package, core_package])

    with pytest.raises(module.CLIError) as exc_info:
        module._run(  # noqa: SLF001
            TestNamespace(
                target='0.4.0',
                update_root=False,
                allow_downgrade=False,
                dry_run=False,
            )
        )

    assert exc_info.value.exit_code == 2
    assert str(exc_info.value) == (
        "packages/cli-local/pyproject.toml: internal dependency 'di-effect-core==0.3.1' "
        'must declare a direct >=X.Y.Z floor for release bump alignment'
    )


def test_run_refuses_downgrade_without_override(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _write_root_pyproject(tmp_path, version='0.3.0')
    core_package = _package_record(
        tmp_path,
        'di-effect-core',
        'di-effect-core',
        version='0.3.1',
    )
    _configure_repo(monkeypatch, tmp_path, [core_package])

    with pytest.raises(module.CLIError) as exc_info:
        module._run(  # noqa: SLF001
            TestNamespace(
                target='0.3.0',
                update_root=True,
                allow_downgrade=False,
                dry_run=False,
            )
        )

    assert exc_info.value.exit_code == 2
    assert (
        str(exc_info.value) == 'target version 0.3.0 is older than current canonical version 0.3.1'
    )


def test_run_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_run_prepares_cli_args_before_dispatch(
        monkeypatch,
        module,
        run_kwargs={
            'target': 'patch',
            'update_root': False,
            'allow_downgrade': True,
            'dry_run': True,
        },
        expected_fields={
            'target': 'patch',
            'update_root': False,
            'allow_downgrade': True,
            'dry_run': True,
        },
    )


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)
