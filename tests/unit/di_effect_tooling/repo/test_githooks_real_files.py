"""Real-file regression coverage for tracked `.githooks` surfaces."""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
from pathlib import Path

import pytest

import di_effect_tooling.docs.governance.integrity.contracts as doc_contracts_check
import di_effect_tooling.docs.governance.navigation.path_guidance as doc_navigation_check
import di_effect_tooling.repo.hooks.settings.model as hook_model
import di_effect_tooling.repo.hooks.settings.pre_commit as hook_pre_commit
import di_effect_tooling.repo.hooks.settings.pre_push as hook_pre_push
import di_effect_tooling.repo.hooks.settings.reading as hook_reading
import di_effect_tooling.repo.hooks.settings.runtime as hook_runtime
import di_effect_tooling.repo.policy.checks.cli.governance.policy.boundaries.public_private_alias as alias_boundary_check
import di_effect_tooling.repo.policy.checks.cli.governance.policy.boundaries.residue as residue_boundary_check
import di_effect_tooling.repo.policy.checks.surfaces.boundaries.execution_surface_private_access as execution_surface_private_access_check
import di_effect_tooling.repo.policy.checks.surfaces.execution.boundary as execution_boundary_check
import di_effect_tooling.repo.policy.checks.surfaces.layout.githooks as githook_layout_check
import di_effect_tooling.repo.section_governance.policy.loading as section_governance_policy
import di_effect_tooling.repo.section_governance.runtime.governed_file as section_governance_file
import di_effect_tooling.repo.section_governance.runtime.targets as section_governance_targets
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS
from di_effect_tooling.repo.layout.githooks import GITHOOK_PRIVATE_NAMESPACE_PATHS
from tests._factories import repository_root
from tests._githooks import HOOK_REPO_SETTINGS_SURFACE_MODULE_PATH
from tests._githooks import PRE_PUSH_RUNTIME_ENTRYPOINT_PATH
from tests._githooks import load_repo_githook_module

# ============================================================================
# Test Data
# ============================================================================

