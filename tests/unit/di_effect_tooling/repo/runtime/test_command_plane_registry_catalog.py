"""Tests for command-plane registry catalog metadata."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import importlib.util
from pathlib import Path

import pytest

import di_effect_tooling.repo.runtime.command_plane_registry.manifest as manifest_module
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.runtime.command_plane_registry.catalog import (
    iter_command_plane_command_specs,
)
from di_effect_tooling.repo.runtime.command_plane_registry.catalog import (
    iter_command_plane_group_specs,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_EXTENSION_DIR_REL_PATH,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH,
)
from di_effect_tooling.repo.runtime.command_plane_registry.manifest import (
    resolve_cli_command_plane_registry_manifest_path,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_KIND_CALLABLE,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_KIND_CYCLOPTS_APP,
)
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.argv import (
    command_plane_path_from_argv,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.argv import (
    resolve_command_plane_command_spec_from_argv,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.argv import (
    resolve_command_plane_path_and_args_from_argv,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_module,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_tool,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.text import (
    extract_di_effect_command_path,
)
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.text import (
    extract_di_effect_command_tokens,
)
from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file

# ============================================================================
# Test Data
# ============================================================================

_REMOVED_ROOT_ISSUE_FACADE_STEM = 'root_' + 'issues'
_REMOVED_POLICY_CHECK_CLI_MODULE_ROOT = '.'.join(
    ('di_effect_tooling', 'repo', 'policy', 'checks', 'cli')
)
_REMOVED_ROOT_ISSUE_FACADE_MODULES = (
    _REMOVED_POLICY_CHECK_CLI_MODULE_ROOT + '.' + _REMOVED_ROOT_ISSUE_FACADE_STEM,
    _REMOVED_POLICY_CHECK_CLI_MODULE_ROOT + '.' + _REMOVED_ROOT_ISSUE_FACADE_STEM + '.checks',
)
_REMOVED_POLICY_CHECK_CLI_PATH_ROOT = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli'
)
_REMOVED_ROOT_ISSUE_FACADE_PATHS = (
    _REMOVED_POLICY_CHECK_CLI_PATH_ROOT / (_REMOVED_ROOT_ISSUE_FACADE_STEM + '.py'),
    _REMOVED_POLICY_CHECK_CLI_PATH_ROOT / _REMOVED_ROOT_ISSUE_FACADE_STEM,
)

# ============================================================================
# Private Helpers
# ============================================================================


def _tool_spec(
    tool_id: str,
    *,
    path: tuple[str, ...] | None = None,
    module: str | None = None,
    safe_example: str | None = None,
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
    tool_id: str | None = None,
    path: tuple[str, ...] | None = None,
) -> object:
    """Return one module lookup spec after asserting common metadata."""
    spec = resolve_command_plane_command_spec_for_module(module_name)
    assert spec is not None
    if tool_id is not None:
        assert spec.tool_id == tool_id
    if path is not None:
        assert spec.path == path
    return spec


def _module_is_importable(module_name: str) -> bool:
    try:
        return importlib.util.find_spec(module_name) is not None
    except (ImportError, AttributeError, ValueError):
        return False


# ============================================================================
# Tests
# ============================================================================


def test_command_plane_command_specs_have_registered_parent_groups() -> None:
    group_paths = {group.path for group in iter_command_plane_group_specs()}

    missing = []
    for spec in iter_command_plane_command_specs():
        parent = spec.path[:-1]
        if parent and parent not in group_paths:
            missing.append(f'{spec.tool_id}: missing parent {parent}')

    assert missing == []


def test_command_plane_text_resolution_extracts_one_public_command_literal() -> None:
    command = 'run di-effect repo check mcp render --profile default && echo done'

    assert extract_di_effect_command_tokens(command) == (
        'di-effect',
        'repo',
        'check',
        'mcp',
        'render',
        '--profile',
        'default',
    )
    assert extract_di_effect_command_path(command) == (
        'repo',
        'check',
        'mcp',
        'render',
        '--profile',
        'default',
    )
    assert extract_di_effect_command_tokens('echo "unterminated') == ()


def test_command_plane_argv_resolution_normalizes_public_and_root_invocations() -> None:
    public_argv = ('di-effect', 'repo', 'check', 'mcp', 'render', '--profile', 'default')
    doctor_argv = (
        'python',
        '-m',
        'di_effect_cli.doctor',
        'repo',
        'check',
        'mcp',
        'render',
        '--profile',
        'default',
    )

    assert command_plane_path_from_argv(public_argv) == (
        'repo',
        'check',
        'mcp',
        'render',
        '--profile',
        'default',
    )
    assert command_plane_path_from_argv(doctor_argv) == (
        'repo',
        'check',
        'mcp',
        'render',
        '--profile',
        'default',
    )
    spec = resolve_command_plane_command_spec_from_argv(doctor_argv)
    assert spec is not None
    assert spec.tool_id == 'repo.check.mcp.render'
    assert resolve_command_plane_path_and_args_from_argv(doctor_argv) == (
        ('repo', 'check', 'mcp', 'render'),
        ('--profile', 'default'),
    )


def test_command_plane_tool_text_projects_registered_public_command() -> None:
    assert (
        build_command_plane_tool_text('repo.check.mcp.service-evidence')
        == 'di-effect repo check mcp service-evidence'
    )
    assert (
        build_command_plane_tool_text(
            'repo.check.mcp.render',
            '--profile',
            'default',
        )
        == 'di-effect repo check mcp render --profile default'
    )
    assert (
        build_command_plane_tool_text('repo.transition.packs', '--rail', 'capability')
        == 'di-effect repo transition packs --rail capability'
    )
    assert (
        build_command_plane_tool_text(
            'repo.transition.explain-profile',
            '--profile',
            'profile.json',
        )
        == 'di-effect repo transition explain-profile --profile profile.json'
    )
    assert (
        build_command_plane_tool_text(
            'repo.transition.profile-template',
            '--pack',
            'data-pipeline',
        )
        == 'di-effect repo transition profile-template --pack data-pipeline'
    )
    assert (
        build_command_plane_tool_text(
            'repo.transition.profile-check',
            '--profile',
            'profile.json',
        )
        == 'di-effect repo transition profile-check --profile profile.json'
    )
    assert (
        build_command_plane_tool_text('repo.transition.plan', '--profile', 'profile.json')
        == 'di-effect repo transition plan --profile profile.json'
    )
    assert (
        build_command_plane_tool_text(
            'repo.transition.run',
            '--profile',
            'profile.json',
            '--mode',
            'observe',
        )
        == 'di-effect repo transition run --profile profile.json --mode observe'
    )
    with pytest.raises(RuntimeError, match='tool is not registered on the command plane'):
        build_command_plane_tool_text('missing.tool')


def test_command_plane_command_specs_have_explicit_tool_ids() -> None:
    missing = [
        ' '.join(spec.path) for spec in iter_command_plane_command_specs() if not spec.tool_id
    ]

    assert missing == []


def test_command_plane_manifest_defaults_apply_to_catalog_and_extensions() -> None:
    """Registry payloads can omit common command fields without changing loaded specs."""
    base_spec = _tool_spec('ci.act', path=('ci', 'act'))
    assert base_spec.kind == 'typer_app'
    assert base_spec.prefix == ('run',)
    assert base_spec.callable_attr == 'main'
    assert base_spec.tool_id == 'ci.act'

    extension_spec = _tool_spec('resources.resolve', path=('resources', 'resolve'))
    assert extension_spec.kind == 'typer_app'
    assert extension_spec.load_module == 'di_effect_cli.resources.commands'
    assert extension_spec.prefix == ('resolve',)
    assert extension_spec.app_attr == 'app'
    assert extension_spec.callable_attr == 'main'
    assert extension_spec.tool_id == 'resources.resolve'

    transition_pack_spec = _tool_spec(
        'repo.transition.packs',
        path=('repo', 'transition', 'packs'),
        module='di_effect_tooling.repo.transition_packs.cli',
        importable=True,
    )
    assert transition_pack_spec.kind == 'callable'

    profile_explain_spec = _tool_spec(
        'repo.transition.explain-profile',
        path=('repo', 'transition', 'explain-profile'),
        module='di_effect_tooling.repo.transition_packs.profile_cli',
        importable=True,
    )
    assert profile_explain_spec.kind == 'callable'

    profile_template_spec = _tool_spec(
        'repo.transition.profile-template',
        path=('repo', 'transition', 'profile-template'),
        module='di_effect_tooling.repo.transition_packs.template_cli',
        importable=True,
    )
    assert profile_template_spec.kind == 'callable'

    profile_check_spec = _tool_spec(
        'repo.transition.profile-check',
        path=('repo', 'transition', 'profile-check'),
        module='di_effect_tooling.repo.transition_packs.profile_flow.check_cli',
        importable=True,
    )
    assert profile_check_spec.kind == 'callable'

    plan_spec = _tool_spec(
        'repo.transition.plan',
        path=('repo', 'transition', 'plan'),
        module='di_effect_tooling.repo.transition_packs.profile_flow.plan_cli',
        importable=True,
    )
    assert plan_spec.kind == 'callable'

    run_spec = _tool_spec(
        'repo.transition.run',
        path=('repo', 'transition', 'run'),
        module='di_effect_tooling.repo.transition_packs.profile_flow.run_cli',
        importable=True,
    )
    assert run_spec.kind == 'callable'

    cyclopts_spec = _tool_spec(
        'repo.branch.audit-forbidden-remote',
        path=('repo', 'branch', 'audit-forbidden-remote'),
        module='di_effect_tooling.repo.branch_promotion.cli.audit_forbidden_remote_branches',
        importable=True,
    )
    assert cyclopts_spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP

    cyclopts_spec = _tool_spec(
        'repo.branch.gitlab-admin',
        path=('repo', 'branch', 'gitlab-admin'),
        module='di_effect_tooling.repo.policy.checks.governance.gitlab.cli.branch_admin',
        importable=True,
    )
    assert cyclopts_spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP

    cyclopts_spec = _tool_spec(
        'repo.branch.promotion-policy',
        path=('repo', 'branch', 'promotion-policy'),
        module='di_effect_tooling.repo.branch_promotion.cli.promotion_policy',
        importable=True,
    )
    assert cyclopts_spec.kind == COMMAND_PLANE_KIND_CYCLOPTS_APP


def test_command_plane_manifest_loader_reuses_payload_cache(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Repeated registry loads should reuse already parsed JSON payloads in-process."""
    manifest_path = tmp_path / 'catalog.json'
    write_json_mapping_file(
        manifest_path,
        {
            'version': 1,
            'authority': CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH.as_posix(),
            'public_entrypoint': COMMAND_PLANE_PUBLIC_ENTRYPOINT,
            'groups': [],
            'commands': [],
        },
        indent=None,
        sort_keys=False,
    )
    calls = []
    original_load_json_mapping = manifest_module.load_json_mapping

    def _load_json_mapping(path: Path, **kwargs: object) -> object:
        calls.append(Path(path))
        return original_load_json_mapping(path, **kwargs)

    manifest_module.clear_command_plane_registry_payload_cache()
    monkeypatch.setattr(manifest_module, 'load_json_mapping', _load_json_mapping)
    try:
        manifest_module.load_command_plane_manifest(manifest_path)
        manifest_module.load_command_plane_manifest(manifest_path)
    finally:
        manifest_module.clear_command_plane_registry_payload_cache()

    assert calls == [manifest_path.resolve()]


