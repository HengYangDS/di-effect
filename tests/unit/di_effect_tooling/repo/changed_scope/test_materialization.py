"""Tests for changed-scope governance-facts materialization."""

# ============================================================================
# Imports
# ============================================================================

import inspect
import subprocess
from pathlib import Path

import pytest

import di_effect_tooling.repo.runtime.changed_scope.scope_materialization as module

# ============================================================================
# Tests
# ============================================================================


def test_resolve_changed_scope_paths_prefers_explicit_paths() -> None:
    scope = module.resolve_changed_scope_paths(
        Path('/tmp/unused'),
        paths=[' docs/guide.md ', 'docs\\guide.md'],
        base='origin/dev',
        head='HEAD',
    )

    assert scope == ('docs/guide.md',)


def test_resolve_changed_scope_paths_filters_volatile_artifacts_from_explicit_paths() -> None:
    scope = module.resolve_changed_scope_paths(
        Path('/tmp/unused'),
        paths=[
            'var/artifacts/coordination/kernel_convergence_chat_handoff.md',
            '.merge_file_XaljJ6',
            'docs/guide.md',
        ],
    )

    assert scope == ('docs/guide.md',)


def test_materialization_public_api_accepts_only_current_scope_inputs() -> None:
    assert tuple(inspect.signature(module.resolve_changed_scope_paths).parameters) == (
        'root',
        'paths',
        'base',
        'head',
        'working_tree_scope',
        'include_untracked',
        'merge_base',
    )
    assert tuple(
        inspect.signature(module.materialize_changed_scope_governance_facts).parameters
    ) == (
        'root',
        'output_path',
        'paths',
        'base',
        'head',
        'working_tree_scope',
        'include_untracked',
        'merge_base',
    )


def test_resolve_changed_scope_paths_uses_working_tree_when_explicitly_requested(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}

    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda *_args, **kwargs: (
            captured.setdefault('include_untracked', kwargs.get('include_untracked')),
            ['docs/guide.md', 'packages/app.py'],
        )[1],
    )

    scope = module.resolve_changed_scope_paths(
        tmp_path,
        working_tree_scope=True,
        include_untracked=True,
    )

    assert scope == ('docs/guide.md', 'packages/app.py')
    assert captured['include_untracked'] is True


def test_resolve_changed_scope_paths_excludes_deleted_paths_from_commit_root_scope(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}

    monkeypatch.setattr(
        module,
        'git_ref_exists',
        lambda _root, ref: ref in {'head-sha', 'HEAD'},  # noqa: ARG005
    )

    def _fake_run_command(command: object, **kwargs: object) -> object:  # noqa: ANN001
        captured['command'] = tuple(command)
        captured['cwd'] = kwargs.get('cwd')
        return subprocess.CompletedProcess(
            command,
            0,
            stdout='docs/guide.md\npackages/app.py\n',
            stderr='',
        )

    monkeypatch.setattr(module, 'run_command', _fake_run_command)

    scope = module.resolve_changed_scope_paths(
        tmp_path,
        base='missing-base',
        head='head-sha',
    )

    assert scope == ('docs/guide.md', 'packages/app.py')
    assert captured['cwd'] == tmp_path
    assert captured['command'] == (
        'git',
        'diff-tree',
        '--root',
        '--no-commit-id',
        '--name-only',
        '--diff-filter=ACMRT',
        '-r',
        'head-sha',
    )


def test_materialize_changed_scope_governance_facts_fails_when_contract_coverage_is_missing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        module,
        'resolve_changed_scope_paths',
        lambda *_args, **_kwargs: ('docs/guide.md',),
    )
    monkeypatch.setattr(
        module,
        'materialize_resolved_governance_facts_manifest',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            ValueError('docs/guide.md: no tracked skill activation contract matches this path')
        ),
    )

    with pytest.raises(ValueError, match='no tracked skill activation contract matches this path'):
        module.materialize_changed_scope_governance_facts(
            tmp_path,
            output_path='var/tmp/governance-facts.json',
        )


def test_materialize_changed_scope_governance_facts_writes_manifest_with_resolved_activation(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}

    monkeypatch.setattr(
        module,
        'resolve_changed_scope_paths',
        lambda *_args, **_kwargs: ('docs/guide.md',),
    )

    def _fake_materialize(
        root: object, *, paths: object, output_path: object, enforce_repo_closure: object
    ) -> object:  # noqa: ANN001
        captured['root'] = root
        captured['paths'] = tuple(paths)
        captured['output_path'] = output_path
        captured['enforce_repo_closure'] = enforce_repo_closure
        return (
            {'paths': list(paths), 'active_skill_names': ['di-effect-doc-governance']},
            'var/tmp/governance-facts.json',
        )

    monkeypatch.setattr(module, 'materialize_resolved_governance_facts_manifest', _fake_materialize)

    payload, manifest_rel = module.materialize_changed_scope_governance_facts(
        tmp_path,
        output_path='var/tmp/governance-facts.json',
    )

    assert manifest_rel == 'var/tmp/governance-facts.json'
    assert payload['active_skill_names'] == ['di-effect-doc-governance']
    assert captured == {
        'root': tmp_path,
        'paths': ('docs/guide.md',),
        'output_path': 'var/tmp/governance-facts.json',
        'enforce_repo_closure': False,
    }
