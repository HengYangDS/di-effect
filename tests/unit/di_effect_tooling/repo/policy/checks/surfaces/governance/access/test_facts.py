"""Tests for governance-fact access issue collection helpers."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.governance.access.facts as module
from tests._factories import write_text_fixture
from tests._namespace import TestNamespace

# ============================================================================
# Test Data
# ============================================================================

_COMMAND_DEMO_PATH = Path('packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py')
_GENERIC_DEMO_PATH = Path('packages/demo.py')

# ============================================================================
# Private Helpers
# ============================================================================


def _configure_state(
    monkeypatch: pytest.MonkeyPatch,  # noqa: ANN001
    *,
    allowed_paths: object = frozenset(),
    reader_allowed_paths: object = frozenset(),
    writer_allowed_paths: object = frozenset(),
    materializer_allowed_paths: object = frozenset(),
    fail_on_stale_allowlist: object = False,
) -> None:
    manifest_env_names = frozenset(
        {
            'DI_EFFECT_GOVERNANCE_FACTS_MANIFEST',
            'DI_EFFECT_ACTIVE_SKILL_NAMES',
            'DI_EFFECT_CHANGED_SCOPE_AUTHORITY',
        }
    )
    manifest_env_identifiers = frozenset(
        {
            'GOVERNANCE_FACTS_MANIFEST_ENV',
            'ACTIVE_SKILL_NAMES_ENV',
            'CHANGED_SCOPE_AUTHORITY_ENV',
        }
    )
    raw_reader_tokens = frozenset({'load_governance_facts_payload'})
    transport_writer_tokens = frozenset({'bind_governance_facts_manifest_env'})
    raw_materializer_tokens = frozenset({'materialize_resolved_governance_facts_manifest'})
    weak_field_tokens = frozenset({'active_skill_names'})
    retired_transport_patterns = tuple(
        (
            token,
            re.compile(rf'(?<![A-Za-z0-9_-]){re.escape(token)}(?![A-Za-z0-9_-])'),
        )
        for token in (
            '--tests-governance-facts-manifest',
            'tests_governance_facts_manifest',
        )
    )
    monkeypatch.setattr(
        module,
        '_load_module_state',
        lambda: TestNamespace(
            check_hint='demo hint',
            scope_roots=(Path('packages'),),
            supported_suffixes=('.py',),
            allowed_paths=frozenset(allowed_paths),
            reader_allowed_paths=frozenset(reader_allowed_paths),
            writer_allowed_paths=frozenset(writer_allowed_paths),
            materializer_allowed_paths=frozenset(materializer_allowed_paths),
            manifest_env_names=manifest_env_names,
            manifest_env_identifiers=manifest_env_identifiers,
            raw_reader_tokens=raw_reader_tokens,
            transport_writer_tokens=transport_writer_tokens,
            raw_materializer_tokens=raw_materializer_tokens,
            weak_field_tokens=weak_field_tokens,
            fail_on_stale_allowlist=fail_on_stale_allowlist,
            scannable_hint_tokens=tuple(
                sorted(
                    manifest_env_names
                    | manifest_env_identifiers
                    | raw_reader_tokens
                    | transport_writer_tokens
                    | raw_materializer_tokens
                    | weak_field_tokens
                )
            ),
            retired_transport_patterns=retired_transport_patterns,
        ),
    )


_clear_allowlists = _configure_state

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_forbidden_symbol_reference(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        tmp_path / _COMMAND_DEMO_PATH,
        'from di_effect_tooling.process.control_plane_env import GOVERNANCE_FACTS_MANIFEST_ENV\n',
    )
    _clear_allowlists(monkeypatch)

    issues = module.collect_governance_fact_access_issues(tmp_path)

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py:1 touches governance-fact transport symbol import `GOVERNANCE_FACTS_MANIFEST_ENV`'
    ]


def test_collect_issues_flags_forbidden_literal_reference(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        tmp_path / _GENERIC_DEMO_PATH,
        'TOKEN = "DI_EFFECT_GOVERNANCE_FACTS_MANIFEST"\n',
    )
    _clear_allowlists(monkeypatch)

    issues = module.collect_governance_fact_access_issues(tmp_path)

    assert issues == [
        'packages/demo.py:1 touches governance-fact transport literal reference `DI_EFFECT_GOVERNANCE_FACTS_MANIFEST`'
    ]


def test_collect_issues_flags_active_skill_transport_reference(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / _COMMAND_DEMO_PATH,
        'from di_effect_tooling.process.control_plane_env import ACTIVE_SKILL_NAMES_ENV\n',
    )
    _clear_allowlists(monkeypatch)

    issues = module.collect_governance_fact_access_issues(tmp_path)

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py:1 touches governance-fact transport symbol import `ACTIVE_SKILL_NAMES_ENV`'
    ]


def test_collect_issues_flags_changed_scope_authority_transport_reference(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / _COMMAND_DEMO_PATH,
        'from di_effect_tooling.process.control_plane_env import CHANGED_SCOPE_AUTHORITY_ENV\n',
    )
    _clear_allowlists(monkeypatch)

    issues = module.collect_governance_fact_access_issues(tmp_path)

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py:1 touches governance-fact transport symbol import `CHANGED_SCOPE_AUTHORITY_ENV`'
    ]


def test_collect_issues_flags_forbidden_transport_writer_reference(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / _COMMAND_DEMO_PATH,
        'from di_effect_tooling.repo.runtime.changed_scope.binding.manifests '
        'import bind_governance_facts_manifest_env\n',
    )
    _clear_allowlists(monkeypatch)

    issues = module.collect_governance_fact_access_issues(tmp_path)

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py:1 touches governance-fact transport writer symbol import '
        '`bind_governance_facts_manifest_env`'
    ]


def test_collect_issues_flags_forbidden_raw_payload_reader_reference(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / _COMMAND_DEMO_PATH,
        'from di_effect_tooling.repo.runtime.changed_scope.governance_facts.manifest '
        'import load_governance_facts_payload\n',
    )
    _clear_allowlists(monkeypatch)

    issues = module.collect_governance_fact_access_issues(tmp_path)

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py:1 touches governance-fact raw payload reader symbol import '
        '`load_governance_facts_payload`'
    ]


def test_collect_issues_flags_forbidden_raw_materializer_reference(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / _COMMAND_DEMO_PATH,
        'from di_effect_tooling.repo.runtime.changed_scope.governance_facts.manifest '
        'import materialize_resolved_governance_facts_manifest\n',
    )
    _clear_allowlists(monkeypatch)

    issues = module.collect_governance_fact_access_issues(tmp_path)

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py:1 touches governance-fact raw materializer symbol import '
        '`materialize_resolved_governance_facts_manifest`'
    ]


def test_collect_issues_skips_allowlisted_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        tmp_path / _COMMAND_DEMO_PATH,
        'GOVERNANCE_FACTS_MANIFEST_ENV = "DI_EFFECT_GOVERNANCE_FACTS_MANIFEST"\n',
    )
    _configure_state(
        monkeypatch,
        allowed_paths=frozenset({_COMMAND_DEMO_PATH.as_posix()}),
    )

    issues = module.collect_governance_fact_access_issues(tmp_path)

    assert issues == []


def test_collect_issues_skips_allowlisted_transport_writer_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / _COMMAND_DEMO_PATH,
        'from di_effect_tooling.repo.runtime.changed_scope.binding.manifests '
        'import bind_governance_facts_manifest_env\n',
    )
    _configure_state(
        monkeypatch,
        allowed_paths=frozenset({_COMMAND_DEMO_PATH.as_posix()}),
        writer_allowed_paths=frozenset({_COMMAND_DEMO_PATH.as_posix()}),
    )

    issues = module.collect_governance_fact_access_issues(tmp_path)

    assert issues == []


def test_collect_issues_skips_allowlisted_raw_payload_reader_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / _COMMAND_DEMO_PATH,
        'from di_effect_tooling.repo.runtime.changed_scope.governance_facts.manifest '
        'import load_governance_facts_payload\n',
    )
    _configure_state(
        monkeypatch,
        allowed_paths=frozenset({_COMMAND_DEMO_PATH.as_posix()}),
        reader_allowed_paths=frozenset({_COMMAND_DEMO_PATH.as_posix()}),
    )

    issues = module.collect_governance_fact_access_issues(tmp_path)

    assert issues == []


def test_collect_issues_skips_allowlisted_raw_materializer_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / _COMMAND_DEMO_PATH,
        'from di_effect_tooling.repo.runtime.changed_scope.governance_facts.manifest '
        'import materialize_resolved_governance_facts_manifest\n',
    )
    _configure_state(
        monkeypatch,
        allowed_paths=frozenset({_COMMAND_DEMO_PATH.as_posix()}),
        materializer_allowed_paths=frozenset({_COMMAND_DEMO_PATH.as_posix()}),
    )

    issues = module.collect_governance_fact_access_issues(tmp_path)

    assert issues == []


def test_collect_issues_reports_stale_allowlist_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        tmp_path / _COMMAND_DEMO_PATH,
        'def run() -> None:\n    return None\n',
    )
    _configure_state(
        monkeypatch,
        allowed_paths=frozenset({_COMMAND_DEMO_PATH.as_posix()}),
        fail_on_stale_allowlist=True,
    )

    issues = module.collect_governance_fact_access_issues(tmp_path)

    assert issues == [
        'allowlisted path no longer references governance-fact transport or weak-field tokens: '
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'
    ]


def test_collect_issues_reports_missing_allowlist_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _configure_state(
        monkeypatch,
        allowed_paths=frozenset(
            {'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/missing.py'}
        ),
        fail_on_stale_allowlist=True,
    )

    issues = module.collect_governance_fact_access_issues(tmp_path)

    assert issues == [
        'allowlisted path not found: packages/di-effect-tooling/src/di_effect_tooling/repo/commands/missing.py'
    ]


def test_collect_issues_skips_parse_without_manifest_token_hint(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / _COMMAND_DEMO_PATH,
        'def run() -> None:\n    return None\n',
    )
    _clear_allowlists(monkeypatch)

    def _fail_parse(*args: object, **kwargs: object) -> NoReturn:  # noqa: ANN001
        raise AssertionError('ast.parse should not run without manifest-token hints')

    monkeypatch.setattr(module.ast, 'parse', _fail_parse)

    issues = module.collect_governance_fact_access_issues(tmp_path)

    assert issues == []


def test_collect_issues_flags_retired_transport_token_reference(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / _COMMAND_DEMO_PATH,
        'FLAG = "--tests-governance-facts-manifest"\nKEY = "tests_governance_facts_manifest"\n',
    )
    _clear_allowlists(monkeypatch)

    issues = module.collect_governance_fact_access_issues(tmp_path)

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py:1 touches retired governance-fact transport token '
        '`--tests-governance-facts-manifest`',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py:2 touches retired governance-fact transport token '
        '`tests_governance_facts_manifest`',
    ]


def test_collect_issues_flags_weak_activation_field_literal_reference(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / _GENERIC_DEMO_PATH,
        'FIELD = "active_skill_names"\n',
    )
    _clear_allowlists(monkeypatch)

    issues = module.collect_governance_fact_access_issues(tmp_path)

    assert issues == [
        'packages/demo.py:1 touches governance-fact weak-field literal reference '
        '`active_skill_names`'
    ]