def test_scoped_issue_check_specs_bind_declarations_directly() -> None:
    """Changed-scope issue checks bind through canonical module main declarations."""
    for tool_id in (
        'repo.check.boundaries.package-init',
        'repo.check.governance.changed-scope-guidance',
        'repo.check.governance.semantic-naming',
        'repo.check.policy.command-literals',
        'repo.check.quality.json-rendering',
    ):
        assert _tool_spec(tool_id).callable_attr == 'main'


def test_command_plane_command_specs_bind_only_importable_current_modules() -> None:
    stale_modules = []
    import_failures = []

    for spec in iter_command_plane_command_specs():
        for module_name in spec.bound_modules:
            if module_name.startswith('di_effect_tooling.repo.commands.'):
                stale_modules.append(f'{spec.tool_id}: {module_name}')
                continue
            try:
                importlib.import_module(module_name)
            except Exception as exc:
                import_failures.append(
                    f'{spec.tool_id}: {module_name}: {type(exc).__name__}: {exc}'
                )

    assert stale_modules == []
    assert import_failures == []


def test_command_plane_authority_files_do_not_reference_removed_repo_commands() -> None:
    static_authority_files = (
        Path('docs/guides/reference/runbook-registry.md'),
        CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH,
        Path('packages/di-effect-tooling/src/di_effect_tooling/repo/ci/catalog.py'),
        Path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime/execution/control.py'
        ),
        Path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime/preflight/cache_hits/core.py'
        ),
        Path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/scope/surfaces/governance.py'
        ),
        Path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/surface_registry/policy_surfaces.py'
        ),
    )
    authority_files = (
        *static_authority_files,
        *sorted(CLI_COMMAND_PLANE_REGISTRY_EXTENSION_DIR_REL_PATH.glob('*.json')),
    )
    issues = []

    for path in authority_files:
        text = read_text(path, encoding='utf-8')
        if 'di_effect_tooling.repo.commands' in text:
            issues.append(path.as_posix())

    assert issues == []


