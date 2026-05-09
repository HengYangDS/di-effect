"""Tests for di_effect_tooling.cli.metadata.package."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.metadata.package as module
from di_effect_tooling.repo.package.inventory.records import PackageRecord

# ============================================================================
# Private Helpers
# ============================================================================


def _package_record(root: Path, directory_name: str, package_name: str) -> PackageRecord:
    """Return one minimal package record."""
    package_dir = root / 'packages' / directory_name
    pyproject_path = package_dir / 'pyproject.toml'
    project = {'name': package_name}
    return PackageRecord(
        name=package_name,
        directory=package_dir,
        pyproject_path=pyproject_path,
        project=project,
        data={'project': project},
    )


# ============================================================================
# Tests
# ============================================================================


def test_collect_package_records_or_emit_check_error_returns_records(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    package = _package_record(tmp_path, 'pkg-demo', 'pkg-demo')

    monkeypatch.setattr(
        module,
        'collect_package_records_strict',
        lambda root=None: [package],  # noqa: ARG005
    )

    records = module.collect_package_records_or_emit_check_error(
        'Package metadata consistency',
        root=tmp_path,
    )

    assert records == [package]


def test_collect_package_records_or_raise_returns_records(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    package = _package_record(tmp_path, 'pkg-demo', 'pkg-demo')

    monkeypatch.setattr(
        module,
        'collect_package_records_strict',
        lambda root=None: [package],  # noqa: ARG005
    )

    records = module.collect_package_records_or_raise(root=tmp_path)

    assert records == [package]


def test_collect_package_records_or_emit_check_error_emits_error_and_returns_none(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    events = []

    monkeypatch.setattr(
        module,
        'collect_package_records_strict',
        lambda root=None: (_ for _ in ()).throw(  # noqa: ARG005
            ValueError('packages/pkg-demo/pyproject.toml: missing [project] table')
        ),
    )
    monkeypatch.setattr(
        module,
        'emit_check_error',
        lambda title, **kwargs: events.append((title, kwargs)),
    )

    records = module.collect_package_records_or_emit_check_error(
        'Package metadata consistency',
        root=tmp_path,
    )

    assert records is None
    assert events == [
        (
            'Package metadata consistency',
            {'reason': 'packages/pkg-demo/pyproject.toml: missing [project] table'},
        )
    ]


def test_collect_package_records_or_raise_cli_error_raises_stable_cli_error(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        module,
        'collect_package_records_strict',
        lambda root=None: (_ for _ in ()).throw(  # noqa: ARG005
            ValueError('packages/pkg-demo/pyproject.toml: missing [project] table')
        ),
    )

    with pytest.raises(
        module.CLIError,
        match='package metadata load failed: packages/pkg-demo/pyproject.toml: missing \\[project\\] table',
    ) as exc_info:
        module.collect_package_records_or_raise_cli_error(
            root=tmp_path,
            message_prefix='package metadata load failed',
        )

    assert exc_info.value.exit_code == module.PACKAGE_METADATA_ERROR_EXIT_CODE


def test_resolve_package_records_or_emit_check_error_returns_selection(tmp_path: Path) -> None:
    package = _package_record(tmp_path, 'pkg-demo', 'pkg-demo')

    records = module.resolve_package_records_or_emit_check_error(
        'Package metadata consistency',
        [package],
        ['pkg-demo'],
    )

    assert records == [package]


def test_resolve_package_records_or_raise_returns_selection(tmp_path: Path) -> None:
    package = _package_record(tmp_path, 'pkg-demo', 'pkg-demo')

    records = module.resolve_package_records_or_raise([package], ['pkg-demo'])

    assert records == [package]


def test_resolve_package_records_or_emit_check_error_emits_error_and_returns_none(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    events = []
    package = _package_record(tmp_path, 'pkg-demo', 'pkg-demo')

    monkeypatch.setattr(
        module,
        'emit_check_error',
        lambda title, **kwargs: events.append((title, kwargs)),
    )

    records = module.resolve_package_records_or_emit_check_error(
        'Package metadata consistency',
        [package],
        ['missing'],
    )

    assert records is None
    assert events == [
        (
            'Package metadata consistency',
            {'reason': 'Unknown package(s): missing'},
        )
    ]


def test_resolve_package_records_or_raise_cli_error_raises_stable_cli_error(
    tmp_path: Path,
) -> None:
    package = _package_record(tmp_path, 'pkg-demo', 'pkg-demo')

    with pytest.raises(
        module.CLIError,
        match='package selection failed: Unknown package\\(s\\): missing',
    ) as exc_info:
        module.resolve_package_records_or_raise_cli_error(
            [package],
            ['missing'],
            message_prefix='package selection failed',
        )

    assert exc_info.value.exit_code == module.PACKAGE_METADATA_ERROR_EXIT_CODE
