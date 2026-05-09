"""Tests for run_policy stage toggles and changed-only execution invariants."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path

import pytest

import di_effect_tooling.process.control_plane_env as control_plane_env
import di_effect_tooling.repo.policy.cli.run as run_policy_module
import di_effect_tooling.repo.policy.scope.changes as policy_changes
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_policy_steps_section_governance_warn_stage(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv('DI_EFFECT_SECTION_GOVERNANCE_STAGE', 'warn')
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=[],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(step for step in steps if step.get('label') == 'Check section governance')
    assert '--warn-only' in target['command']
    assert '--changed-only' not in target['command']


def test_policy_steps_section_governance_full_stage(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv('DI_EFFECT_SECTION_GOVERNANCE_STAGE', 'full')
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=[],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        flags={},
        policy_mode='full',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    target = next(step for step in steps if step.get('label') == 'Check section governance')
    assert '--trend-baseline' not in target['command']
    assert '--fail-on-regression' not in target['command']


def test_policy_steps_include_ty_gate_when_supported(tmp_path: Path) -> None:
    if sys.version_info < (3, 8):
        pytest.skip('ty gate requires Python 3.8+')
    target = tmp_path / 'packages' / 'demo' / 'src' / 'demo.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('x = 1\n', encoding='utf-8')
    steps = run_policy_module.policy_step_builder._policy_steps(  # noqa: SLF001
        changed_only=True,
        base='origin/main',
        head='HEAD',
        root=tmp_path,
        changed_files=['packages/demo/src/demo.py'],
        docs_scoped_files=[],
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=False,
        flags={},
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    labels = {step['label'] for step in steps}
    assert 'Check ty' in labels


def test_handle_changed_only_raises_when_scope_is_unavailable(tmp_path: Path) -> None:
    args = TestNamespace(
        changed_only=True,
        base=None,
        head=None,
        docs_changed_only=True,
        mypy_changed_only=True,
        cli_changed_only=True,
        policy_mode='fast',
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
    )
    evidence = TestNamespace(
        evidence_dir=tmp_path / 'var' / 'evidence',
        emit=lambda _m: None,
    )
    with pytest.raises(
        RuntimeError,
        match=(
            'policy changed-only execution requires explicit scope or front-loaded governance '
            'facts; use --governance-facts-manifest, --working-tree-scope, or --base/--head'
        ),
    ):
        policy_changes._handle_changed_only(  # noqa: SLF001
            args=args,
            changed_files=None,
            change_flags={'python': True},
            docs_scoped_files=[],
            root=tmp_path,
            steps=[],
            evidence=evidence,
            build_steps=lambda *_args: [{'label': 'unused', 'command': ['python']}],
        )


@pytest.mark.parametrize(
    'manifest_rel',
    [
        Path('var') / 'tmp' / 'changed-scope' / 'policy' / 'scope.json',
        Path('var') / 'cache' / 'policy' / 'governance_facts' / 'scope.json',
    ],
)
def test_cleanup_auto_changed_scope_manifest_removes_policy_owned_cache_only(
    tmp_path: Path,
    manifest_rel: Path,
) -> None:
    manifest = tmp_path / manifest_rel
    manifest.parent.mkdir(parents=True)
    manifest.write_text('{}', encoding='utf-8')
    sibling = tmp_path / 'var' / 'cache' / 'other-cache.json'
    sibling.parent.mkdir(parents=True, exist_ok=True)
    sibling.write_text('{}', encoding='utf-8')

    policy_changes._cleanup_auto_changed_scope_manifest(tmp_path, manifest)  # noqa: SLF001

    assert not manifest.exists()
    assert sibling.is_file()
    assert not manifest.parent.exists()


def test_cleanup_auto_changed_scope_manifest_preserves_explicit_external_path(
    tmp_path: Path,
) -> None:
    manifest = tmp_path / 'var' / 'artifacts' / 'repo' / 'governance.json'
    manifest.parent.mkdir(parents=True)
    manifest.write_text('{}', encoding='utf-8')

    policy_changes._cleanup_auto_changed_scope_manifest(tmp_path, manifest)  # noqa: SLF001

    assert manifest.is_file()


def test_configure_policy_scoped_targets_env_binds_policy_owned_files_only(tmp_path: Path) -> None:
    target = tmp_path / 'var' / 'cache' / 'policy' / 'scoped_targets' / 'docstring_coverage.txt'
    target.parent.mkdir(parents=True)
    target.write_text('packages/demo/src/demo.py\n', encoding='utf-8')
    external = tmp_path / 'var' / 'reports' / 'targets.txt'
    external.parent.mkdir(parents=True)
    external.write_text('packages/demo/src/demo.py\n', encoding='utf-8')
    env = {}

    paths = run_policy_module._configure_policy_scoped_target_files_env(  # noqa: SLF001
        env,
        root=tmp_path,
        steps=[
            {
                'command': [
                    'di-effect',
                    'repo',
                    'check',
                    'quality',
                    'docstr-coverage',
                    '--targets-file',
                    'var/cache/policy/scoped_targets/docstring_coverage.txt',
                ],
            },
            {
                'command': [
                    'di-effect',
                    'repo',
                    'check',
                    'quality',
                    'ruff',
                    '--targets-file',
                    external.as_posix(),
                ],
            },
        ],
    )

    assert paths == [target.relative_to(tmp_path)]
    assert control_plane_env.policy_scoped_target_paths(env=env) == (
        'var/cache/policy/scoped_targets/docstring_coverage.txt',
    )


def test_policy_execution_preamble_reports_scope_source() -> None:
    messages = []
    evidence = TestNamespace(emit=messages.append)
    args = TestNamespace(policy_mode='fast', verbose_output=False)
    feature_flags = TestNamespace(section_governance_stage='changed')
    change_state = TestNamespace(
        scope_source='working_tree_scope',
        changed_files=['packages/demo.py'],
    )

    run_policy_module._emit_policy_execution_preamble(  # noqa: SLF001
        evidence,
        env={'PYTHONPATH': 'packages/demo/src'},
        args=args,
        feature_flags=feature_flags,
        change_state=change_state,
    )

    assert messages == [
        'policy_mode=fast',
        'section_governance_stage=changed',
        'changed_scope_source=working_tree_scope',
        'changed_scope_files=1',
    ]


def test_policy_scoped_target_summary_reports_count() -> None:
    messages = []
    evidence = TestNamespace(emit=messages.append)

    run_policy_module._emit_policy_scoped_target_files_summary(  # noqa: SLF001
        evidence,
        [
            Path('var/cache/policy/scoped_targets/a.txt'),
            Path('var/cache/policy/scoped_targets/b.txt'),
        ],
    )

    assert messages == ['policy_scoped_target_files=2']


def test_cleanup_policy_scoped_target_files_removes_policy_owned_cache_only(tmp_path: Path) -> None:
    target = tmp_path / 'var' / 'cache' / 'policy' / 'scoped_targets' / 'docstring_coverage.txt'
    target.parent.mkdir(parents=True)
    target.write_text('packages/demo/src/demo.py\n', encoding='utf-8')
    sibling = tmp_path / 'var' / 'cache' / 'other-cache.json'
    sibling.write_text('{}', encoding='utf-8')
    external = tmp_path / 'var' / 'reports' / 'targets.txt'
    external.parent.mkdir(parents=True)
    external.write_text('packages/demo/src/demo.py\n', encoding='utf-8')

    run_policy_module._cleanup_policy_scoped_target_files(  # noqa: SLF001
        tmp_path,
        [
            target.relative_to(tmp_path),
            external,
        ],
    )

    assert not target.exists()
    assert sibling.is_file()
    assert external.is_file()