def test_command_plane_registry_manifest_is_cli_owned() -> None:
    manifest_path = resolve_cli_command_plane_registry_manifest_path()
    payload = load_json_mapping_file(manifest_path)
    extension_paths = sorted((manifest_path.parent / 'extensions').glob('*.json'))

    assert manifest_path.as_posix().endswith(
        CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH.as_posix()
    )
    assert payload['public_entrypoint'] == COMMAND_PLANE_PUBLIC_ENTRYPOINT
    defaults = payload['command_defaults']
    assert defaults['kind'] == 'typer_app'

    repeated_defaults = []
    for path in (manifest_path, *extension_paths):
        payload = load_json_mapping_file(path)
        payload_defaults = payload.get('command_defaults') or {}
        inherited_defaults = {} if path == manifest_path else defaults
        effective_defaults = {**inherited_defaults, **payload_defaults}
        commands = payload['commands']
        assert isinstance(commands, list)
        for index, command in enumerate(commands):
            assert isinstance(command, dict)
            if 'tool_id' in command:
                repeated_defaults.append(f'{path.name}:{index}: tool_id must be derived')
            repeated_defaults.extend(
                f'{path.name}:{index}: {key}'
                for key, value in effective_defaults.items()
                if key in command and command[key] == value
            )

    assert repeated_defaults == []


