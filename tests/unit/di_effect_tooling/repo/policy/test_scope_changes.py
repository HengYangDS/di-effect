"""Tests for policy changed-scope materialization.

Responsibility: cover policy-owned changed-scope manifest placement and cleanup behavior.
Usage: import focused policy scope helpers and exercise their runtime cache contract.
Boundary: path placement only; governance-facts payload construction is covered by its owner tests.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.scope.changes as changes
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_policy_auto_governance_facts_manifest_uses_runtime_cache(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured: dict[str, Path] = {}

    def fake_materialize_and_bind(
        env: dict[str, str],
        *,
        root: Path,
        paths: Sequence[object],
        output_path: Path,
    ) -> tuple:
        _ = (root, paths)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            '{"schema_version":1,"paths":["packages/demo.py"]}', encoding='utf-8'
        )
        env['DI_EFFECT_GOVERNANCE_FACTS_MANIFEST'] = str(output_path)
        captured['output_path'] = output_path
        return {}, output_path.as_posix()

    monkeypatch.setattr(
        changes,
        'materialize_changed_scope_governance_facts_and_bind_env',
        fake_materialize_and_bind,
    )
    env: dict[str, str] = {}

    manifest = changes._configure_changed_scope_env(  # noqa: SLF001
        env,
        root=tmp_path,
        changed_only=True,
        changed_files=['packages/demo.py'],
        evidence_dir=None,
    )

    assert manifest == captured['output_path']
    assert manifest.parent == tmp_path / 'var' / 'cache' / 'policy' / 'governance_facts'
    assert 'var/tmp/changed-scope' not in manifest.as_posix()
    assert manifest.is_file()
    changes._cleanup_auto_changed_scope_manifest(tmp_path, manifest)  # noqa: SLF001
    assert not manifest.exists()


def test_handle_changed_only_reports_selected_scope_semantics(tmp_path: Path) -> None:
    messages = []
    evidence = TestNamespace(evidence_dir=None, emit=messages.append)
    args = TestNamespace(
        changed_only=True,
        base='origin/main',
        head='HEAD',
        governance_facts_manifest=None,
        working_tree_scope=False,
        docs_changed_only=False,
        mypy_changed_only=False,
        ty_changed_only=False,
        cli_changed_only=False,
    )

    changed_files, change_flags, docs_scoped_files, steps = changes._handle_changed_only(  # noqa: SLF001
        args=args,
        changed_files=['packages/demo.py'],
        change_flags={'python': True},
        docs_scoped_files=None,
        root=tmp_path,
        steps=[{'label': 'demo'}],
        evidence=evidence,
        build_steps=lambda *_args: [],
    )

    assert changed_files == ['packages/demo.py']
    assert change_flags == {'python': True}
    assert docs_scoped_files is None
    assert steps == [{'label': 'demo'}]
    assert messages == [
        'changed_files=1',
        'changed_scope_summary: source=diff semantics=diff origin/main..HEAD.',
    ]


def test_ty_changed_only_resolves_changed_scope(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        changes,
        'resolve_changed_scope_paths',
        lambda _root, **_kwargs: ['packages/demo/src/demo.py'],
    )
    monkeypatch.setattr(
        changes.policy_change_flags,
        '_resolve_cli_change_flags',
        lambda _root, _changed_files: {},
    )
    args = TestNamespace(
        changed_only=False,
        docs_changed_only=False,
        mypy_changed_only=False,
        ty_changed_only=True,
        cli_changed_only=False,
        working_tree_scope=True,
        governance_facts_manifest=None,
        base=None,
        head=None,
    )

    changed_files, change_flags = changes._resolve_changed(tmp_path, args)  # noqa: SLF001

    assert changed_files == ['packages/demo/src/demo.py']
    assert change_flags['python'] is True


def test_changed_scope_semantics_labels_working_tree_scope() -> None:
    args = TestNamespace(base=None, head=None)

    assert (
        changes._changed_scope_semantics(args, 'working_tree_scope')  # noqa: SLF001
        == 'working-tree plus staged plus untracked'
    )