_OLD_HOOK_OPERATOR_ENVS = (
    'DI_EFFECT_ALLOW_HOST_GATES',
    'DI_EFFECT_FORCE_DOCKER_GATES',
    'DI_EFFECT_DOCKER_PRUNE_ON_GATE_START',
    'DI_EFFECT_PRE_COMMIT_ENFORCE_HEAVY',
    'DI_EFFECT_PRE_COMMIT_ENFORCE_DOC_HEAVY',
    'DI_EFFECT_PRE_COMMIT_SKIP_HEAVY',
    'DI_EFFECT_PRE_COMMIT_SKIP_DOC_HEAVY',
    'DI_EFFECT_FORCE_ROOT_ARTIFACT_CHECK',
    'DI_EFFECT_ROOT_ARTIFACT_CHECK_TTL_SECONDS',
    'DI_EFFECT_UNIVERSAL_GATE_MIRROR_ENFORCE',
    'DI_EFFECT_PRE_PUSH_STRICT',
    'DI_EFFECT_PRE_PUSH_HARDENING',
    'DI_EFFECT_ALLOW_RESTRICTED_BRANCH_PUSH',
    'DI_EFFECT_SKIP_PRE_PUSH',
    'DI_EFFECT_HOOK_PERF_ENFORCE',
    'DI_EFFECT_PRE_COMMIT_PERF_EVENTS',
    'DI_EFFECT_PRE_PUSH_PERF_EVENTS',
    'DI_EFFECT_PRE_COMMIT_AUTOFIX_RETRY',
    'DI_EFFECT_PRE_COMMIT_OUTPUT_HEARTBEAT_SECONDS',
    'DI_EFFECT_PRE_COMMIT_COMMAND_TIMEOUT_SECONDS',
    'DI_EFFECT_HOOK_RUNTIME',
    'DI_EFFECT_PRE_COMMIT_PROFILE',
    'DI_EFFECT_PRE_PUSH_PROFILE',
    'DI_EFFECT_SEMANTIC_GATE',
    'DI_EFFECT_PRE_PUSH_BYPASS',
    'DI_EFFECT_HOOK_TIMING',
    'DI_EFFECT_PRE_COMMIT_TIMING_EVENTS',
    'DI_EFFECT_PRE_PUSH_TIMING_EVENTS',
    'DI_EFFECT_PRE_COMMIT_BUDGET_TOTAL_SECONDS',
    'DI_EFFECT_PRE_COMMIT_BUDGET_GATE_SECONDS',
    'DI_EFFECT_PRE_COMMIT_BUDGET_ROOT_SECONDS',
    'DI_EFFECT_PRE_COMMIT_BUDGET_HOOK_SECONDS',
    'DI_EFFECT_PRE_PUSH_BUDGET_TOTAL_SECONDS',
    'DI_EFFECT_PRE_PUSH_BUDGET_GATE_SECONDS',
    'DI_EFFECT_PRE_PUSH_BUDGET_SERIAL_SECONDS',
    'DI_EFFECT_PRE_PUSH_BUDGET_TEMPLATE_SECONDS',
    'DI_EFFECT_PRE_COMMIT_ROOT_TTL_SECONDS',
    'DI_EFFECT_PRE_COMMIT_AUTOFIX_RETRIES',
    'DI_EFFECT_PRE_COMMIT_HEARTBEAT_SECONDS',
    'DI_EFFECT_PRE_COMMIT_TIMEOUT_SECONDS',
    'DI_EFFECT_BRANCH_CLEANUP_QUIET',
    'DI_EFFECT_BRANCH_CLEANUP_DRY_RUN',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _tracked_githook_python_files(root: Path) -> list[Path]:
    """Return tracked `.githooks/**/*.py` files in stable order."""
    return sorted(
        [path.relative_to(root) for path in (root / '.githooks').rglob('*.py')],
        key=lambda item: item.as_posix(),
    )


def _tracked_top_level_githook_files(root: Path) -> list[Path]:
    """Return tracked `.githooks/*` files in stable order."""
    return sorted(
        [path.relative_to(root) for path in (root / '.githooks').glob('*') if path.is_file()],
        key=lambda item: item.as_posix(),
    )


def _tracked_githook_text(root: Path) -> str:
    """Return all tracked `.githooks` source text as one search payload."""
    paths = _tracked_top_level_githook_files(root)
    paths.extend(_tracked_githook_python_files(root))
    return '\n'.join((root / path).read_text(encoding='utf-8') for path in paths)


def _expected_githook_python_profile(path: Path) -> str:
    """Return the dedicated section-governance profile for one tracked githook Python file."""
    if path.name == '__init__.py':
        return 'python-githooks-private-packages'
    return 'python-githooks-private-modules'


# ============================================================================
# Tests
# ============================================================================


def test_tracked_githook_entrypoints_satisfy_section_governance_profile() -> None:
    root = repository_root()
    policy = section_governance_policy.load_policy(
        root / section_governance_policy.SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH
    )

    for path in GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS:
        rel_path = path.as_posix()
        profile = section_governance_targets.resolve_profile(rel_path, policy, set())

        assert profile is not None
        result = section_governance_file.analyze_file(
            root / path,
            rel_path,
            policy.rules,
            profile,
            fix=False,
        )

        assert result.profile == 'python-githooks-entrypoints'
        assert result.updated is False
        assert result.issues == ()


def test_tracked_githook_python_files_satisfy_githook_section_governance_profiles() -> None:
    root = repository_root()
    policy = section_governance_policy.load_policy(
        root / section_governance_policy.SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH
    )

    for path in _tracked_githook_python_files(root):
        rel_path = path.as_posix()
        profile = section_governance_targets.resolve_profile(rel_path, policy, set())

        assert profile is not None
        result = section_governance_file.analyze_file(
            root / path,
            rel_path,
            policy.rules,
            profile,
            fix=False,
        )

        assert result.profile == _expected_githook_python_profile(path)
        assert result.updated is False
        assert result.issues == ()


def test_tracked_githook_surfaces_satisfy_exclusive_profile_closure() -> None:
    root = repository_root()
    policy = section_governance_policy.load_policy(
        root / section_governance_policy.SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH
    )
    rel_paths = [path.as_posix() for path in GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS]
    rel_paths.extend(path.as_posix() for path in _tracked_githook_python_files(root))

    assert (
        section_governance_targets.collect_exclusive_profile_issues(rel_paths, policy, set()) == []
    )


def test_tracked_githook_package_boundaries_remain_declaration_only() -> None:
    root = repository_root()

    for path in _tracked_githook_python_files(root):
        if path.name != '__init__.py':
            continue
        source = (root / path).read_text(encoding='utf-8')
        tree = ast.parse(source, filename=path.as_posix())
        body = list(getattr(tree, 'body', ()))

        if not body:
            continue
        assert len(body) == 1
        assert isinstance(body[0], ast.Expr)
        assert isinstance(body[0].value, ast.Constant)
        assert isinstance(body[0].value.value, str)


def test_tracked_githook_private_modules_do_not_declare_export_noise() -> None:
    root = repository_root()
    violations: list[str] = []

    for path in _tracked_githook_python_files(root):
        if path.name == '__init__.py':
            continue
        for line_no, line in enumerate(
            (root / path).read_text(encoding='utf-8').splitlines(), start=1
        ):
            stripped = line.strip()
            if stripped == '# Exports' or '__all__ =' in line:
                violations.append(f'{path.as_posix()}:{line_no}: {stripped}')

    assert violations == []


def test_tracked_top_level_githook_python_files_match_layout_policy() -> None:
    assert githook_layout_check.collect_githook_layout_issues(repository_root()) == []


def test_tracked_githook_entrypoints_match_execution_surface_private_access_policy() -> None:
    assert (
        execution_surface_private_access_check.collect_execution_surface_private_access_issues(
            repository_root(),
            list(GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS),
        )
        == []
    )


def test_tracked_githook_entrypoints_delegate_repo_import_bootstrap() -> None:
    root = repository_root()
    forbidden_tokens = (
        '_ensure_repo_import_paths',
        'sys.path',
        'Path(__file__).resolve().parents',
        "repo_root / 'packages'",
        'repo_root / "packages"',
    )

    for path in GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS:
        text = (root / path).read_text(encoding='utf-8')

        assert 'repo_loading.ensure_repo_import_paths()' in text
        for token in forbidden_tokens:
            assert token not in text


def test_tracked_top_level_githook_surfaces_avoid_alias_boundary_findings() -> None:
    root = repository_root()

    for path in GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS:
        rel_path = path.as_posix()
        text = (root / path).read_text(encoding='utf-8')
        tree = ast.parse(text, filename=rel_path)

        assert alias_boundary_check._iter_module_issues(tree) == []  # noqa: SLF001


def test_tracked_githook_private_namespace_modules_avoid_alias_boundary_findings() -> None:
    root = repository_root()

    for path in _tracked_githook_python_files(root):
        if len(path.parts) < 3:
            continue
        rel_path = path.as_posix()
        text = (root / path).read_text(encoding='utf-8')
        tree = ast.parse(text, filename=rel_path)

        assert alias_boundary_check._iter_module_issues(tree) == []  # noqa: SLF001


def test_tracked_githook_surfaces_avoid_compatibility_marker_findings() -> None:
    root = repository_root()
    line_map = {}
    rel_paths = [path.as_posix() for path in _tracked_top_level_githook_files(root)]
    rel_paths.extend(path.as_posix() for path in _tracked_githook_python_files(root))

    for rel_path in residue_boundary_check._filter_scan_paths(rel_paths, include_tests=False):  # noqa: SLF001
        lines = (root / rel_path).read_text(encoding='utf-8').splitlines()
        line_map[rel_path] = [(idx, line) for idx, line in enumerate(lines, 1)]

    assert residue_boundary_check._collect_issues(line_map) == []  # noqa: SLF001


def test_tracked_githooks_use_single_operator_switch() -> None:
    text = _tracked_githook_text(repository_root())
    env_tokens = set(re.findall(r'DI_EFFECT_[A-Z0-9_]+', text))

    assert 'DI_EFFECT_HOOKS' in env_tokens
    for token in _OLD_HOOK_OPERATOR_ENVS:
        assert token not in env_tokens


def test_hook_switch_parser_keeps_only_supported_stage_keys(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        hook_model.HOOKS_ENV,
        'runtime=docker,commit=full-root,push=strict/branch,unused=branch,extra=observe',
    )
    settings = hook_reading.read_hook_settings()

    assert settings.values == {
        'runtime': 'docker',
        'commit': 'full-root',
        'push': 'strict/branch',
    }
    assert settings.runtime == 'docker'
    assert settings.pre_commit_proof == 'full-root'
    assert settings.pre_push_proof == 'strict'
    assert settings.pre_push_mode == 'strict/branch'
    assert settings.pre_push_branch_bypassed is True
    assert settings.pre_push_skip_requested is False
    assert hook_runtime.hook_runtime_forces_docker() is True
    assert hook_pre_commit.hook_pre_commit_timing_enforced() is True
    assert hook_pre_push.hook_pre_push_timing_enforced() is True

    monkeypatch.setenv(hook_model.HOOKS_ENV, 'runtime=invalid,unused=unknown')
    settings = hook_reading.read_hook_settings()

    assert settings.runtime == 'auto'
    assert settings.values == {'runtime': 'invalid'}

    monkeypatch.setenv(hook_model.HOOKS_ENV, 'ignored=observe,extra=enforce,unused=all')
    settings = hook_reading.read_hook_settings()

    assert settings.values == {}
    assert hook_pre_commit.hook_pre_commit_timing_enforced() is False
    assert hook_pre_push.hook_pre_push_timing_enforced() is False
    assert hook_pre_push.hook_pre_push_skip_requested() is False

    monkeypatch.setenv(hook_model.HOOKS_ENV, 'push=skip')
    settings = hook_reading.read_hook_settings()

    assert settings.values == {'push': 'skip'}
    assert settings.pre_push_proof == 'standard'
    assert settings.pre_push_branch_bypassed is False
    assert settings.pre_push_skip_requested is True


def test_hook_switch_ignores_internal_tuning_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(
        hook_model.HOOKS_ENV,
        'cleanup=dry-run,pre-commit.total=9;pre-commit.autofix-retries=3,unknown=1',
    )

    assert hook_reading.read_hook_settings().values == {}

    monkeypatch.setenv(
        hook_model.HOOKS_ENV,
        'runtime=host,pre-push.total=invalid,unknown=1',
    )

    assert hook_reading.read_hook_settings().values == {'runtime': 'host'}


def test_hook_timing_budget_ignores_bounded_jitter() -> None:
    module = load_repo_githook_module(
        'hook_runtime_timing_budget_test',
        Path('.githooks/_hook/runtime/timing.py'),
    )

    assert module._budget_violations((('serial_steps', 120.0, 120.10),)) == []  # noqa: SLF001
    assert module._budget_violations((('serial_steps', 120.0, 122.0),)) == [  # noqa: SLF001
        'serial_steps=122.00s > budget=120.00s',
    ]


def test_pre_push_budget_defaults_include_full_policy_stage() -> None:
    module = load_repo_githook_module(
        'pre_push_entrypoint_budget_defaults_test',
        PRE_PUSH_RUNTIME_ENTRYPOINT_PATH,
    )

    assert (
        'policy_full',
        module._PRE_PUSH_POLICY_FULL_BUDGET_SECONDS,  # noqa: SLF001
        'policy_full',
    ) in module._PRE_PUSH_BUDGET_DEFAULTS  # noqa: SLF001


def test_hook_repo_settings_surface_loads_canonical_parser() -> None:
    module = load_repo_githook_module(
        '_test_hook_repo_settings_surface',
        HOOK_REPO_SETTINGS_SURFACE_MODULE_PATH,
    )

    loaded_reading = module.load_repo_hook_settings_module('reading')

    assert (
        loaded_reading.read_hook_settings({hook_model.HOOKS_ENV: 'runtime=host'}).runtime == 'host'
    )


def test_tracked_githooks_satisfy_execution_boundary_markers() -> None:
    assert execution_boundary_check.collect_execution_boundary_issues(repository_root()) == []


def test_tracked_githook_directories_exist() -> None:
    root = repository_root()

    for path in GITHOOK_PRIVATE_NAMESPACE_PATHS:
        assert (root / path).is_dir()


def test_tracked_top_level_githook_files_match_canonical_surface_sets() -> None:
    root = repository_root()
    expected_files = sorted(
        [
            Path('.githooks/README.md'),
            *GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS,
        ],
        key=lambda item: item.as_posix(),
    )

    assert _tracked_top_level_githook_files(root) == expected_files


def test_tracked_githooks_readme_satisfies_doc_contract() -> None:
    root = repository_root()
    rel_path = '.githooks/README.md'
    payload = load_toml_mapping(root / 'docs/_meta/contracts.toml')
    contracts = [item for item in payload.get('contracts', []) if isinstance(item, dict)]
    contract = doc_contracts_check._select_contract(rel_path, contracts)  # noqa: SLF001

    assert contract is not None
    assert (
        doc_contracts_check._check_document(  # noqa: SLF001
            rel_path,
            (root / rel_path).read_text(encoding='utf-8'),
            contract,
        )
        == []
    )


def test_tracked_githooks_readme_mentions_canonical_layout_surfaces() -> None:
    text = (repository_root() / '.githooks/README.md').read_text(encoding='utf-8')

    assert '.githooks/<hook-name>' in text
    assert '.githooks/*.py' in text
    assert '.githooks/hook_<name>.py' not in text
    for path in GITHOOK_PRIVATE_NAMESPACE_PATHS:
        assert path.as_posix() in text
    assert '.githooks/_cleanup_branches.py' not in text


def test_tracked_githooks_readme_mentions_layout_enforcement_entrypoints() -> None:
    text = (repository_root() / '.githooks/README.md').read_text(encoding='utf-8')

    assert 'di-effect repo check layout githooks' in text


def test_tracked_githooks_readme_avoids_noncanonical_module_invocation_examples() -> None:
    text = (repository_root() / '.githooks/README.md').read_text(encoding='utf-8')

    assert 'python -m' not in text


def test_tracked_githooks_readme_satisfies_path_guidance() -> None:
    assert (
        doc_navigation_check._collect_scoped_path_guidance_issues(  # noqa: SLF001
            repository_root(),
            targets=('.githooks/README.md',),
        )
        == []
    )