def test_command_plane_specs_without_override_fall_back_to_public_command() -> None:
    spec = _tool_spec('docs.build')
    assert spec.safe_example == spec.command


def test_docs_family_command_plane_specs_publish_public_paths() -> None:
    expected = {
        'docs.check.content': (
            ('docs', 'check', 'content'),
            'di-effect docs check content',
        ),
        'docs.check.governance': (
            ('docs', 'check', 'governance'),
            'di-effect docs check governance',
        ),
        'docs.check.quality': (
            ('docs', 'check', 'quality'),
            'di-effect docs check quality markdown-lint',
        ),
        'docs.decision': (
            ('docs', 'decision'),
            'di-effect docs decision check',
        ),
        'repo.check.layout.githooks': (
            ('repo', 'check', 'layout', 'githooks'),
            'di-effect repo check layout githooks',
        ),
        'repo.check.layout.package-pyproject': (
            (
                'repo',
                'check',
                'layout',
                'package-pyproject',
            ),
            'di-effect repo check layout package-pyproject',
        ),
        'repo.check.layout.repo-root': (
            ('repo', 'check', 'layout', 'repo-root'),
            'di-effect repo check layout repo-root',
        ),
        'repo.check.layout.python-blank-lines': (
            ('repo', 'check', 'layout', 'python-blank-lines'),
            'di-effect repo check layout python-blank-lines',
        ),
        'docs.create': (
            ('docs', 'create'),
            'di-effect docs create --title "Kernel Convergence" --path guides/kernel-convergence.md',
        ),
        'repo.check.layout.root-pyproject': (
            (
                'repo',
                'check',
                'layout',
                'root-pyproject',
            ),
            'di-effect repo check layout root-pyproject',
        ),
        'repo.check.layout.tests': (
            ('repo', 'check', 'layout', 'tests'),
            'di-effect repo check layout tests',
        ),
        'repo.check.layout.var': (
            ('repo', 'check', 'layout', 'var'),
            'di-effect repo check layout var',
        ),
    }

    for tool_id, (path, example) in expected.items():
        _tool_spec(tool_id, path=path, safe_example=example)


