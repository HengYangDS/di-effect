"""Tests for command-plane registry scoped surface metadata."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import inspect
from pathlib import Path
from typing import Optional
from typing import Tuple

import pytest

from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_changed_scope_guidance_for_tool,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_module,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_tool,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    validate_command_plane_changed_scope_sources,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    build_command_plane_changed_scope_source_states,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    build_command_plane_changed_scope_source_states_from_args,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    changed_scope_explicit_diff_requested,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    normalized_changed_scope_bool_flag,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    normalized_changed_scope_text_arg,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.selection import (
    select_command_plane_changed_scope_source,
)
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _tool_spec(
    tool_id: str,
    *,
    path: Optional[Tuple[str, ...]] = None,
    module: Optional[str] = None,
    safe_example: Optional[str] = None,
    importable: bool = False,
) -> object:
    """Return one registered tool spec after asserting common metadata."""
    spec = resolve_command_plane_command_spec_for_tool(tool_id)
    assert spec is not None
    if path is not None:
        assert spec.path == path
    if module is not None:
        assert spec.module == module
    if safe_example is not None:
        assert spec.safe_example == safe_example
    if importable:
        assert importlib.import_module(module or spec.module) is not None
    return spec


def _module_spec(
    module_name: str,
    *,
    tool_id: Optional[str] = None,
    path: Optional[Tuple[str, ...]] = None,
) -> object:
    """Return one module lookup spec after asserting common metadata."""
    spec = resolve_command_plane_command_spec_for_module(module_name)
    assert spec is not None
    if tool_id is not None:
        assert spec.tool_id == tool_id
    if path is not None:
        assert spec.path == path
    return spec


# ============================================================================
# Tests
# ============================================================================


def test_scope_sensitive_command_plane_specs_publish_safe_examples() -> None:
    expected = {
        'repo.changed-scope.materialize-governance-facts': (
            'di-effect repo changed-scope materialize-governance-facts --working-tree-scope'
        ),
        'control-plane.check.skill-activation': (
            'di-effect control-plane check skill-activation --working-tree-scope'
        ),
        'policy.run': 'di-effect policy run --mode fast --working-tree-scope',
        'test.changed': 'di-effect test changed --working-tree-scope',
    }

    for tool_id, example in expected.items():
        _tool_spec(tool_id, safe_example=example)


def test_changed_scope_guidance_contracts_are_published_from_command_plane() -> None:
    expected = {
        'repo.changed-scope.materialize-governance-facts': (
            'governance-facts materialization guidance without explicit scope'
        ),
        'control-plane.check.skill-activation': (
            'skill-activation changed-scope guidance without explicit source'
        ),
        'policy.run': 'policy changed-scope guidance without explicit scope',
        'test.changed': 'changed-tests guidance without explicit scope',
    }

    for tool_id, label in expected.items():
        spec = _tool_spec(tool_id)
        assert spec.changed_scope_guidance is not None
        assert spec.changed_scope_guidance.label == label


def test_governance_facts_materializer_publishes_manifest_authority() -> None:
    guidance = resolve_command_plane_changed_scope_guidance_for_tool(
        'repo.changed-scope.materialize-governance-facts'
    )

    assert guidance is not None
    assert guidance.publishes_governance_facts_manifest_authority is True


def test_repo_pre_commit_scoped_command_is_registered_on_command_plane() -> None:
    _module_spec(
        'di_effect_tooling.repo.pre_commit.cli.scoped',
        path=('repo', 'pre-commit', 'scoped'),
        tool_id='repo.pre-commit.scoped',
    )


def test_var_cleanup_and_completion_commands_use_current_modules() -> None:
    expected = {
        'repo.cleanup.artifacts': 'di_effect_tooling.repo.artifacts.cleanup',
        'repo.normalize.layout-state-var': 'di_effect_tooling.repo.layout.normalization.var_state',
        'repo.workspace.completions': 'di_effect_tooling.repo.workspace.cli.completions',
    }

    for tool_id, module_name in expected.items():
        _tool_spec(tool_id, module=module_name, importable=True)


def test_prebuilt_public_command_surfaces_resolve_from_command_plane_metadata() -> None:
    expected = {
        'control-plane.sync-state': (
            ('control-plane', 'sync-state'),
            'di-effect control-plane sync-state --json-lines',
        ),
        'resources.schema': (('resources', 'schema'), 'di-effect resources schema'),
        'resources.uris': (('resources', 'uris'), 'di-effect resources uris'),
        'resources.locations': (('resources', 'locations'), 'di-effect resources locations'),
        'resources.init-pack': (
            ('resources', 'init-pack'),
            'di-effect resources init-pack --name <pack-name>',
        ),
        'resources.plugin-manifest-schema': (
            ('resources', 'plugin-manifest-schema'),
            'di-effect resources plugin-manifest-schema',
        ),
        'env.apply': (('env', 'apply'), 'di-effect env apply'),
        'env.doctor': (('env', 'doctor'), 'di-effect env doctor'),
        'env.python': (('env', 'python'), 'di-effect env python --ensure'),
        'env.install': (('env', 'install'), 'di-effect env install --group dev'),
    }

    for tool_id, (path, example) in expected.items():
        _tool_spec(tool_id, path=path, safe_example=example)


def test_governance_command_plane_specs_use_importable_command_owners() -> None:
    for tool_id in (
        'repo.check.governance.principle-coverage',
        'repo.check.governance.principle-registry',
        'repo.check.governance.retired-terms',
    ):
        spec = _tool_spec(tool_id)
        module = importlib.import_module(spec.load_module or spec.module)
        expected_attr = spec.app_attr if spec.kind == 'typer_app' else spec.callable_attr
        assert hasattr(module, expected_attr)


def test_changed_scope_guidance_contracts_render_canonical_missing_scope_messages() -> None:
    expected = {
        'repo.changed-scope.materialize-governance-facts': (
            'changed-scope governance-facts materialization requires explicit scope; use '
            '--path, --working-tree-scope, or --base/--head'
        ),
        'control-plane.check.skill-activation': (
            'skill-activation changed-scope execution requires explicit scope or front-loaded '
            'governance facts; use --governance-facts-manifest, --working-tree-scope, '
            'or --base/--head'
        ),
        'policy.run': (
            'policy changed-only execution requires explicit scope or front-loaded governance '
            'facts; use --governance-facts-manifest, --working-tree-scope, or --base/--head'
        ),
        'test.changed': (
            'changed-tests execution requires explicit scope or front-loaded governance facts; '
            'use --governance-facts-manifest, --working-tree-scope, or --base/--head'
        ),
    }

    for tool_id, message in expected.items():
        guidance = resolve_command_plane_changed_scope_guidance_for_tool(tool_id)
        assert guidance is not None
        assert guidance.render_missing_scope_message() == message


def test_validate_changed_scope_sources_uses_registry_contracts() -> None:
    assert validate_command_plane_changed_scope_sources(
        'test.changed',
        source_states={
            'governance_facts_manifest': False,
            'working_tree_scope': True,
            'diff': False,
            'frontloaded_scope': False,
        },
        require_scope=True,
    ) == ('working_tree_scope',)

    with pytest.raises(
        ValueError,
        match=(
            'changed-scope governance-facts materialization must declare exactly one scope source; '
            'got paths, working_tree_scope'
        ),
    ):
        validate_command_plane_changed_scope_sources(
            'repo.changed-scope.materialize-governance-facts',
            source_states={
                'paths': True,
                'working_tree_scope': True,
                'diff': False,
            },
            require_scope=True,
        )


def test_execution_changed_scope_contracts_publish_only_current_manifest_sources() -> None:
    for tool_id in (
        'repo.changed-scope.materialize-governance-facts',
        'control-plane.check.skill-activation',
        'policy.run',
        'test.changed',
    ):
        guidance = resolve_command_plane_changed_scope_guidance_for_tool(tool_id)
        assert guidance is not None
        assert all(
            not (source.startswith('changed_') and source.endswith('_manifest'))
            for source in guidance.normalized_source_keys
        )
        assert all(
            not (source.startswith('changed_') and source.endswith('_manifest'))
            for source in guidance.normalized_source_resolution_order
        )
        assert all(
            all(
                not (source.startswith('changed_') and source.endswith('_manifest'))
                for source in source_group
            )
            for source_group in guidance.normalized_source_conflict_sets
        )


def test_changed_scope_selection_helpers_retain_only_current_inputs() -> None:
    parameters = inspect.signature(build_command_plane_changed_scope_source_states).parameters
    assert tuple(parameters) == (
        'tool_id',
        'governance_facts_manifest',
        'paths',
        'working_tree_scope',
        'diff',
        'frontloaded_scope',
    )

    selected = select_command_plane_changed_scope_source(
        'policy.run',
        source_states=build_command_plane_changed_scope_source_states(
            'policy.run',
            governance_facts_manifest='var/tmp/governance.json',
            diff=True,
            frontloaded_scope=True,
        ),
        require_scope=True,
    )

    assert selected == 'governance_facts_manifest'


def test_changed_scope_selection_helpers_normalize_args_and_diff_defaults() -> None:
    args = TestNamespace(
        changed_input_manifest=' var/tmp/changed.txt ',
        paths=('docs/guide.md',),
        working_tree_scope='not-a-bool',
        base=None,
        head='HEAD',
    )

    assert normalized_changed_scope_text_arg(Path('var/tmp/changed.txt')) == 'var/tmp/changed.txt'
    assert normalized_changed_scope_text_arg(object()) == ''
    assert normalized_changed_scope_bool_flag(True) is True
    assert normalized_changed_scope_bool_flag('true') is False
    assert (
        changed_scope_explicit_diff_requested(base=None, head='HEAD', default_head='HEAD') is False
    )
    assert (
        changed_scope_explicit_diff_requested(
            base=None,
            head='HEAD~1',
            default_head='HEAD',
        )
        is True
    )
    with pytest.raises(
        ValueError,
        match=(
            'changed-scope governance-facts materialization does not accept unsupported scope '
            'sources: changed_input_manifest; use --path, --working-tree-scope, or --base/--head'
        ),
    ):
        build_command_plane_changed_scope_source_states_from_args(
            'repo.changed-scope.materialize-governance-facts',
            args,
            diff=changed_scope_explicit_diff_requested(
                base=args.base,
                head=args.head,
                default_head='HEAD',
            ),
        )


def test_validate_changed_scope_sources_resolves_shadowed_sources_by_contract() -> None:
    assert validate_command_plane_changed_scope_sources(
        'test.changed',
        source_states={
            'governance_facts_manifest': False,
            'working_tree_scope': True,
            'diff': True,
            'frontloaded_scope': False,
        },
        require_scope=True,
    ) == ('working_tree_scope',)

    assert validate_command_plane_changed_scope_sources(
        'test.changed',
        source_states={
            'governance_facts_manifest': False,
            'working_tree_scope': True,
            'diff': True,
            'frontloaded_scope': True,
        },
        require_scope=True,
    ) == ('working_tree_scope',)

    assert validate_command_plane_changed_scope_sources(
        'policy.run',
        source_states={
            'governance_facts_manifest': True,
            'working_tree_scope': False,
            'diff': True,
            'frontloaded_scope': True,
        },
        require_scope=True,
    ) == ('governance_facts_manifest',)

    assert validate_command_plane_changed_scope_sources(
        'policy.run',
        source_states={
            'governance_facts_manifest': False,
            'working_tree_scope': False,
            'diff': True,
            'frontloaded_scope': True,
        },
        require_scope=True,
    ) == ('diff',)
