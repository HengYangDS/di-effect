"""Tests for the changed-scope governance-facts CLI."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_tooling.repo.changed_scope.cli.materialize_governance_facts as module
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import capture_emit_calls

# ============================================================================
# Tests
# ============================================================================


def test_run_materializes_governance_facts_and_reports(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'materialize_changed_scope_governance_facts_and_bind_env',
        lambda *_args, **_kwargs: (
            {
                'paths': ['docs/guide.md', 'packages/app.py'],
                'active_skill_names': ['di-effect-doc-governance'],
            },
            'var/tmp/governance-facts.json',
        ),
    )
    messages = capture_emit_calls(monkeypatch, module)

    exit_code = module._run(  # noqa: SLF001
        TestNamespace(
            output='var/tmp/governance-facts.json',
            paths=['docs/guide.md'],
            base=None,
            head=None,
            working_tree_scope=False,
        )
    )

    assert exit_code == 0
    assert messages == [
        (('Governance facts manifest: var/tmp/governance-facts.json',), {}),
        (('Governance scope: 2 path(s); 1 active skill(s).',), {}),
    ]


def test_run_reports_materialization_failure(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def _raise(*_args: object, **_kwargs: object) -> NoReturn:
        raise RuntimeError('bad scope')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'materialize_changed_scope_governance_facts_and_bind_env', _raise)
    messages = capture_emit_calls(monkeypatch, module)

    exit_code = module._run(  # noqa: SLF001
        TestNamespace(
            output='var/tmp/governance-facts.json',
            paths=[],
            base='origin/dev',
            head='HEAD',
            working_tree_scope=False,
        )
    )

    assert exit_code == 1
    assert messages == [
        (
            ('Governance facts materialization failed: bad scope',),
            {'file': sys.stderr, 'level': 'error'},
        )
    ]


def test_run_requires_one_explicit_scope_source(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'materialize_changed_scope_governance_facts_and_bind_env',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError),
    )
    messages = capture_emit_calls(monkeypatch, module)

    exit_code = module._run(  # noqa: SLF001
        TestNamespace(
            output='var/tmp/governance-facts.json',
            paths=[],
            base=None,
            head=None,
            working_tree_scope=False,
        )
    )

    assert exit_code == 2
    assert messages == [
        (
            (
                'Governance facts materialization failed: changed-scope governance-facts '
                'materialization requires explicit scope; use --path, --working-tree-scope, '
                'or --base/--head',
            ),
            {'file': sys.stderr, 'level': 'error'},
        )
    ]


def test_run_rejects_multiple_scope_sources(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'materialize_changed_scope_governance_facts_and_bind_env',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError),
    )
    messages = capture_emit_calls(monkeypatch, module)

    exit_code = module._run(  # noqa: SLF001
        TestNamespace(
            output='var/tmp/governance-facts.json',
            paths=['docs/guide.md'],
            base=None,
            head=None,
            working_tree_scope=True,
        )
    )

    assert exit_code == 2
    assert messages == [
        (
            (
                'Governance facts materialization failed: changed-scope governance-facts '
                'materialization must declare exactly one scope source; got paths, '
                'working_tree_scope',
            ),
            {'file': sys.stderr, 'level': 'error'},
        )
    ]