def test_temporal_runtime_command_plane_specs_match_available_runtime_modules() -> None:
    expected = {
        'repo.temporal.runtime': (
            ('repo', 'temporal', 'runtime'),
            'di_effect_tooling.repo.temporal_runtime.__main__',
        ),
        'repo.temporal.schedules': (
            ('repo', 'temporal', 'schedules'),
            'di_effect_tooling.repo.temporal_runtime.schedules.__main__',
        ),
        'repo.temporal.admin': (
            ('repo', 'temporal', 'admin'),
            'di_effect_tooling.repo.temporal_runtime.admin.__main__',
        ),
        'repo.temporal.worker': (
            ('repo', 'temporal', 'worker'),
            'di_effect_tooling.repo.temporal_runtime.worker.__main__',
        ),
        'repo.temporal.cycle': (
            ('repo', 'temporal', 'cycle'),
            'di_effect_tooling.repo.temporal_runtime.governance_cycle.__main__',
        ),
    }

    for tool_id, (path, module) in expected.items():
        _tool_spec(tool_id, path=path, module=module, importable=True)

    for tool_id in (
        'repo.temporal.report.capacity',
        'repo.temporal.report.migration-assessment',
    ):
        assert resolve_command_plane_command_spec_for_tool(tool_id) is None


def test_repo_openspec_family_command_plane_specs_publish_public_paths() -> None:
    _tool_spec(
        'repo.openspec.official',
        path=('repo', 'openspec', 'official'),
        safe_example='di-effect repo openspec official new change <slug>',
    )


