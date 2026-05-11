"""Tests for di_effect_tooling.repo.policy.checks.cli.boundaries.imports.contracts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.process.changed_scope as process_changed_scope
import di_effect_tooling.process.control_plane_env as control_plane_env
import di_effect_tooling.repo.policy.checks.cli.boundaries.imports.contracts as module
import di_effect_tooling.repo.policy.contracts.imports.boundary.scope.files as import_boundary_scope
import di_effect_tooling.repo.runtime.changed_scope.governance_facts.payload as governance_facts
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_tooling.repo.policy.contracts.imports.boundary.scope.fingerprint import (
    cache_key as import_boundary_cache_key,
)
from tests._factories import write_text_fixture
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_lines
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_reports
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import (
    patch_fingerprint_cache_hit,
)

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture(autouse=True)
def _clear_changed_scope(monkeypatch: pytest.MonkeyPatch) -> None:
    process_changed_scope._GOVERNANCE_FACTS_CACHE = ('', None, None)  # noqa: SLF001
    monkeypatch.delenv(control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV, raising=False)


# ============================================================================
# Private Helpers
# ============================================================================


def _patch_boundary_files(monkeypatch: pytest.MonkeyPatch, *paths: Path) -> None:
    monkeypatch.setattr(
        import_boundary_scope,
        'resolve_boundary_files',
        lambda root, env=None, scan_roots=None: list(paths),  # noqa: ARG005
    )


# ============================================================================
# Tests
# ============================================================================


def test_collect_internal_module_boundary_violations_flags_forbidden_import(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands' / 'runner.py'
    write_text_fixture(path, 'import di_effect_core.injector.plan_ops\n')
    _patch_boundary_files(monkeypatch, path)
    monkeypatch.setattr(
        module,
        '_forbidden_internal_prefixes',
        lambda: ('di_effect_core.injector',),
    )

    violations = module._collect_internal_module_boundary_violations(tmp_path)  # noqa: SLF001

    assert any(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/runner.py:1' in item
        for item in violations
    )
    assert any('di_effect_core.injector.plan_ops' in item for item in violations)


def test_collect_internal_module_boundary_violations_skips_exempt_paths(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'di-effect-core' / 'src' / 'runtime.py',
        'import di_effect_core.injector.plan_ops\n',
    )

    violations = module._collect_internal_module_boundary_violations(tmp_path)  # noqa: SLF001

    assert violations == []


def test_collect_internal_module_boundary_violations_flags_shadowing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / 'tools' / 'shadow.py'
    write_text_fixture(
        path,
        'def Result():\n    return 1\n\nInjector = object()\n',
    )
    _patch_boundary_files(monkeypatch, path)
    monkeypatch.setattr(module, '_forbidden_core_primitives', lambda: {'Result', 'Injector'})

    violations = module._collect_internal_module_boundary_violations(tmp_path)  # noqa: SLF001

    assert any('function "Result" shadows core primitive' in item for item in violations)
    assert any('assignment "Injector" shadows core primitive' in item for item in violations)


def test_collect_internal_module_boundary_violations_flags_owner_bound_import_outside_owner(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/docs/runtime/mdformat.py'
    write_text_fixture(
        path,
        'from di_effect_tooling.repo.host_env.runtime.commands import HOST_ENV_APPLY_COMMAND\n',
    )
    _patch_boundary_files(monkeypatch, path)
    monkeypatch.setattr(
        module,
        '_forbidden_module_import_rows',
        lambda: [
            TestNamespace(
                module='di_effect_tooling.repo.host_env.runtime.commands',
                allowed_path_prefixes=(),
            )
        ],
    )

    violations = module._collect_internal_module_boundary_violations(tmp_path)  # noqa: SLF001

    assert violations == [
        'packages/di-effect-tooling/src/di_effect_tooling/docs/runtime/mdformat.py:1: forbidden owner-bound module import outside allowed boundary: '
        'di_effect_tooling.repo.host_env.runtime.commands'
    ]


def test_collect_internal_module_boundary_violations_forbids_removed_module_inside_owner(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = (
        tmp_path
        / 'packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/runtime/requirements_sync.py'
    )
    write_text_fixture(
        path,
        'from di_effect_tooling.repo.host_env.runtime.commands import HOST_ENV_APPLY_COMMAND\n',
    )
    _patch_boundary_files(monkeypatch, path)
    monkeypatch.setattr(
        module,
        '_forbidden_module_import_rows',
        lambda: [
            TestNamespace(
                module='di_effect_tooling.repo.host_env.runtime.commands',
                allowed_path_prefixes=(),
            )
        ],
    )

    violations = module._collect_internal_module_boundary_violations(tmp_path)  # noqa: SLF001

    assert violations == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/runtime/requirements_sync.py:1: forbidden owner-bound module import outside allowed boundary: '
        'di_effect_tooling.repo.host_env.runtime.commands'
    ]


def test_collect_internal_module_boundary_violations_flags_forbidden_package_root_import(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/demo.py'
    write_text_fixture(
        path,
        'from di_effect_tooling.mcp.runtime.configuration.schema import require_mapping\n',
    )
    _patch_boundary_files(monkeypatch, path)
    monkeypatch.setattr(
        module,
        '_forbidden_module_import_rows',
        lambda: [
            TestNamespace(
                module='di_effect_tooling.mcp.runtime.configuration.schema',
                allowed_path_prefixes=(),
            )
        ],
    )

    violations = module._collect_internal_module_boundary_violations(tmp_path)  # noqa: SLF001

    assert violations == [
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/demo.py:1: forbidden owner-bound module import outside allowed boundary: '
        'di_effect_tooling.mcp.runtime.configuration.schema'
    ]


def test_collect_internal_module_boundary_violations_allows_forbidden_package_submodule_import(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/demo.py'
    write_text_fixture(
        path,
        'from di_effect_tooling.mcp.runtime.configuration.schema.requirements import require_mapping\n',
    )
    _patch_boundary_files(monkeypatch, path)
    monkeypatch.setattr(
        module,
        '_forbidden_module_import_rows',
        lambda: [
            TestNamespace(
                module='di_effect_tooling.mcp.runtime.configuration.schema',
                allowed_path_prefixes=(),
            )
        ],
    )

    violations = module._collect_internal_module_boundary_violations(tmp_path)  # noqa: SLF001

    assert violations == []


def test_collect_internal_module_boundary_violations_flags_retired_mcp_normalize_profile_import(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    retired_module = 'di_effect_tooling.mcp.runtime.assembly.normalize.profiles.names'
    path = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/demo.py'
    write_text_fixture(path, f'from {retired_module} import normalize_names\n')
    _patch_boundary_files(monkeypatch, path)
    monkeypatch.setattr(
        module,
        '_forbidden_module_import_rows',
        lambda: [
            TestNamespace(
                module=retired_module,
                allowed_path_prefixes=(),
            )
        ],
    )

    violations = module._collect_internal_module_boundary_violations(tmp_path)  # noqa: SLF001

    assert violations == [
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/demo.py:1: forbidden owner-bound module import outside allowed boundary: '
        'di_effect_tooling.mcp.runtime.assembly.normalize.profiles.names'
    ]


def test_collect_internal_module_boundary_violations_flags_retired_mcp_flat_schema_import(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    retired_module = 'di_effect_tooling.mcp.runtime.configuration.schema_requirements'
    path = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/demo.py'
    write_text_fixture(path, f'from {retired_module} import require_mapping\n')
    _patch_boundary_files(monkeypatch, path)
    monkeypatch.setattr(
        module,
        '_forbidden_module_import_rows',
        lambda: [
            TestNamespace(
                module=retired_module,
                allowed_path_prefixes=(),
            )
        ],
    )

    violations = module._collect_internal_module_boundary_violations(tmp_path)  # noqa: SLF001

    assert violations == [
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/demo.py:1: forbidden owner-bound module import outside allowed boundary: '
        'di_effect_tooling.mcp.runtime.configuration.schema_requirements'
    ]


def test_collect_internal_module_boundary_violations_flags_module_imported_as_package(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / 'packages/di-effect-cli/src/di_effect_cli/doctor/commands/init_command.py'
    module_file = (
        tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults.py'
    )
    write_text_fixture(module_file, 'COMPLETIONS_ARTIFACTS_ROOT = "var/artifacts/completions"\n')
    write_text_fixture(
        path,
        'from di_effect_tooling.repo.artifact_defaults.workspace.completions import COMPLETIONS_ARTIFACTS_ROOT\n',
    )
    _patch_boundary_files(monkeypatch, path)
    monkeypatch.setattr(module, '_forbidden_module_import_rows', tuple)

    violations = module._collect_internal_module_boundary_violations(tmp_path)  # noqa: SLF001

    assert violations == [
        'packages/di-effect-cli/src/di_effect_cli/doctor/commands/init_command.py:1: repository module imported as a package: '
        'di_effect_tooling.repo.artifact_defaults.workspace.completions extends non-package module '
        'di_effect_tooling.repo.artifact_defaults'
    ]


def test_collect_source_scope_violations_flags_disallowed_package(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / 'tools' / 'runner.py'
    write_text_fixture(
        path,
        'import di_effect_tooling\nimport di_effect_governance\n',
    )
    _patch_boundary_files(monkeypatch, path)
    monkeypatch.setattr(
        module,
        '_ordered_source_scope_rows',
        lambda: [TestNamespace(path_prefix='tools/', source_scope_id='act:repo-tools')],
    )
    monkeypatch.setattr(
        module,
        '_allowed_target_packages_by_path_prefix',
        lambda: {'tools/': {'di-effect-tooling'}},
    )
    monkeypatch.setattr(module, '_scan_roots', lambda: ('tools',))

    violations = module._collect_source_scope_violations(tmp_path)  # noqa: SLF001

    assert len(violations) == 1
    assert 'di-effect-governance' in violations[0]
    assert 'act:repo-tools' in violations[0]


def test_collect_source_scope_violations_flags_missing_scope(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / 'tools' / 'runner.py'
    write_text_fixture(path, 'import di_effect_tooling\n')
    _patch_boundary_files(monkeypatch, path)
    monkeypatch.setattr(module, '_ordered_source_scope_rows', list)
    monkeypatch.setattr(module, '_allowed_target_packages_by_path_prefix', dict)
    monkeypatch.setattr(module, '_scan_roots', lambda: ('tools',))

    violations = module._collect_source_scope_violations(tmp_path)  # noqa: SLF001

    assert violations == [
        'tools/runner.py:1: source scope is undefined; update import_boundary_contracts.toml [source_scope]'
    ]


def test_collect_source_scope_violations_prefers_more_specific_scope(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        tmp_path
        / 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands'
        / 'smoke'
        / 'runner.py',
        'import di_effect_orchestration\n',
    )
    monkeypatch.setattr(
        module,
        '_ordered_source_scope_rows',
        lambda: [
            TestNamespace(
                path_prefix='packages/di-effect-tooling/src/di_effect_tooling/repo/commands/smoke/',
                source_scope_id='act:repo-command-smoke',
            ),
            TestNamespace(
                path_prefix='packages/di-effect-tooling/src/di_effect_tooling/repo/commands/',
                source_scope_id='act:repo-command-surfaces',
            ),
        ],
    )
    monkeypatch.setattr(
        module,
        '_allowed_target_packages_by_path_prefix',
        lambda: {
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/': {
                'di-effect-tooling'
            },
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/smoke/': {
                'di-effect-orchestration'
            },
        },
    )
    monkeypatch.setattr(
        module,
        '_scan_roots',
        lambda: ('packages/di-effect-tooling/src/di_effect_tooling/repo/commands',),
    )

    violations = module._collect_source_scope_violations(tmp_path)  # noqa: SLF001

    assert violations == []


def test_collect_contract_topology_violations_flags_unknown_target_package(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        module,
        '_ordered_source_scope_rows',
        lambda: [
            TestNamespace(
                path_prefix='packages/di-effect-tooling/src/di_effect_tooling/repo/commands/',
                source_scope_id='act:repo-command-surfaces',
            )
        ],
    )
    monkeypatch.setattr(
        module,
        '_allowed_target_packages_by_path_prefix',
        lambda: {
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/': {
                'di-effect-tooling',
                'di-effect-retired',
            }
        },
    )
    monkeypatch.setattr(
        module, '_package_topology_by_name', lambda: {'di-effect-tooling': object()}
    )

    violations = module._collect_contract_topology_violations()  # noqa: SLF001

    assert violations == [
        'import_boundary_contracts.toml: source scope "packages/di-effect-tooling/src/di_effect_tooling/repo/commands/" (act:repo-command-surfaces) references '
        "unknown or retired package 'di-effect-retired'"
    ]


def test_collect_internal_module_boundary_violations_scopes_to_manifest_files(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manifest = tmp_path / 'governance-facts.json'
    write_text_fixture(
        tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands' / 'runner.py',
        'import di_effect_core.injector.plan_ops\n',
    )
    write_text_fixture(tmp_path / 'tools' / 'ignored.py', 'def Result():\n    return 1\n')
    write_json_mapping(
        manifest,
        governance_facts.build_governance_facts_payload(
            paths=['packages/di-effect-tooling/src/di_effect_tooling/repo/commands/runner.py']
        ),
        encoding='utf-8',
        indent=2,
    )
    monkeypatch.setenv(control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV, str(manifest))
    monkeypatch.setattr(
        module,
        '_scan_roots',
        lambda: ('packages/di-effect-tooling/src/di_effect_tooling/repo/commands', 'tools'),
    )

    violations = module._collect_internal_module_boundary_violations(tmp_path)  # noqa: SLF001

    assert any(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/runner.py:1' in item
        for item in violations
    )
    assert not any('tools/ignored.py' in item for item in violations)


def test_collect_source_scope_violations_scopes_to_manifest_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = tmp_path / 'governance-facts.json'
    write_text_fixture(
        tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands' / 'runner.py',
        'import di_effect_tooling\n',
    )
    write_text_fixture(tmp_path / 'tools' / 'blocked.py', 'import di_effect_governance\n')
    write_json_mapping(
        manifest,
        governance_facts.build_governance_facts_payload(
            paths=['packages/di-effect-tooling/src/di_effect_tooling/repo/commands/runner.py']
        ),
        encoding='utf-8',
        indent=2,
    )
    monkeypatch.setenv(control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV, str(manifest))
    monkeypatch.setattr(
        module,
        '_ordered_source_scope_rows',
        lambda: [
            TestNamespace(
                path_prefix='packages/di-effect-tooling/src/di_effect_tooling/repo/commands/',
                source_scope_id='act:repo-command-surfaces',
            ),
            TestNamespace(path_prefix='tools/', source_scope_id='act:repo-tools'),
        ],
    )
    monkeypatch.setattr(
        module,
        '_allowed_target_packages_by_path_prefix',
        lambda: {
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/': {
                'di-effect-tooling'
            },
            'tools/': {'di-effect-tooling'},
        },
    )
    monkeypatch.setattr(
        module,
        '_scan_roots',
        lambda: ('packages/di-effect-tooling/src/di_effect_tooling/repo/commands', 'tools'),
    )

    violations = module._collect_source_scope_violations(tmp_path)  # noqa: SLF001

    assert violations == []


def test_collect_internal_module_boundary_violations_scopes_to_governance_facts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manifest = tmp_path / 'governance-facts.json'
    write_text_fixture(
        tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands' / 'runner.py',
        'import di_effect_core.injector.plan_ops\n',
    )
    write_text_fixture(tmp_path / 'tools' / 'ignored.py', 'def Result():\n    return 1\n')
    write_json_mapping(
        manifest,
        governance_facts.build_governance_facts_payload(
            paths=['packages/di-effect-tooling/src/di_effect_tooling/repo/commands/runner.py']
        ),
        encoding='utf-8',
        indent=2,
    )
    monkeypatch.setenv(control_plane_env.GOVERNANCE_FACTS_MANIFEST_ENV, str(manifest))
    monkeypatch.setattr(
        module,
        '_scan_roots',
        lambda: ('packages/di-effect-tooling/src/di_effect_tooling/repo/commands', 'tools'),
    )

    violations = module._collect_internal_module_boundary_violations(tmp_path)  # noqa: SLF001

    assert any(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/runner.py:1' in item
        for item in violations
    )
    assert not any('tools/ignored.py' in item for item in violations)


def test_collect_boundary_violations_skips_missing_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        module,
        '_scan_roots',
        lambda: ('packages/di-effect-tooling/src/di_effect_tooling/repo/commands',),
    )

    violations = module._collect_boundary_violations(  # noqa: SLF001
        tmp_path,
        boundary_files=[
            tmp_path
            / 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands'
            / 'missing.py'
        ],
    )

    assert violations == ([], [])


def test_main_collects_both_violation_sets_in_single_read_pass(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    read_calls = []
    path = tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands' / 'runner.py'
    write_text_fixture(
        path,
        'import di_effect_core.injector.plan_ops\nimport di_effect_governance\n',
    )
    _patch_boundary_files(monkeypatch, path)
    original_read_text = module.read_text

    def _counting_read_text(*args: object, **kwargs: object) -> object:  # noqa: ANN001
        read_calls.append(args[0])
        return original_read_text(*args, **kwargs)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'read_text', _counting_read_text)
    capture_reports(monkeypatch)
    monkeypatch.setattr(
        module,
        '_ordered_source_scope_rows',
        lambda: [
            TestNamespace(
                path_prefix='packages/di-effect-tooling/src/di_effect_tooling/repo/commands/',
                source_scope_id='act:repo-command-surfaces',
            )
        ],
    )
    monkeypatch.setattr(
        module,
        '_allowed_target_packages_by_path_prefix',
        lambda: {
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/': {'di-effect-tooling'}
        },
    )
    monkeypatch.setattr(
        module,
        '_scan_roots',
        lambda: ('packages/di-effect-tooling/src/di_effect_tooling/repo/commands',),
    )
    monkeypatch.setattr(
        module,
        '_forbidden_internal_prefixes',
        lambda: ('di_effect_core.injector',),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert read_calls == [
        tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands' / 'runner.py'
    ]


def test_main_emits_structured_failure_report(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)
    policy = [
        'import_boundary_contracts.toml: source scope "packages/di-effect-tooling/src/di_effect_tooling/repo/commands/" references retired package'
    ]
    internal = [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/runner.py:1: forbidden core-internal module import'
    ]
    source_scope = [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/runner.py:2: import boundary contract violation'
    ]

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_contract_topology_violations', lambda: policy)
    monkeypatch.setattr(
        module,
        '_collect_boundary_violations',
        lambda root, boundary_files=None: (internal, source_scope),
    )
    exit_code = module.main()

    assert exit_code == 1
    assert reports == [
        (
            module._render_failure_report(policy, internal, source_scope),  # noqa: SLF001
            {
                'level': 'error',
                'report_type': 'import_boundary_contracts',
                'report_title': 'Import boundary contracts',
                'report_sections': module._failure_report_sections(  # noqa: SLF001
                    policy_violations=policy,
                    internal_violations=internal,
                    source_scope_violations=source_scope,
                ),
            },
        )
    ]


def test_main_emits_success_when_boundary_checks_are_clean(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_contract_topology_violations', list)
    monkeypatch.setattr(
        module,
        '_collect_boundary_violations',
        lambda root, boundary_files=None: ([], []),
    )
    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Import boundary contracts passed.']


def test_main_skips_on_cache_hit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    boundary_file = (
        tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands' / 'runner.py'
    )
    messages = patch_fingerprint_cache_hit(monkeypatch, module, attr='run_fingerprint_check')

    write_text_fixture(boundary_file, 'import di_effect_tooling\n')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        import_boundary_scope,
        'resolve_boundary_files',
        lambda root, env=None, scan_roots=None: [boundary_file],  # noqa: ARG005
    )
    monkeypatch.setattr(
        module,
        '_collect_boundary_violations',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('_collect_boundary_violations should not run on cache hit')
        ),
    )

    assert module.main() == 0
    assert messages == ['Import boundary contracts skipped: cache hit.']


def test_main_only_caches_success(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    boundary_file = (
        tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands' / 'runner.py'
    )
    saved = []

    write_text_fixture(boundary_file, 'import di_effect_tooling\n')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        import_boundary_scope,
        'resolve_boundary_files',
        lambda root, env=None, scan_roots=None: [boundary_file],  # noqa: ARG005
    )

    def _run_cached(**kwargs: object) -> object:  # noqa: ANN003
        code = kwargs['run_check'](TestNamespace())
        if code == 0:
            saved.append(
                {
                    'path': tmp_path / 'cache.json',
                    'entries': {},
                    'key': kwargs['cache_key'],
                    'fingerprint': 'abc',
                    'version': kwargs['cache_version'],
                }
            )
        return code

    monkeypatch.setattr(module, 'run_fingerprint_check', _run_cached)
    capture_reports(monkeypatch)
    capture_lines(monkeypatch)
    monkeypatch.setattr(
        module,
        '_collect_boundary_violations',
        lambda *_args, **_kwargs: (
            [
                'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/runner.py:1: violation'
            ],
            [],
        ),
    )

    assert module.main() == 1
    assert saved == []

    monkeypatch.setattr(module, '_collect_boundary_violations', lambda *_args, **_kwargs: ([], []))

    assert module.main() == 0
    assert len(saved) == 1
    assert saved[0] == {
        'path': tmp_path / 'cache.json',
        'entries': {},
        'key': import_boundary_cache_key([boundary_file]),
        'fingerprint': 'abc',
        'version': module.CACHE_VERSION,
    }
