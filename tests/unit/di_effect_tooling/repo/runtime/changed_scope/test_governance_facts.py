"""Tests for di_effect_tooling.repo.runtime.changed_scope.governance_facts."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path
from typing import Any
from typing import Mapping
from typing import Sequence
from typing import cast

import pytest

import di_effect_tooling.process.control_plane_env as control_plane_env
import di_effect_tooling.repo.runtime.changed_scope.governance_facts.directive as directive_module
import di_effect_tooling.repo.runtime.changed_scope.governance_facts.manifest as manifest_module
import di_effect_tooling.repo.runtime.changed_scope.governance_facts.payload as payload_module
import di_effect_tooling.repo.runtime.changed_scope.governance_facts.resolution as resolution_module
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file
from tests.unit.di_effect_tooling.repo.runtime.changed_scope.conftest import (
    ChangedScopeEventRecorder,
)

# ============================================================================
# Private Helpers
# ============================================================================


def _write_directive(root: Path) -> None:
    write_json_mapping_file(
        root / 'docs' / '_meta' / 'agent_directives' / 'command_plane_convergence.json',
        {
            'directive_id': 'repo.command_plane_convergence',
            'revision': 2,
            'status': 'active',
            'title': 'Single Command Plane Convergence',
            'summary': 'Converge governed command surfaces on di-effect.',
            'end_state': {
                'public_entrypoint': 'di-effect',
                'command_registry_path': 'packages/di-effect-cli',
                'projection_only_roots': [],
                'noncanonical_aliases': False,
            },
            'governed_path_prefixes': [
                'docs/',
                'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/',
            ],
            'task_kernel_defaults': {'recommended_lane': 'kernel'},
            'task_kernel_required': {'subject_ids': ['repo.command_plane']},
            'runtime_projection': {'path': 'var/tools/control_plane/directive.json'},
        },
        indent=2,
        sort_keys=True,
        ensure_parent=True,
    )


def _mapping_value(payload: Mapping[str, object], key: str) -> Mapping[str, object]:
    value = payload[key]
    assert isinstance(value, Mapping)
    return cast(Mapping[str, object], value)


# ============================================================================
# Tests
# ============================================================================


def test_active_governance_facts_manifest_uses_registered_control_plane_subject() -> None:
    assert manifest_module.CONTROL_PLANE_ACTIVE_GOVERNANCE_FACTS_MANIFEST.as_posix() == (
        'var/tools/control_plane/cache/active-governance-facts.json'
    )


def test_materialize_governance_facts_manifest_writes_canonical_payload(tmp_path: Path) -> None:
    activation_payload = {
        'paths': ['docs/guide.md'],
        'skills': [
            {
                'name': 'di-effect-ssot-doc-governance',
                'pre_reads': ['rules/README.md'],
                'during_rules': ['keep docs aligned'],
                'post_checks': ['doc-check'],
                'broadcast_targets': ['knowledge'],
                'closure_artifacts': ['doc diff'],
            }
        ],
        'summary': {
            'path_count': 1,
            'skill_count': 1,
            'matched_path_count': 1,
            'unmatched_path_count': 0,
        },
    }

    payload, manifest_rel = manifest_module.materialize_governance_facts_manifest(
        tmp_path,
        paths=['docs/guide.md'],
        activation_payload=activation_payload,
        output_path='var/tools/autonomous/cache/governance-facts.json',
    )

    assert manifest_rel == 'var/tools/autonomous/cache/governance-facts.json'
    assert payload['summary'] == {
        'path_count': 1,
        'activation_skill_count': 1,
        'activation_unmatched_path_count': 0,
        'activation_pre_read_count': 1,
        'activation_during_rule_count': 1,
        'activation_post_check_count': 1,
        'activation_broadcast_target_count': 1,
        'activation_closure_artifact_count': 1,
    }
    assert payload['active_skill_names'] == ['di-effect-ssot-doc-governance']
    assert payload['activation_obligations'] == {
        'pre_reads': ['rules/README.md'],
        'during_rules': ['keep docs aligned'],
        'post_checks': ['doc-check'],
        'broadcast_targets': ['knowledge'],
        'closure_artifacts': ['doc diff'],
    }
    written = load_json_mapping_file(tmp_path / manifest_rel)
    assert written == payload


def test_load_governance_facts_payload_normalizes_and_matches_paths(tmp_path: Path) -> None:
    payload, manifest_rel = manifest_module.materialize_governance_facts_manifest(
        tmp_path,
        paths=[' docs/guide.md ', r'packages\demo.py'],
        activation_payload={
            'skills': [
                {
                    'name': 'di-effect-feature-delivery',
                    'pre_reads': ['rules/agents/agents.md'],
                    'during_rules': ['update code and tests together'],
                    'post_checks': ['pytest'],
                    'broadcast_targets': ['build'],
                    'closure_artifacts': ['validation evidence'],
                }
            ],
            'summary': {'skill_count': 1, 'unmatched_path_count': 0},
        },
        output_path='var/tools/autonomous/cache/governance-facts.json',
    )

    loaded = manifest_module.load_governance_facts_payload(
        tmp_path,
        env={control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: manifest_rel},
    )

    assert loaded is not None
    assert loaded == payload
    assert payload_module.governance_facts_match_paths(
        loaded,
        ['docs/guide.md', 'packages/demo.py'],
    )
    assert payload_module.governance_fact_paths(loaded) == ('docs/guide.md', 'packages/demo.py')
    assert _mapping_value(loaded, 'activation_obligations')['post_checks'] == ['pytest']


def test_load_governance_fact_paths_returns_optional_scope(tmp_path: Path) -> None:
    assert manifest_module.load_governance_fact_paths(tmp_path) is None

    payload, manifest_rel = manifest_module.materialize_governance_facts_manifest(
        tmp_path,
        paths=[' docs/guide.md ', r'packages\\demo.py'],
        activation_payload={'skills': []},
        output_path='var/tools/autonomous/cache/governance-facts.json',
    )

    loaded_paths = manifest_module.load_governance_fact_paths(
        tmp_path,
        env={control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: manifest_rel},
    )

    assert loaded_paths == ('docs/guide.md', 'packages/demo.py')
    assert payload['paths'] == list(loaded_paths)


def test_load_governance_facts_control_plane_facts_projects_canonical_summary(
    tmp_path: Path,
) -> None:
    _write_directive(tmp_path)

    _payload, manifest_rel = manifest_module.materialize_governance_facts_manifest(
        tmp_path,
        paths=['packages/demo.py'],
        activation_payload={
            'paths': ['packages/demo.py'],
            'skills': [
                {
                    'name': 'kernel-convergence',
                    'pre_reads': ['rules/agents/agents.md'],
                    'during_rules': ['keep agents aligned'],
                    'post_checks': ['pytest'],
                    'broadcast_targets': ['build'],
                    'closure_artifacts': ['validation evidence'],
                }
            ],
            'summary': {'skill_count': 1, 'unmatched_path_count': 0},
        },
        output_path='var/tools/autonomous/cache/governance-facts.json',
    )

    facts = manifest_module.load_governance_facts_control_plane_facts(
        tmp_path,
        env={control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: manifest_rel},
    )

    assert facts == {
        'schema_version': 1,
        'paths': ['packages/demo.py'],
        'governance_facts_source': 'governance_facts_manifest',
        'directive_id': 'repo.command_plane_convergence',
        'directive_revision': 2,
        'directive_source': 'governance_facts_manifest',
        'active_skill_names': ['kernel-convergence'],
        'activation_obligations': {
            'pre_reads': ['rules/agents/agents.md'],
            'during_rules': ['keep agents aligned'],
            'post_checks': ['pytest'],
            'broadcast_targets': ['build'],
            'closure_artifacts': ['validation evidence'],
        },
        'activation_skill_count': 1,
        'activation_unmatched_path_count': 0,
        'activation_pre_read_count': 1,
        'activation_during_rule_count': 1,
        'activation_post_check_count': 1,
        'activation_broadcast_target_count': 1,
        'activation_closure_artifact_count': 1,
        'activation_source': 'governance_facts_manifest',
    }


def test_materialize_governance_facts_manifest_includes_active_directive_when_present(
    tmp_path: Path,
) -> None:
    _write_directive(tmp_path)

    payload, _manifest_rel = manifest_module.materialize_governance_facts_manifest(
        tmp_path,
        paths=['docs/guide.md'],
        activation_payload={},
        output_path='var/tools/autonomous/cache/governance-facts.json',
    )

    directive = _mapping_value(payload, 'directive')
    summary = _mapping_value(payload, 'summary')
    assert directive['directive_id'] == 'repo.command_plane_convergence'
    assert directive['revision'] == 2
    assert summary['directive_id'] == 'repo.command_plane_convergence'
    assert summary['directive_revision'] == 2


def test_materialize_resolved_governance_facts_manifest_validates_scope_once(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}

    def _fake_collect_contract_issues(
        _root: object, *, paths: Sequence[object], enforce_repo_closure: object = None
    ) -> object:  # noqa: ANN001
        captured['issues'] = {
            'paths': tuple(paths),
            'enforce_repo_closure': enforce_repo_closure,
        }
        return []

    def _fake_resolve_activation_payload(_root: object, *, paths: Sequence[object]) -> object:  # noqa: ANN001
        captured['activation_paths'] = tuple(paths)
        return {'paths': list(paths), 'skills': []}

    monkeypatch.setattr(
        'di_effect_tooling.repo.runtime.skill_activation.model.contracts.collect_contract_issues',
        _fake_collect_contract_issues,
    )
    monkeypatch.setattr(
        'di_effect_tooling.repo.runtime.skill_activation.model.payload.resolve_activation_payload',
        _fake_resolve_activation_payload,
    )

    payload, manifest_rel = manifest_module.materialize_resolved_governance_facts_manifest(
        tmp_path,
        paths=[' docs/guide.md '],
        output_path='var/tmp/governance.json',
        enforce_repo_closure=False,
    )

    assert manifest_rel == 'var/tmp/governance.json'
    assert payload['paths'] == ['docs/guide.md']
    assert captured == {
        'issues': {
            'paths': ('docs/guide.md',),
            'enforce_repo_closure': False,
        },
        'activation_paths': ('docs/guide.md',),
    }


def test_materialize_resolved_governance_facts_manifest_fails_without_activation(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        'di_effect_tooling.repo.runtime.skill_activation.model.contracts.collect_contract_issues',
        lambda *_args, **_kwargs: [],
    )
    monkeypatch.setattr(
        'di_effect_tooling.repo.runtime.skill_activation.model.payload.resolve_activation_payload',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError('boom')),
    )

    with pytest.raises(RuntimeError, match='boom'):
        manifest_module.materialize_resolved_governance_facts_manifest(
            tmp_path,
            paths=['docs/guide.md'],
            output_path='var/tmp/governance.json',
        )


def test_resolve_governance_directive_for_scope_prefers_matching_governance_facts(
    tmp_path: Path,
) -> None:
    _write_directive(tmp_path)
    payload, manifest_rel = manifest_module.materialize_governance_facts_manifest(
        tmp_path,
        paths=['docs/guide.md'],
        activation_payload={},
        output_path='var/tools/autonomous/cache/governance-facts.json',
    )

    directive, source = directive_module.resolve_governance_directive_for_scope(
        tmp_path,
        paths=['docs/guide.md'],
        env={control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: manifest_rel},
    )

    assert source == 'governance_facts_manifest'
    assert directive == payload['directive']


def test_resolve_governance_facts_for_scope_prefers_matching_manifest(
    tmp_path: Path,
) -> None:
    _write_directive(tmp_path)
    payload, manifest_rel = manifest_module.materialize_governance_facts_manifest(
        tmp_path,
        paths=['docs/guide.md'],
        activation_payload={
            'schema_version': 1,
            'paths': ['docs/guide.md'],
            'skills': [],
            'unmatched_paths': [],
        },
        output_path='var/tools/autonomous/cache/governance-facts.json',
    )

    resolved, source, activation_source, directive_source = (
        resolution_module.resolve_governance_facts_for_scope(
            tmp_path,
            paths=['docs/guide.md'],
            env={control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: manifest_rel},
        )
    )

    assert source == 'governance_facts_manifest'
    assert activation_source == 'governance_facts_manifest'
    assert directive_source == 'governance_facts_manifest'
    assert _mapping_value(resolved, 'directive') == _mapping_value(payload, 'directive')
    assert resolved['paths'] == ['docs/guide.md']
    activation = _mapping_value(resolved, 'activation')
    assert activation['schema_version'] == 1
    assert activation['policy_path'] == ('.config/tooling/repo/skill_activation_contracts.toml')
    assert resolved['activation_obligations'] == payload['activation_obligations']


def test_resolve_governance_facts_for_scope_composes_from_runtime_sources(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _write_directive(tmp_path)

    monkeypatch.setattr(
        'di_effect_tooling.repo.runtime.skill_activation.policy.authority.resolve_activation_payload_for_scope_result',
        lambda _root, *, paths, env=None: Result.success(
            ({'paths': list(paths), 'skills': []}, 'manifest')
        ),
    )

    payload, source, activation_source, directive_source = (
        resolution_module.resolve_governance_facts_for_scope(
            tmp_path,
            paths=['docs/guide.md'],
        )
    )

    assert source == 'composed_sources'
    assert activation_source == 'manifest'
    assert directive_source == 'tracked_active_directive'
    assert _mapping_value(payload, 'directive')['directive_id'] == 'repo.command_plane_convergence'
    assert _mapping_value(payload, 'activation')['paths'] == ['docs/guide.md']


def test_resolve_governance_directive_for_scope_result_emits_core_hook_event(
    tmp_path: Path,
    changed_scope_event_recorder: ChangedScopeEventRecorder,
) -> None:
    _write_directive(tmp_path)
    stale_manifest = tmp_path / 'stale-governance-facts.json'
    write_json_mapping_file(
        stale_manifest,
        payload_module.build_governance_facts_payload(
            paths=['docs/guide.md'], activation_payload={}
        ),
        indent=2,
        sort_keys=True,
        ensure_parent=True,
    )

    result = directive_module.resolve_governance_directive_for_scope_result(
        tmp_path,
        paths=['docs/guide.md'],
        env={
            control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: stale_manifest.as_posix(),
            control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV: (
                control_plane_env.GOVERNANCE_FACTS_CHANGED_SCOPE_AUTHORITY
            ),
        },
    )

    assert isinstance(result, Failure)
    assert str(result.error).startswith(
        'front-loaded governance facts with active directive acknowledgement are required;'
    )
    assert len(changed_scope_event_recorder.events) == 1
    event = cast(Any, changed_scope_event_recorder.events[0])
    assert event.name == 'tooling.changed_scope.directive.evaluated'
    assert event.severity == 'error'
    assert event.payload['outcome'] == 'failure'
    assert event.payload['authority_required'] is True
    assert event.payload['error_type'] == 'RuntimeError'
    assert event.payload['paths'] == ['docs/guide.md']
    assert event.context['lane'] == 'repo.runtime.changed_scope'
    assert event.context['owner'] == 'directive'
    assert event.context['correlation_id'] == 'changed_scope.directive:docs/guide.md'
    assert str(event.context['scope_id']).strip()


def test_resolve_governance_facts_for_scope_result_emits_composed_source_event(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    changed_scope_event_recorder: ChangedScopeEventRecorder,
) -> None:
    _write_directive(tmp_path)
    monkeypatch.setattr(
        'di_effect_tooling.repo.runtime.skill_activation.policy.authority.resolve_activation_payload_for_scope_result',
        lambda _root, *, paths, env=None: Result.success(
            (
                {
                    'paths': list(paths),
                    'skills': [{'name': 'kernel-convergence'}],
                    'summary': {'skill_count': 1, 'unmatched_path_count': 0},
                },
                'manifest',
            )
        ),
    )

    result = resolution_module.resolve_governance_facts_for_scope_result(
        tmp_path,
        paths=['docs/guide.md'],
    )

    assert result.unwrap()[1:] == (
        'composed_sources',
        'manifest',
        'tracked_active_directive',
    )
    assert len(changed_scope_event_recorder.events) == 2
    event = cast(Any, changed_scope_event_recorder.events[-1])
    assert event.name == 'tooling.changed_scope.governance_facts.evaluated'
    assert event.severity == 'info'
    assert event.payload['outcome'] == 'success'
    assert event.payload['governance_facts_source'] == 'composed_sources'
    assert event.payload['activation_source'] == 'manifest'
    assert event.payload['directive_source'] == 'tracked_active_directive'
    assert event.payload['directive_id'] == 'repo.command_plane_convergence'
    assert event.payload['active_skill_names'] == ['kernel-convergence']
    assert event.payload['paths'] == ['docs/guide.md']
    assert event.context['lane'] == 'repo.runtime.changed_scope'
    assert event.context['owner'] == 'governance_facts'
    assert event.context['correlation_id'] == 'changed_scope.governance_facts:docs/guide.md'
    assert str(event.context['scope_id']).strip()


def test_resolve_governance_facts_for_scope_result_fails_for_invalid_governance_activation_payload(
    tmp_path: Path,
) -> None:
    _write_directive(tmp_path)
    stale_manifest = tmp_path / 'stale-governance-facts.json'
    write_json_mapping_file(
        stale_manifest,
        payload_module.build_governance_facts_payload(
            paths=['docs/guide.md'],
            activation_payload={
                'schema_version': 999,
                'paths': ['docs/guide.md'],
                'skills': [],
                'unmatched_paths': [],
            },
        ),
        indent=2,
        sort_keys=True,
        ensure_parent=True,
    )

    result = resolution_module.resolve_governance_facts_for_scope_result(
        tmp_path,
        paths=['docs/guide.md'],
        env={control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: stale_manifest.as_posix()},
    )

    assert isinstance(result, Failure)
    assert str(result.error).startswith('governance-facts activation payload is invalid:')


def test_resolve_governance_directive_for_scope_fails_closed_when_authority_requires_fresh_facts(
    tmp_path: Path,
) -> None:
    _write_directive(tmp_path)
    stale_manifest = tmp_path / 'stale-governance-facts.json'
    write_json_mapping_file(
        stale_manifest,
        payload_module.build_governance_facts_payload(
            paths=['docs/guide.md'], activation_payload={}
        ),
        indent=2,
        sort_keys=True,
        ensure_parent=True,
    )

    with pytest.raises(
        RuntimeError,
        match=(
            'front-loaded governance facts with active directive acknowledgement are required; '
            'bind DI_EFFECT_GOVERNANCE_FACTS_MANIFEST for repo.command_plane_convergence@2'
        ),
    ):
        directive_module.resolve_governance_directive_for_scope(
            tmp_path,
            paths=['docs/guide.md'],
            env={
                control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV: stale_manifest.as_posix(),
                control_plane_env.CHANGED_SCOPE_AUTHORITY_ENV: (
                    control_plane_env.GOVERNANCE_FACTS_CHANGED_SCOPE_AUTHORITY
                ),
            },
        )


def test_manifest_env_attr_is_not_reexported_from_governance_runtime() -> None:
    governance_runtime = importlib.import_module(
        'di_effect_tooling.repo.runtime.changed_scope.governance_facts'
    )

    assert not hasattr(governance_runtime, 'GOVERNANCE_FACTS_MANIFEST_ENV')