def test_root_issue_family_command_plane_specs_use_semantic_cli_modules() -> None:
    expected = {
        'repo.check.boundaries.execution': (
            ('repo', 'check', 'boundaries', 'execution'),
            'di_effect_tooling.repo.policy.checks.cli.boundaries.execution.boundary',
        ),
        'repo.check.boundaries.execution-surface-private-access': (
            ('repo', 'check', 'boundaries', 'execution-surface-private-access'),
            'di_effect_tooling.repo.policy.checks.cli.boundaries.execution.surface_private_access',
        ),
        'repo.check.boundaries.generic-private-slabs': (
            ('repo', 'check', 'boundaries', 'generic-private-slabs'),
            'di_effect_tooling.repo.policy.checks.cli.boundaries.privacy.generic_slabs',
        ),
        'repo.check.boundaries.text': (
            ('repo', 'check', 'boundaries', 'text'),
            'di_effect_tooling.repo.policy.checks.cli.boundaries.content.text',
        ),
        'repo.check.policy.entrypoint-bootstrap': (
            ('repo', 'check', 'policy', 'entrypoint-bootstrap'),
            'di_effect_tooling.repo.policy.checks.cli.command_surfaces.entrypoint_bootstrap',
        ),
        'repo.check.policy.tool-shells': (
            ('repo', 'check', 'policy', 'tool-shells'),
            'di_effect_tooling.repo.policy.checks.cli.command_surfaces.tool_shells',
        ),
        'repo.check.paths.glob-selectors': (
            ('repo', 'check', 'paths', 'glob-selectors'),
            'di_effect_tooling.repo.policy.checks.cli.paths.glob_selectors',
        ),
        'repo.check.paths.resolution-wrappers': (
            ('repo', 'check', 'paths', 'resolution-wrappers'),
            'di_effect_tooling.repo.policy.checks.cli.paths.resolution_wrappers',
        ),
        'repo.check.governance.agent-directives': (
            ('repo', 'check', 'governance', 'agent-directives'),
            'di_effect_tooling.repo.policy.checks.cli.governance.policy.authority.directives',
        ),
        'repo.check.governance.control-plane-transport-access': (
            ('repo', 'check', 'governance', 'control-plane-transport-access'),
            'di_effect_tooling.repo.policy.checks.cli.governance.access.facts',
        ),
        'repo.check.governance.tooling-core-authority': (
            ('repo', 'check', 'governance', 'tooling-core-authority'),
            'di_effect_tooling.repo.policy.checks.cli.governance.authority.tooling_core',
        ),
        'repo.check.governance.allowlist-runtime-adoption': (
            ('repo', 'check', 'governance', 'allowlist-runtime-adoption'),
            'di_effect_tooling.repo.policy.checks.cli.governance.migration.allowlist',
        ),
        'repo.check.governance.surface-migration-closure': (
            ('repo', 'check', 'governance', 'surface-migration-closure'),
            'di_effect_tooling.repo.policy.checks.cli.governance.migration.closure',
        ),
        'repo.check.governance.changed-scope-access': (
            ('repo', 'check', 'governance', 'changed-scope-access'),
            'di_effect_tooling.repo.policy.checks.cli.governance.scope.access',
        ),
        'repo.check.imports.public': (
            ('repo', 'check', 'imports', 'public'),
            'di_effect_tooling.repo.policy.checks.cli.imports.public',
        ),
        'repo.check.imports.style': (
            ('repo', 'check', 'imports', 'style'),
            'di_effect_tooling.repo.policy.checks.cli.imports.style',
        ),
    }
    specs = [
        _tool_spec(tool_id, path=path, module=module)
        for tool_id, (path, module) in expected.items()
    ]

    assert {spec.tool_id: spec.callable_attr for spec in specs} == dict.fromkeys(expected, 'main')
    assert [spec.tool_id for spec in specs if spec.bound_module_aliases] == []


def test_callable_policy_check_specs_do_not_require_typer_apps() -> None:
    tool_ids = (
        'repo.check.boundaries.typevars',
        'repo.check.cli.framework',
        'repo.check.governance.policy-registry',
        'repo.check.governance.principle-coverage',
        'repo.check.governance.principle-registry',
        'repo.check.layout.githooks',
        'repo.check.layout.governed-python',
        'repo.check.layout.package-pyproject',
        'repo.check.layout.python-blank-lines',
        'repo.check.quality.format-selection',
        'repo.check.quality.format-template-schema',
    )

    for tool_id in tool_ids:
        spec = resolve_command_plane_command_spec_for_tool(tool_id)
        assert spec is not None
        assert spec.kind == COMMAND_PLANE_KIND_CALLABLE
        assert spec.prefix == ()
        module = importlib.import_module(spec.load_module or spec.module)
        assert hasattr(module, spec.callable_attr)


def test_command_plane_specs_reject_removed_root_issue_facades() -> None:
    assert [
        (spec.tool_id, module_name)
        for spec in iter_command_plane_command_specs()
        for module_name in _REMOVED_ROOT_ISSUE_FACADE_MODULES
        if module_name in spec.bound_modules
    ] == []
    for module_name in _REMOVED_ROOT_ISSUE_FACADE_MODULES:
        assert resolve_command_plane_command_spec_for_module(module_name) is None
        assert not _module_is_importable(module_name)
    for path in _REMOVED_ROOT_ISSUE_FACADE_PATHS:
        assert not path.exists()


