"""Tests for generate command-kernel wrappers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.generate import export_gitlab_branch_governance_admin
from scripts.generate import generate_completions
from scripts.generate import generate_dev_requirements
from scripts.generate import generate_governance_mapping
from scripts.generate import generate_optional_requirement_groups
from scripts.generate import generate_package_requirements
from scripts.generate import generate_policy_appendix
from scripts.generate import generate_pyproject_layout
from scripts.generate import generate_quality_tool_inventory
from scripts.generate import generate_repo_ontology_view
from scripts.generate import generate_resource_registry
from scripts.generate import resource_tool

# ============================================================================
# Test Data
# ============================================================================

GENERATE_CASES = (
    (
        generate_resource_registry,
        {
            'packs_root': 'resources/packs',
            'registry': 'var/resources/registry.json',
            'lock': 'var/resources/lock.json',
            'release': '2026.04',
            'check': True,
        },
        {
            'packs_root': 'resources/packs',
            'registry': 'var/resources/registry.json',
            'lock': 'var/resources/lock.json',
            'release': '2026.04',
            'check': True,
        },
    ),
    (
        generate_package_requirements,
        {
            'package': ['di-effect-core'],
            'output_dir': '.config/requirements/generated',
            'check': True,
        },
        {
            'package': ['di-effect-core'],
            'output_dir': '.config/requirements/generated',
            'check': True,
        },
    ),
    (
        generate_dev_requirements,
        {
            'output': '.config/requirements/requirements-dev.txt',
            'check': True,
            'include_internal': True,
        },
        {
            'output': '.config/requirements/requirements-dev.txt',
            'check': True,
            'include_internal': True,
        },
    ),
    (
        generate_governance_mapping,
        {
            'output': Path('var/reports/governance_mapping.json'),
            'output_md': Path('var/reports/governance_mapping.md'),
            'docs_output': Path('docs/_generated/governance_mapping.md'),
            'check': True,
        },
        {
            'output': Path('var/reports/governance_mapping.json'),
            'output_md': Path('var/reports/governance_mapping.md'),
            'docs_output': Path('docs/_generated/governance_mapping.md'),
            'check': True,
        },
    ),
    (
        generate_repo_ontology_view,
        {
            'output': Path('var/reports/repo_ontology.json'),
            'output_md': Path('var/reports/repo_ontology.md'),
            'check': True,
        },
        {
            'output': Path('var/reports/repo_ontology.json'),
            'output_md': Path('var/reports/repo_ontology.md'),
            'check': True,
        },
    ),
    (
        export_gitlab_branch_governance_admin,
        {
            'format_name': 'json',
            'output': Path('var/reports/gitlab_admin.json'),
            'check': True,
        },
        {
            'format_name': 'json',
            'output': Path('var/reports/gitlab_admin.json'),
            'check': True,
        },
    ),
    (
        generate_pyproject_layout,
        {
            'package': ['di-effect-core'],
            'check': True,
        },
        {
            'package': ['di-effect-core'],
            'check': True,
        },
    ),
    (
        generate_optional_requirement_groups,
        {'check': True},
        {'check': True},
    ),
    (
        generate_quality_tool_inventory,
        {
            'output': Path('var/reports/quality_inventory.json'),
            'output_md': Path('var/reports/quality_inventory.md'),
            'check': True,
        },
        {
            'output': Path('var/reports/quality_inventory.json'),
            'output_md': Path('var/reports/quality_inventory.md'),
            'check': True,
        },
    ),
)

RESOURCE_LOCAL_CASES = (
    (
        resource_tool.add,
        'run_resource_add',
        {
            'name': 'positions_snapshot',
            'resource_type': 'sql',
            'pack': 'examples',
            'scope': 'analytics',
            'domain': ['quant'],
            'dialect': 'postgresql',
            'version': 'v2',
            'filename': None,
            'content': 'select 1;',
            'overwrite': True,
            'no_lock': True,
            'packs_root': 'resources/packs',
            'registry': 'var/resources/registry.json',
            'lock_path': 'var/resources/lock.json',
            'release': '2026.04',
        },
        {
            'name': 'positions_snapshot',
            'resource_type': 'sql',
            'pack': 'examples',
            'scope': 'analytics',
            'domain': ['quant'],
            'dialect': 'postgresql',
            'version': 'v2',
            'filename': None,
            'content': 'select 1;',
            'overwrite': True,
            'no_lock': True,
            'packs_root': 'resources/packs',
            'registry': 'var/resources/registry.json',
            'lock': 'var/resources/lock.json',
            'release': '2026.04',
        },
    ),
    (
        resource_tool.init_pack,
        'run_resource_init_pack',
        {
            'name': 'demo-pack',
            'org': 'di-effect',
            'version': '0.2.0',
            'description': 'Demo pack',
            'scripts_root': 'scripts',
            'types': ['sql', 'ddb'],
            'owners': ['repoos'],
            'tags': ['demo'],
            'registry': 'var/resources/registry.json',
            'packs_root': 'resources/packs',
            'with_metadata': True,
            'overwrite': True,
        },
        {
            'name': 'demo-pack',
            'org': 'di-effect',
            'version': '0.2.0',
            'description': 'Demo pack',
            'scripts_root': 'scripts',
            'types': ['sql', 'ddb'],
            'owners': ['repoos'],
            'tags': ['demo'],
            'registry': 'var/resources/registry.json',
            'packs_root': 'resources/packs',
            'with_metadata': True,
            'overwrite': True,
        },
    ),
    (
        resource_tool.metadata,
        'run_resource_metadata',
        {
            'uri': 'sql://examples/analytics/positions_snapshot.sql',
            'pack': 'examples',
            'path': 'resources/packs/examples/metadata.toml',
            'owner': 'repoos',
            'tags': ['alpha'],
            'add_tags': ['beta'],
            'deprecated': True,
            'packs_root': 'resources/packs',
        },
        {
            'uri': 'sql://examples/analytics/positions_snapshot.sql',
            'pack': 'examples',
            'path': 'resources/packs/examples/metadata.toml',
            'owner': 'repoos',
            'tags': ['alpha'],
            'add_tags': ['beta'],
            'deprecated': True,
            'packs_root': 'resources/packs',
        },
    ),
    (
        resource_tool.sources_list,
        'run_resource_sources_list',
        {'path': 'resources/pack-sources.toml'},
        {'path': 'resources/pack-sources.toml'},
    ),
    (
        resource_tool.sources_add,
        'run_resource_sources_add',
        {
            'root': 'resources/packs/custom',
            'name': 'custom',
            'mode': 'rw',
            'trust': 'internal',
            'readonly': True,
            'notes': 'owned by repoos',
            'path': 'resources/pack-sources.toml',
        },
        {
            'root': 'resources/packs/custom',
            'name': 'custom',
            'mode': 'rw',
            'trust': 'internal',
            'readonly': True,
            'notes': 'owned by repoos',
            'path': 'resources/pack-sources.toml',
        },
    ),
    (
        resource_tool.audit,
        'run_resource_audit',
        {
            'path': 'var/audit/resource_audit.jsonl',
            'group_by': 'pack',
            'top': 5,
        },
        {
            'path': 'var/audit/resource_audit.jsonl',
            'group_by': 'pack',
            'top': 5,
        },
    ),
)

RESOURCE_REGISTRY_CASES = (
    (
        resource_tool.lock,
        {
            'packs_root': 'resources/packs',
            'registry': 'var/resources/registry.json',
            'lock_path': 'var/resources/lock.json',
            'release': '2026.04',
        },
        {
            'packs_root': 'resources/packs',
            'registry': 'var/resources/registry.json',
            'lock': 'var/resources/lock.json',
            'release': '2026.04',
            'check': False,
        },
    ),
    (
        resource_tool.check,
        {
            'packs_root': 'resources/packs',
            'registry': 'var/resources/registry.json',
            'lock_path': 'var/resources/lock.json',
            'release': '2026.04',
        },
        {
            'packs_root': 'resources/packs',
            'registry': 'var/resources/registry.json',
            'lock': 'var/resources/lock.json',
            'release': '2026.04',
            'check': True,
        },
    ),
)


def _retired_entrypoint_token() -> str:
    return ''.join(('apply_', 'cli_', 'options('))


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(('module', 'run_kwargs', 'expected_fields'), GENERATE_CASES)
def test_generate_run_prepares_cli_args_before_dispatch_residual(
    monkeypatch,
    module,
    run_kwargs: dict,
    expected_fields: dict,
) -> None:
    calls = {}
    ctx = SimpleNamespace()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        return SimpleNamespace(**kwargs)

    def _fake_run(args):
        calls['run_args'] = args
        return 23

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(module, '_run', _fake_run)

    code = module.run(
        ctx=ctx,
        config_path='tooling.toml',
        config_section='scripts.generate',
        log_json=True,
        **run_kwargs,
    )

    assert code == 23
    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs']['script_path'] == Path(module.__file__)
    assert calls['prepare_kwargs']['config_path'] == 'tooling.toml'
    assert calls['prepare_kwargs']['config_section'] == 'scripts.generate'
    assert calls['prepare_kwargs']['log_json'] is True
    for field, value in expected_fields.items():
        assert calls['prepare_kwargs'][field] == value
        assert getattr(calls['run_args'], field) == value


def test_generate_completions_prepares_cli_args_before_dispatch_residual(monkeypatch) -> None:
    calls = {}
    ctx = SimpleNamespace()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        return SimpleNamespace(**kwargs)

    def _fake_run_generation(**kwargs):
        calls['run_kwargs'] = dict(kwargs)
        return 29

    monkeypatch.setattr(generate_completions, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(generate_completions, '_run_generation', _fake_run_generation)

    code = generate_completions.run(
        ctx=ctx,
        output_dir='dist/completions',
        shells=['bash', 'zsh'],
        check=True,
        jobs=4,
        paths=[Path('scripts/run')],
        config_path='tooling.toml',
        config_section='scripts.generate.generate_completions',
        log_json=True,
    )

    assert code == 29
    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs']['script_path'] == Path(generate_completions.__file__)
    assert calls['run_kwargs'] == {
        'output_dir': 'dist/completions',
        'shells': ['bash', 'zsh'],
        'check': True,
        'jobs': 4,
        'paths': [Path('scripts/run')],
    }


def test_generate_policy_appendix_prepares_cli_args_before_dispatch_residual(monkeypatch) -> None:
    calls = {}
    ctx = SimpleNamespace()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        return SimpleNamespace(**kwargs)

    monkeypatch.setattr(generate_policy_appendix, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(generate_policy_appendix, '_run', lambda: 31)

    code = generate_policy_appendix.run(
        ctx=ctx,
        config_path='tooling.toml',
        config_section='scripts.generate.generate_policy_appendix',
        log_json=True,
    )

    assert code == 31
    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs']['script_path'] == Path(generate_policy_appendix.__file__)


@pytest.mark.parametrize(('command', 'run_kwargs', 'expected_fields'), RESOURCE_REGISTRY_CASES)
def test_resource_tool_registry_commands_prepare_cli_args_before_dispatch_residual(
    monkeypatch,
    command,
    run_kwargs: dict,
    expected_fields: dict,
) -> None:
    calls = {}
    ctx = SimpleNamespace()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        return SimpleNamespace(**kwargs)

    def _fake_registry_run(args):
        calls['run_args'] = args
        return 37

    monkeypatch.setattr(resource_tool, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(resource_tool.registry_tool, '_run', _fake_registry_run)

    code = command(
        ctx=ctx,
        config_path='tooling.toml',
        config_section='scripts.generate.resource_tool',
        log_json=True,
        **run_kwargs,
    )

    assert code == 37
    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs']['script_path'] == Path(resource_tool.__file__)
    for field, value in expected_fields.items():
        assert calls['prepare_kwargs'][field] == value
        assert getattr(calls['run_args'], field) == value


@pytest.mark.parametrize(
    ('command', 'runner_attr', 'run_kwargs', 'expected_fields'),
    RESOURCE_LOCAL_CASES,
)
def test_resource_tool_local_commands_prepare_cli_args_before_dispatch_residual(
    monkeypatch,
    command,
    runner_attr: str,
    run_kwargs: dict,
    expected_fields: dict,
) -> None:
    calls = {}
    ctx = SimpleNamespace()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        return SimpleNamespace(**kwargs)

    def _fake_runner(args):
        calls['run_args'] = args
        return 41

    monkeypatch.setattr(resource_tool, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(resource_tool, runner_attr, _fake_runner)

    code = command(
        ctx=ctx,
        config_path='tooling.toml',
        config_section='scripts.generate.resource_tool',
        log_json=True,
        **run_kwargs,
    )

    assert code == 41
    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs']['script_path'] == Path(resource_tool.__file__)
    for field, value in expected_fields.items():
        assert calls['prepare_kwargs'][field] == value
        assert getattr(calls['run_args'], field) == value


def test_resource_tool_health_prepares_cli_args_before_dispatch_residual(monkeypatch) -> None:
    calls = {}
    ctx = SimpleNamespace()

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        return SimpleNamespace(**kwargs)

    monkeypatch.setattr(resource_tool, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(resource_tool, 'run_resource_health', lambda args: 43)

    code = resource_tool.health(
        ctx=ctx,
        config_path='tooling.toml',
        config_section='scripts.generate.resource_tool',
        log_json=True,
    )

    assert code == 43
    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs']['script_path'] == Path(resource_tool.__file__)


@pytest.mark.parametrize(
    'module',
    [
        export_gitlab_branch_governance_admin,
        generate_completions,
        generate_dev_requirements,
        generate_governance_mapping,
        generate_optional_requirement_groups,
        generate_package_requirements,
        generate_policy_appendix,
        generate_pyproject_layout,
        generate_quality_tool_inventory,
        generate_repo_ontology_view,
        generate_resource_registry,
        resource_tool,
    ],
)
def test_generate_main_delegates_to_run_app_residual(monkeypatch, module) -> None:
    monkeypatch.setattr(module, 'run_app', lambda *_args, **_kwargs: 9)

    assert module.main() == 9


def test_scripts_generate_do_not_use_retired_entrypoint_residual() -> None:
    root = Path(__file__).resolve().parents[3]
    offenders = []
    token = _retired_entrypoint_token()

    for path in sorted((root / 'scripts' / 'generate').rglob('*.py')):
        if token in path.read_text(encoding='utf-8'):
            offenders.append(path.relative_to(root).as_posix())

    assert offenders == []
