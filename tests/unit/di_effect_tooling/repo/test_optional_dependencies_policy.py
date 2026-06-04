"""Tests for optional dependencies policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.quality.optional_dependencies as optional_dependencies_policy
from tests._toml import load_toml_mapping_file
from tests._toml import write_toml_mapping_text_file
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert optional_dependencies_policy.OPTIONAL_DEPENDENCIES_SOURCE_HINTS == (
        'optional(',
        'require_optional(',
    )
    assert optional_dependencies_policy.OPTIONAL_DEPENDENCIES_IGNORE_UNUSED == {
        'di-effect-core': ('immutables',)
    }
    assert (
        optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_MODE
        == 'optional-runtime-present-validation'
    )
    assert optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_OWNER_PACKAGE == (
        'di-effect-stdlib'
    )
    assert optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_EXTRA == 'pydantic'
    assert optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_RUNTIME_FAMILY == 'pydantic2'
    assert (
        optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_REQUIRED_VALIDATOR
        == 'model_validate'
    )
    assert any(
        'import-baseline proof' in item
        for item in optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_PROMOTION_REQUIRES
    )
    assert (
        optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_PROMOTION_PROOF_GATES[0].id
        == 'core-invariant'
    )
    assert (
        'repo.check.config.ci-runtime-policy'
        in optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_PROMOTION_PROOF_GATES[
            0
        ].tool_ids
    )
    assert (
        optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_GLOB
        == '.config/requirements/requirements-optional-pydantic*.lock'
    )
    assert (
        optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_BASE_GROUP
        == 'optional-pydantic'
    )
    assert (
        optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_BASE_MIN_VERSION
        == '2.13.4'
    )
    assert (
        optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_PROFILE_RUNTIME_FAMILY
        == 'pydantic2'
    )
    assert optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_RETIRED_GROUP_STEMS == (
        'requirements-optional-pydantic1',
        'requirements-optional-pydantic2',
    )
    assert (
        optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_PROFILE_FLOOR_EXCEPTIONS[
            0
        ].group
        == 'optional-pydantic-governance'
    )


def test_pydantic_remains_optional_in_owner_package() -> None:
    owner_package = optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_OWNER_PACKAGE
    extra = optional_dependencies_policy.OPTIONAL_DEPENDENCIES_PYDANTIC_EXTRA
    package_pyproject = Path('packages') / owner_package / 'pyproject.toml'
    payload = load_toml_mapping_file(package_pyproject)
    required = tuple(str(item) for item in payload['project'].get('dependencies', ()))
    optional = tuple(str(item) for item in payload['project']['optional-dependencies'][extra])

    assert not any(item.startswith('pydantic') for item in required)
    assert any(item.startswith('pydantic>=2') for item in optional)


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'optional_dependencies.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[scan]',
                'source_hints = ["optional(", "require_optional("]',
                '',
                '[pydantic]',
                'mode = "optional-runtime-present-validation"',
                'owner_package = "pkg-a"',
                'extra = "pydantic"',
                'runtime_family = "pydantic2"',
                'required_validator = "model_validate"',
                'promotion_requires = ["benchmark"]',
                '',
                '[[pydantic.promotion_proof_gate]]',
                'id = "core-invariant"',
                'covers = ["live-core-invariant"]',
                'tool_ids = ["repo.check.config.ci-runtime-policy"]',
                'evidence_scope = "runtime-readiness.pydantic-optionality"',
                '',
                '[pydantic.lock_policy]',
                'lock_glob = ".config/requirements/requirements-optional-pydantic*.lock"',
                'base_group = "optional-pydantic"',
                'profile_group_prefix = "optional-pydantic-"',
                'base_min_version = "2.13.4"',
                'profile_runtime_family = "pydantic2"',
                'retired_group_stems = ["requirements-optional-pydantic1"]',
                '',
                '[[pydantic.lock_policy.profile_floor_exception]]',
                'group = "optional-pydantic-governance"',
                'dependency = "openmetadata-ingestion"',
                'allowed_version_prefix = "2.11."',
                'reason = "vendor cap"',
                'expires_when = "upstream release"',
                '',
                '[[ignore_unused]]',
                'package = "pkg-a"',
                'deps = ["dep1", "dep2"]',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_OPTIONAL_DEPENDENCIES_POLICY_PATH', str(policy_path))
    module = importlib.reload(optional_dependencies_policy)
    try:
        assert module.OPTIONAL_DEPENDENCIES_IGNORE_UNUSED == {'pkg-a': ('dep1', 'dep2')}
        assert module.OPTIONAL_DEPENDENCIES_SOURCE_HINTS == (
            'optional(',
            'require_optional(',
        )
        assert module.OPTIONAL_DEPENDENCIES_PYDANTIC_OWNER_PACKAGE == 'pkg-a'
        assert module.OPTIONAL_DEPENDENCIES_PYDANTIC_PROMOTION_REQUIRES == ('benchmark',)
        assert module.OPTIONAL_DEPENDENCIES_PYDANTIC_PROMOTION_PROOF_GATES[0].id == (
            'core-invariant'
        )
        assert module.OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_RETIRED_GROUP_STEMS == (
            'requirements-optional-pydantic1',
        )
        assert module.OPTIONAL_DEPENDENCIES_PYDANTIC_LOCK_PROFILE_FLOOR_EXCEPTIONS[0].reason == (
            'vendor cap'
        )
    finally:
        monkeypatch.delenv('DI_EFFECT_OPTIONAL_DEPENDENCIES_POLICY_PATH', raising=False)
        importlib.reload(module)


def test_pydantic_lock_policy_passes_for_repository() -> None:
    issues = optional_dependencies_policy.collect_pydantic_lock_policy_issues(Path.cwd())

    assert issues == []


def test_pydantic_optional_boundary_passes_for_repository() -> None:
    issues = optional_dependencies_policy.collect_pydantic_optional_boundary_issues(Path.cwd())

    assert issues == []


def test_pydantic_promotion_gate_policy_passes_for_repository() -> None:
    issues = optional_dependencies_policy.collect_pydantic_promotion_gate_issues()

    assert issues == []


def test_pydantic_promotion_gate_policy_rejects_missing_or_unregistered_tools(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        optional_dependencies_policy,
        'OPTIONAL_DEPENDENCIES_PYDANTIC_PROMOTION_PROOF_GATES',
        (
            optional_dependencies_policy.PydanticPromotionProofGate(
                id='core-invariant',
                covers=('wrong-coverage',),
                tool_ids=('repo.check.config.ci-runtime-policy', 'missing.tool'),
                evidence_scope='wrong-scope',
            ),
        ),
    )

    issues = optional_dependencies_policy.collect_pydantic_promotion_gate_issues()

    assert (
        '.config/tooling/repo/optional_dependencies.toml: missing pydantic promotion proof '
        'gates: dependency-impact-benchmark, import-baseline'
    ) in issues
    assert (
        '.config/tooling/repo/optional_dependencies.toml: pydantic promotion gate '
        "'core-invariant' covers missing: live-core-invariant, optional-extra-boundary, "
        'owner-package-boundary'
    ) in issues
    assert (
        '.config/tooling/repo/optional_dependencies.toml: pydantic promotion gate '
        "'core-invariant' tool_ids unknown: missing.tool"
    ) in issues
    assert (
        '.config/tooling/repo/optional_dependencies.toml: pydantic promotion gate '
        "'core-invariant' evidence_scope must be 'runtime-readiness.pydantic-optionality'"
    ) in issues
    assert (
        '.config/tooling/repo/optional_dependencies.toml: pydantic promotion gate '
        "'core-invariant' references unregistered command-plane tool id 'missing.tool'"
    ) in issues


def test_pydantic_optional_boundary_rejects_owner_mandatory_dependency(tmp_path: Path) -> None:
    _write_minimal_pydantic_boundary(tmp_path)
    package_pyproject = tmp_path / 'packages' / 'di-effect-stdlib' / 'pyproject.toml'
    write_toml_text_file(
        package_pyproject,
        '\n'.join(
            [
                '[project]',
                'dependencies = ["pydantic>=2.13.4"]',
                '',
                '[project.optional-dependencies]',
                'pydantic = ["pydantic>=2.13.4"]',
            ]
        )
        + '\n',
    )

    issues = optional_dependencies_policy.collect_pydantic_optional_boundary_issues(tmp_path)

    assert (
        'packages/di-effect-stdlib/pyproject.toml: pydantic owner package must not list '
        'pydantic in mandatory dependencies while policy mode is '
        'optional-runtime-present-validation'
    ) in issues


def test_pydantic_optional_boundary_rejects_missing_profile_artifact(tmp_path: Path) -> None:
    _write_minimal_pydantic_boundary(tmp_path)
    (
        tmp_path / '.config' / 'requirements' / 'requirements-optional-pydantic-governance.lock'
    ).unlink()

    issues = optional_dependencies_policy.collect_pydantic_optional_boundary_issues(tmp_path)

    assert (
        '.config/requirements/requirements-optional-pydantic-governance.lock: generated optional '
        'pydantic artifact is missing'
    ) in issues


def test_pydantic_optional_boundary_requires_pydantic_in_profile_locks(
    tmp_path: Path,
) -> None:
    _write_minimal_pydantic_boundary(tmp_path)
    (
        tmp_path / '.config' / 'requirements' / 'requirements-optional-pydantic-governance.lock'
    ).write_text(
        'openmetadata-ingestion==1.12.10.0\n',
        encoding='utf-8',
    )

    issues = optional_dependencies_policy.collect_pydantic_optional_boundary_issues(tmp_path)

    assert (
        '.config/requirements/requirements-optional-pydantic-governance.lock: profile optional '
        'pydantic lock must include pydantic'
    ) in issues


def test_pydantic_lock_policy_rejects_base_lock_below_floor(tmp_path: Path) -> None:
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True)
    (requirements_dir / 'requirements-optional-pydantic.lock').write_text(
        'pydantic==2.11.10\n',
        encoding='utf-8',
    )
    (requirements_dir / 'requirements-optional-pydantic-governance.lock').write_text(
        'openmetadata-ingestion==1.12.10.0\npydantic==2.11.10\n',
        encoding='utf-8',
    )

    issues = optional_dependencies_policy.collect_pydantic_lock_policy_issues(tmp_path)

    assert issues == [
        '.config/requirements/requirements-optional-pydantic.lock: base optional pydantic lock '
        'pins pydantic==2.11.10; expected at least 2.13.4'
    ]


def test_pydantic_lock_policy_requires_profile_exception_for_below_floor(
    tmp_path: Path,
) -> None:
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True)
    (requirements_dir / 'requirements-optional-pydantic.lock').write_text(
        'pydantic==2.13.4\n',
        encoding='utf-8',
    )
    (requirements_dir / 'requirements-optional-pydantic-analytics.lock').write_text(
        'analytics-vendor==1.0.0\npydantic==2.11.10\n',
        encoding='utf-8',
    )

    issues = optional_dependencies_policy.collect_pydantic_lock_policy_issues(tmp_path)

    assert issues == [
        '.config/requirements/requirements-optional-pydantic-analytics.lock: profile optional '
        'pydantic lock pins pydantic==2.11.10 below the base floor 2.13.4; declare a bounded '
        'profile_floor_exception or update the upstream dependency profile',
        '.config/tooling/repo/optional_dependencies.toml: pydantic profile exception '
        "'optional-pydantic-governance' has no matching lock file",
    ]


def test_pydantic_lock_policy_accepts_bounded_governance_profile_exception(
    tmp_path: Path,
) -> None:
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True)
    (requirements_dir / 'requirements-optional-pydantic.lock').write_text(
        'pydantic==2.13.4\n',
        encoding='utf-8',
    )
    (requirements_dir / 'requirements-optional-pydantic-governance.lock').write_text(
        'openmetadata-ingestion==1.12.10.0\npydantic==2.11.10\n',
        encoding='utf-8',
    )

    issues = optional_dependencies_policy.collect_pydantic_lock_policy_issues(tmp_path)

    assert issues == []


def test_pydantic_lock_policy_rejects_profile_exception_without_lock_dependency(
    tmp_path: Path,
) -> None:
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True)
    (requirements_dir / 'requirements-optional-pydantic.lock').write_text(
        'pydantic==2.13.4\n',
        encoding='utf-8',
    )
    (requirements_dir / 'requirements-optional-pydantic-governance.lock').write_text(
        'governance-vendor==1.0.0\npydantic==2.11.10\n',
        encoding='utf-8',
    )

    issues = optional_dependencies_policy.collect_pydantic_lock_policy_issues(tmp_path)

    assert issues == [
        '.config/requirements/requirements-optional-pydantic-governance.lock: profile optional '
        'pydantic lock pins pydantic==2.11.10 below the base floor 2.13.4; declare a bounded '
        'profile_floor_exception or update the upstream dependency profile',
        '.config/tooling/repo/optional_dependencies.toml: pydantic profile exception '
        "'optional-pydantic-governance' depends on 'openmetadata-ingestion', but "
        '.config/requirements/requirements-optional-pydantic-governance.lock does not lock that '
        'dependency',
    ]


def test_pydantic_lock_policy_rejects_stale_profile_exception(
    tmp_path: Path,
) -> None:
    requirements_dir = tmp_path / '.config' / 'requirements'
    requirements_dir.mkdir(parents=True)
    (requirements_dir / 'requirements-optional-pydantic.lock').write_text(
        'pydantic==2.13.4\n',
        encoding='utf-8',
    )
    (requirements_dir / 'requirements-optional-pydantic-governance.lock').write_text(
        'openmetadata-ingestion==1.12.10.0\npydantic==2.13.4\n',
        encoding='utf-8',
    )

    issues = optional_dependencies_policy.collect_pydantic_lock_policy_issues(tmp_path)

    assert issues == [
        '.config/tooling/repo/optional_dependencies.toml: pydantic profile exception '
        "'optional-pydantic-governance' is stale; "
        '.config/requirements/requirements-optional-pydantic-governance.lock pins '
        'pydantic==2.13.4 at or above the base floor 2.13.4'
    ]


def _write_minimal_pydantic_boundary(root: Path) -> None:
    (root / 'packages' / 'di-effect-stdlib').mkdir(parents=True)
    (root / '.config' / 'requirements').mkdir(parents=True)
    write_toml_text_file(
        root / 'pyproject.toml',
        '\n'.join(
            [
                '[tool.di_effect.optional_requirements_groups]',
                '',
                '[tool.di_effect.optional_requirements_groups.profiles]',
                'governance = ["openmetadata"]',
            ]
        )
        + '\n',
    )
    write_toml_text_file(
        root / 'packages' / 'di-effect-stdlib' / 'pyproject.toml',
        '\n'.join(
            [
                '[project]',
                'dependencies = ["attrs>=26.1.0"]',
                '',
                '[project.optional-dependencies]',
                'pydantic = ["pydantic>=2.13.4"]',
            ]
        )
        + '\n',
    )
    requirements_dir = root / '.config' / 'requirements'
    (requirements_dir / 'requirements-optional-pydantic.txt').write_text(
        '# Group: optional-pydantic\npydantic>=2.13.4\n',
        encoding='utf-8',
    )
    (requirements_dir / 'requirements-optional-pydantic.lock').write_text(
        'pydantic==2.13.4\n',
        encoding='utf-8',
    )
    (requirements_dir / 'requirements-optional-pydantic-governance.txt').write_text(
        '# Group: optional-pydantic-governance\nopenmetadata-ingestion>=1.12.10.0\n',
        encoding='utf-8',
    )
    (requirements_dir / 'requirements-optional-pydantic-governance.lock').write_text(
        'openmetadata-ingestion==1.12.10.0\npydantic==2.11.10\n',
        encoding='utf-8',
    )