def test_governance_authority_files_reject_removed_root_issue_facades() -> None:
    authority_paths = (
        Path('docs/guides/reference/runbook-registry.md'),
        CLI_COMMAND_PLANE_REGISTRY_MANIFEST_REL_PATH,
        *sorted(CLI_COMMAND_PLANE_REGISTRY_EXTENSION_DIR_REL_PATH.glob('*.json')),
        *Path('packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog').rglob('*.py'),
        *Path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime/preflight'
        ).rglob('*.py'),
        *Path('packages/di-effect-tooling/src/di_effect_tooling/repo/policy/scope/surfaces').rglob(
            '*.py'
        ),
        *Path(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/surface_registry'
        ).rglob('*.py'),
    )
    forbidden_tokens = (
        *_REMOVED_ROOT_ISSUE_FACADE_MODULES,
        *[path.as_posix() for path in _REMOVED_ROOT_ISSUE_FACADE_PATHS],
    )
    issues = [
        f'{path.as_posix()}:{token}'
        for path in authority_paths
        for token in forbidden_tokens
        if path.is_file() and token in read_text(path, encoding='utf-8')
    ]

    assert issues == []


def test_command_plane_module_lookup_resolves_canonical_modules() -> None:
    expected = {
        'di_effect_tooling.repo.package.build.control': 'repo.package.build',
        'di_effect_tooling.repo.package.cli.metadata.requirements': ('repo.package.requirements'),
        'di_effect_tooling.repo.package.metadata.build.sync_targets': (
            'repo.package.build-targets'
        ),
        'di_effect_tooling.repo.package.metadata.consistency.sync_metadata': (
            'repo.package.metadata.sync'
        ),
        'di_effect_tooling.repo.package.metadata.consistency.sync_policy': (
            'repo.package.metadata.policy'
        ),
        'di_effect_tooling.repo.requirements.cli.dev': 'repo.requirements.dev',
        'di_effect_tooling.repo.requirements.cli.optional_groups': (
            'repo.requirements.optional-groups'
        ),
        'di_effect_tooling.repo.tool_stack.sync.lists': 'repo.tool-stack.sync-lists',
        'di_effect_tooling.repo.quality_tool_inventory.cli.coverage': (
            'repo.quality-inventory.check'
        ),
        'di_effect_tooling.mcp.runtime.configuration.projections.local_clients': (
            'workspace.mcp.sync-local-clients'
        ),
        'di_effect_tooling.mcp.runtime.configuration.projections.pkgdata': (
            'workspace.mcp.sync-pkgdata'
        ),
        'di_effect_tooling.mcp.runtime.configuration.projections.examples': (
            'workspace.mcp.sync-examples'
        ),
        'di_effect_tooling.mcp.runtime.configuration.projections.construct_profile': (
            'workspace.mcp.construct-profile'
        ),
        'di_effect_tooling.mcp.runtime.configuration.projections.explain_profile': (
            'workspace.mcp.explain-profile'
        ),
        'di_effect_tooling.mcp.runtime.operations.smoke_command': 'workspace.mcp.smoke',
        'di_effect_tooling.mcp.servers.control_plane': ('workspace.mcp.server.control-plane'),
        'di_effect_tooling.mcp.servers.runbook': 'workspace.mcp.server.runbook',
        'di_effect_tooling.mcp.servers.spec_native': ('workspace.mcp.server.spec-native'),
        'di_effect_tooling.mcp.servers.ssot': 'workspace.mcp.server.ssot',
        'di_effect_tooling.openspec.cli.official': 'repo.openspec.official',
        'di_effect_tooling.docs.docos.registry.cli.create': 'docs.create',
        'di_effect_tooling.repo.workspace.ide.control': 'workspace.ide.apply',
        'di_effect_tooling.work_tracking.runtime.cli.provider': (
            'repo.check.runtime.work-tracking.provider-status'
        ),
        'di_effect_tooling.work_tracking.sync.project': 'repo.workflow.projection',
        'di_effect_tooling.work_tracking.sync.reconcile': 'repo.workflow.reconcile',
        'di_effect_tooling.repo.docs.governance.cli.runbook_inventory_check': (
            'docs.inventory.check'
        ),
        'di_effect_tooling.workflow.execution.delivery.control': 'repo.workflow.data-platform',
        'di_effect_tooling.workflow.execution.snapshots.daily.control': (
            'repo.workflow.daily-snapshot'
        ),
        'di_effect_tooling.workflow.execution.orchestration.cli.web_flask': (
            'repo.workflow.wsgi-service'
        ),
        'di_effect_tooling.python.cli.ruff': 'repo.check.quality.ruff',
    }
    for module_name, tool_id in expected.items():
        _module_spec(module_name, tool_id=tool_id)


