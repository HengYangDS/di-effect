"""Tests for command-literal CLI-owned inspection cases."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.reporting.output as output_module
import di_effect_tooling.repo.policy.checks.cli.command_surfaces.literals as cli_module
import di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.literals as inspection_module
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from tests._policy_check_cli_reporting_support import capture_lines
from tests._policy_check_cli_reporting_support import patch_main_check
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_collect_command_literal_check_result_rejects_unregistered_dieffect_command(
    tmp_path: Path,
) -> None:
    target = tmp_path / 'tools' / 'mcp' / 'README.md'
    target.parent.mkdir(parents=True)
    target.write_text(
        '\n'.join(
            (
                'Valid: `di-effect repo task-worktree create task/demo`.',
                'Prebuilt: `di-effect control-plane sync-state`.',
                'Stale: `di-effect workspace mcp unknown --client ai`.',
            )
        ),
        encoding='utf-8',
    )

    result = inspection_module.collect_command_literal_check_result(
        tmp_path,
        explicit_paths=('tools/mcp/README.md',),
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.issues == (
        "tools/mcp/README.md:3 contains unregistered di-effect command 'di-effect workspace mcp unknown --client ai'",
    )


def test_collect_command_literal_check_result_rejects_repo_python_module_guidance(
    tmp_path: Path,
) -> None:
    target = tmp_path / 'openspec' / 'templates' / 'proposal.md'
    target.parent.mkdir(parents=True)
    target.write_text(
        '\n'.join(
            (
                'Do not suggest `python -m <repo-module>` in active templates.',
                'Do not suggest `uv run python -m di_effect_tooling.repo.demo` in guidance.',
            )
        ),
        encoding='utf-8',
    )

    result = inspection_module.collect_command_literal_check_result(
        tmp_path,
        explicit_paths=('openspec/templates/proposal.md',),
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.issues == (
        'openspec/templates/proposal.md:1 contains noncanonical command-plane entrypoint '
        "'template repo python module entrypoint': use a concrete di-effect command-plane "
        'invocation in templates and guidance',
        'openspec/templates/proposal.md:2 contains noncanonical command-plane entrypoint '
        "'repo python module entrypoint': use a registered di-effect command-plane "
        'invocation instead of direct repo-module execution',
    )


def test_full_scope_applies_noncanonical_scope_without_broad_dieffect_registry_scan(
    tmp_path: Path,
) -> None:
    target = tmp_path / 'openspec' / 'templates' / 'proposal.md'
    target.parent.mkdir(parents=True)
    target.write_text(
        '\n'.join(
            (
                'Historical command: `di-effect workspace mcp smoke --client ai`.',
                'Template command: `python -m <repo-module>`.',
            )
        ),
        encoding='utf-8',
    )

    result = inspection_module.collect_command_literal_check_result(
        tmp_path,
        explicit_paths=None,
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.issues == (
        'openspec/templates/proposal.md:2 contains noncanonical command-plane entrypoint '
        "'template repo python module entrypoint': use a concrete di-effect command-plane "
        'invocation in templates and guidance',
    )


def test_full_scope_checks_root_python_runtime_configs_for_repo_module_entrypoints(
    tmp_path: Path,
) -> None:
    tox = tmp_path / 'tox.ini'
    tox.write_text(
        'commands = python -m di_effect_tooling.repo.demo --check\n',
        encoding='utf-8',
    )
    write_toml_mapping_text_file(
        tmp_path / 'pyproject.toml',
        'runner = "uv run python -m di_effect_cli.doctor repo check"\n',
    )

    result = inspection_module.collect_command_literal_check_result(
        tmp_path,
        explicit_paths=None,
        changed_only=False,
        base=None,
        head=None,
    )

    assert result.issues == (
        'pyproject.toml:1 contains noncanonical command-plane entrypoint '
        "'repo python module entrypoint': use a registered di-effect command-plane "
        'invocation instead of direct repo-module execution',
        'tox.ini:1 contains noncanonical command-plane entrypoint '
        "'repo python module entrypoint': use a registered di-effect command-plane "
        'invocation instead of direct repo-module execution',
    )


def test_compute_command_literal_fingerprint_tracks_full_scope_files(tmp_path: Path) -> None:
    target = tmp_path / 'docs' / 'guide.md'
    target.parent.mkdir(parents=True)
    target.write_text('No command literals here.\n', encoding='utf-8')

    first = inspection_module.compute_command_literal_fingerprint(tmp_path)
    second = inspection_module.compute_command_literal_fingerprint(tmp_path)

    assert first
    assert first == second
    assert (
        inspection_module.compute_command_literal_fingerprint(
            tmp_path,
            changed_only=True,
        )
        is None
    )

    target.write_text('No command literals here, still clean.\n', encoding='utf-8')

    assert inspection_module.compute_command_literal_fingerprint(tmp_path) != first


def test_compute_command_literal_fingerprint_is_worktree_neutral(tmp_path: Path) -> None:
    first = tmp_path / 'first'
    second = tmp_path / 'second'
    for root in (first, second):
        target = root / 'docs' / 'guide.md'
        target.parent.mkdir(parents=True)
        target.write_text('No command literals here.\n', encoding='utf-8')

    assert inspection_module.compute_command_literal_fingerprint(
        first
    ) == inspection_module.compute_command_literal_fingerprint(second)


def test_cli_skips_full_scope_command_literals_on_cache_hit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    target = tmp_path / 'docs' / 'guide.md'
    target.parent.mkdir(parents=True)
    target.write_text('No command literals here.\n', encoding='utf-8')
    fingerprint = inspection_module.compute_command_literal_fingerprint(tmp_path)
    cache_path = tmp_path / inspection_module.DEFAULT_CACHE_PATH
    write_json_document(
        cache_path,
        {
            'version': inspection_module.CACHE_VERSION,
            'entries': {inspection_module.CACHE_KEY: {'fingerprint': fingerprint}},
        },
        indent=2,
        sort_keys=True,
        encoding='utf-8',
        ensure_parent=True,
    )
    messages = capture_lines(monkeypatch)

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setenv(inspection_module.CACHE_ENV, '1')
    monkeypatch.setenv(inspection_module.CACHE_PATH_ENV, str(cache_path))
    patch_main_check(monkeypatch, cli_module, resolve_root=lambda: tmp_path)

    assert cli_module.main([]) == 0
    assert messages == ['Command literals skipped: cache hit.']
