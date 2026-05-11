"""Tests for execution-surface private-access issue collection."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.boundaries.execution_surface_private_access as module
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _tooling_command_entrypoint(root: Path, command_name: str) -> Path:
    return (
        root
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'commands'
        / command_name
        / '__main__.py'
    )


def _tooling_command_file(root: Path, command_name: str, filename: str) -> Path:
    return _tooling_command_entrypoint(root, command_name).with_name(filename)


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_non_allowlisted_private_access(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        _tooling_command_entrypoint(tmp_path, 'alpha'),
        'from di_effect_tooling.repo.commands.beta._internal import value\n',
    )
    monkeypatch.setattr(module, 'ALLOWED_PAIRS', frozenset())
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)
    issues = module.collect_execution_surface_private_access_issues(tmp_path)
    assert (
        'forbidden_private_access:packages/di-effect-tooling/src/di_effect_tooling/repo/commands/alpha/__main__.py|di_effect_tooling.repo.commands.beta._internal'
        in issues
    )


def test_collect_issues_allows_allowlisted_pair(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        _tooling_command_entrypoint(tmp_path, 'alpha'),
        'from di_effect_tooling.repo.commands.beta._internal import value\n',
    )
    monkeypatch.setattr(
        module,
        'ALLOWED_PAIRS',
        frozenset(
            {
                'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/alpha/__main__.py|di_effect_tooling.repo.commands.beta._internal'
            }
        ),
    )
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)
    issues = module.collect_execution_surface_private_access_issues(tmp_path)
    assert issues == []


def test_collect_issues_flags_cross_package_private_access_from_package_entrypoint(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo_pkg' / 'worker' / '__main__.py',
        'from demo_pkg.shared._internal import value\n',
    )
    monkeypatch.setattr(module, 'ALLOWED_PAIRS', frozenset())
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)

    issues = module.collect_execution_surface_private_access_issues(tmp_path)

    assert (
        'forbidden_private_access:packages/demo/src/demo_pkg/worker/__main__.py|'
        'demo_pkg.shared._internal'
    ) in issues


def test_collect_issues_allows_same_package_private_access_from_package_entrypoint(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo_pkg' / 'worker' / '__main__.py',
        'from . import _config\n',
    )
    write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo_pkg' / 'worker' / '_config.py',
        'VALUE = 1\n',
    )
    monkeypatch.setattr(module, 'ALLOWED_PAIRS', frozenset())
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)

    issues = module.collect_execution_surface_private_access_issues(tmp_path)

    assert issues == []


def test_collect_issues_reports_stale_allowlist_pair(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        _tooling_command_entrypoint(tmp_path, 'alpha'),
        'from pathlib import Path\nVALUE = Path.cwd()\n',
    )
    monkeypatch.setattr(
        module,
        'ALLOWED_PAIRS',
        frozenset(
            {
                'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/alpha/__main__.py|di_effect_tooling.repo.commands.beta._internal'
            }
        ),
    )
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', True)
    issues = module.collect_execution_surface_private_access_issues(tmp_path)
    assert (
        'stale_allowlist_pair:packages/di-effect-tooling/src/di_effect_tooling/repo/commands/alpha/__main__.py|di_effect_tooling.repo.commands.beta._internal'
        in issues
    )


def test_collect_issues_reports_missing_allowlist_pair_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        module,
        'ALLOWED_PAIRS',
        frozenset(
            {
                'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/alpha/missing.py|di_effect_tooling.repo.commands.beta._internal'
            }
        ),
    )
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', True)

    issues = module.collect_execution_surface_private_access_issues(tmp_path)

    assert issues == [
        'missing_allowlist_pair_path:packages/di-effect-tooling/src/di_effect_tooling/repo/commands/alpha/missing.py|di_effect_tooling.repo.commands.beta._internal'
    ]


def test_collect_issues_scopes_stale_allowlist_to_requested_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        _tooling_command_entrypoint(tmp_path, 'alpha'),
        'from pathlib import Path\nVALUE = Path.cwd()\n',
    )
    write_text_fixture(
        _tooling_command_entrypoint(tmp_path, 'gamma'),
        'from di_effect_tooling.repo.commands.delta._internal import value\n',
    )
    monkeypatch.setattr(
        module,
        'ALLOWED_PAIRS',
        frozenset(
            {
                'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/alpha/__main__.py|di_effect_tooling.repo.commands.beta._internal',
                'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/gamma/__main__.py|di_effect_tooling.repo.commands.delta._internal',
            }
        ),
    )
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', True)

    issues = module.collect_execution_surface_private_access_issues(
        tmp_path,
        [Path('packages/di-effect-tooling/src/di_effect_tooling/repo/commands/alpha/__main__.py')],
    )

    assert issues == [
        'stale_allowlist_pair:packages/di-effect-tooling/src/di_effect_tooling/repo/commands/alpha/__main__.py|di_effect_tooling.repo.commands.beta._internal'
    ]


def test_collect_issues_skips_ast_for_sources_without_private_import_hints(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        _tooling_command_file(tmp_path, 'alpha', 'service.py'),
        'from pathlib import Path\nVALUE = Path.cwd()\n',
    )

    def _fail_parse(*args: object, **kwargs: object) -> NoReturn:  # noqa: ANN001
        raise AssertionError('ast.parse should not run without private import hints')

    monkeypatch.setattr(module.ast, 'parse', _fail_parse)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'SCAN_ROOTS',
        ('packages/di-effect-tooling/src/di_effect_tooling/repo/commands',),
    )
    monkeypatch.setattr(module, 'ALLOWED_PAIRS', frozenset())
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)

    issues = module.collect_execution_surface_private_access_issues(tmp_path)

    assert issues == []


def test_collect_issues_rejects_utf8_bom(tmp_path: Path) -> None:
    path = _tooling_command_entrypoint(tmp_path, 'alpha')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        b'\xef\xbb\xbffrom di_effect_tooling.repo.commands.beta._internal import value\n'
    )

    with pytest.raises(UnicodeDecodeError, match='UTF-8 BOM'):
        module.collect_execution_surface_private_access_issues(tmp_path)