def test_command_plane_opportunity_specs_use_canonical_aggregate_module_without_aliases() -> None:
    specs = [
        spec
        for spec in iter_command_plane_command_specs()
        if spec.tool_id.startswith('repo.opportunity.')
    ]

    assert specs
    assert {spec.module for spec in specs} == {
        'di_effect_tooling.repo.opportunity.cli.command',
    }
    assert [spec.tool_id for spec in specs if spec.bound_module_aliases] == []


def test_command_plane_module_lookup_rejects_removed_retired_modules() -> None:
    for module_name in (
        'di_effect_tooling.docs.quality.markdown.lint_runtime',
        'di_effect_tooling.repo.opportunity.cli.refactor.scan.command',
        'di_effect_tooling.repo.opportunity.cli.refactor.graph.index',
        'di_effect_tooling.repo.opportunity.cli.refactor.recommendations',
        'di_effect_tooling.repo.opportunity.cli.refactor.destructive.lane',
        'di_effect_tooling.repo.opportunity.refactor.tuning.weights',
        'di_effect_tooling.repo.opportunity.refactor.tuning.sync_policy',
        'di_effect_tooling.repo.skill_discovery.cli.scan',
        'di_effect_tooling.repo.skill_discovery.cli.weights',
        'di_effect_tooling.repo.skill_discovery.cli.sync_policy',
        'di_effect_tooling.repo.opportunity.cli.learning.tune',
        'di_effect_tooling.repo.opportunity.cli.style.autopilot',
        'di_effect_tooling.repo.commands.maintenance.opportunity.refactor.scan',
        'di_effect_tooling.repo.commands.maintenance.opportunity.refactor.graph_index',
        'di_effect_tooling.repo.commands.maintenance.opportunity.refactor.recommendations',
        'di_effect_tooling.repo.commands.maintenance.opportunity.refactor.destructive_lane',
        'di_effect_tooling.repo.commands.maintenance.opportunity.refactor.tuning.weights',
        'di_effect_tooling.repo.commands.maintenance.opportunity.refactor.tuning.sync_policy',
        'di_effect_tooling.repo.commands.maintenance.opportunity.skill.scan',
        'di_effect_tooling.repo.commands.maintenance.opportunity.skill.tuning.weights',
        'di_effect_tooling.repo.commands.maintenance.opportunity.skill.tuning.sync_policy',
        'di_effect_tooling.repo.commands.maintenance.opportunity.learning_tune',
        'di_effect_tooling.repo.commands.maintenance.opportunity.style_autopilot',
        'di_effect_tooling.repo.commands.maintenance.cleanup.artifacts',
        'di_effect_tooling.repo.commands.maintenance.normalize.layout.state.var',
        'di_effect_tooling.repo.commands.checks.config.automation.quality_tooling_inventory',
        'di_effect_tooling.repo.commands.checks.cli.inventory',
    ):
        assert resolve_command_plane_command_spec_for_module(module_name) is None


def test_retired_governance_kernel_command_surfaces_stay_absent() -> None:
    retired_tool_ids = (
        'repo.governance.universal-gate',
        'repo.governance.kernel',
        'repo.governance.report.universal-gate',
        'repo.governance.report.appendix',
        'repo.governance.report.mapping',
        'repo.governance.report.policy-registry-json',
        'repo.governance.report.scorecard',
    )
    for tool_id in retired_tool_ids:
        assert resolve_command_plane_command_spec_for_tool(tool_id) is None

    assert not (
        CLI_COMMAND_PLANE_REGISTRY_EXTENSION_DIR_REL_PATH / 'governance_kernel.json'
    ).exists()
    assert not Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/kernel'
    ).exists()
