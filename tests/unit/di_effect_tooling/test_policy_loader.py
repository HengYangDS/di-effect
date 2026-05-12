"""Tests for focused policy loader helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import cast

import pytest

import di_effect_tooling.repo.runtime.policy.loading as policy_loading
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_bool_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_float_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_int_fields
from di_effect_tooling.repo.runtime.policy.bind.scalars import bind_path_object_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_path_tuple_fields
from di_effect_tooling.repo.runtime.policy.bind.sequences import bind_string_tuple_fields
from di_effect_tooling.repo.runtime.policy.loading import apply_toml_policy
from di_effect_tooling.repo.runtime.policy.loading import bind_lazy_policy_attributes
from di_effect_tooling.repo.runtime.policy.loading import load_toml_pkgdata_profile_strict
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict
from di_effect_tooling.repo.runtime.policy.loading import toml_policy_values
from di_effect_tooling.repo.runtime.policy.paths import load_toml_policy
from di_effect_tooling.repo.runtime.policy.paths import load_toml_policy_default
from di_effect_tooling.repo.runtime.policy.paths import load_toml_policy_override
from di_effect_tooling.repo.runtime.policy.paths import normalize_rel_path
from di_effect_tooling.repo.runtime.policy.require_scalar import require_bool
from di_effect_tooling.repo.runtime.policy.require_scalar import require_float
from di_effect_tooling.repo.runtime.policy.require_scalar import require_int
from di_effect_tooling.repo.runtime.policy.require_sequence import require_string_tuple
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_normalize_rel_path() -> None:
    assert normalize_rel_path(r'.\config\repo\policy.toml') == 'config/repo/policy.toml'


def test_normalize_rel_path_preserves_parent_prefix() -> None:
    assert normalize_rel_path('../docs/README.md') == '../docs/README.md'


def test_require_string_tuple_normalizes_paths_and_dedupes() -> None:
    assert require_string_tuple(
        [r'.\docs', './docs', 'docs'],
        field='scan.paths',
        normalize_paths=True,
        dedupe=True,
    ) == ('docs',)


def test_require_string_tuple_lowers_and_dedupes() -> None:
    assert require_string_tuple(
        ['Feat', ' feat ', 'FIX'],
        field='conventional_commits.types',
        lower=True,
        dedupe=True,
    ) == ('feat', 'fix')


def test_require_int_parses_string_with_minimum() -> None:
    assert require_int('7', field='limits.max', minimum=1) == 7


def test_require_int_rejects_bool() -> None:
    with pytest.raises(TypeError, match='Expected limits.max int-like value, got bool'):
        require_int(True, field='limits.max')


def test_require_float_parses_string_value() -> None:
    assert require_float('7.5', field='limits.ratio') == 7.5


def test_require_bool_accepts_bool() -> None:
    assert require_bool(False, field='scan.strict') is False


def test_bind_path_tuple_fields_normalizes_values() -> None:
    namespace = {}
    bind_path_tuple_fields(
        namespace,
        {'roots': ['./packages', r'.\scripts']},
        section='scan',
        bindings=(('SCAN_ROOTS', 'roots'),),
    )
    assert namespace['SCAN_ROOTS'] == ('packages', 'scripts')


def test_bind_path_object_fields_returns_paths() -> None:
    namespace = {}
    bind_path_object_fields(
        namespace,
        {'registry': './var/reports/registry.json'},
        section='paths',
        bindings=(('REGISTRY_PATH', 'registry'),),
    )
    assert namespace['REGISTRY_PATH'] == Path('var/reports/registry.json')


def test_bind_string_tuple_fields_support_lower_and_dedupe() -> None:
    namespace = {}
    bind_string_tuple_fields(
        namespace,
        {'types': ['Feat', ' feat ', 'FIX']},
        section='conventional_commits',
        bindings=(('COMMIT_TYPES', 'types'),),
        lower=True,
        dedupe=True,
    )
    assert namespace['COMMIT_TYPES'] == ('feat', 'fix')


def test_bind_bool_fields_uses_field_label_in_errors() -> None:
    with pytest.raises(TypeError, match='Expected scan.strict bool, got str'):
        bind_bool_fields(
            {},
            {'strict': 'yes'},
            section='scan',
            bindings=(('SCAN_STRICT', 'strict'),),
        )


def test_bind_int_fields_applies_per_field_minimum() -> None:
    namespace = {}
    bind_int_fields(
        namespace,
        {'subject_max': '7'},
        section='conventional_commits',
        bindings=(('COMMIT_SUBJECT_MAX', 'subject_max', 1),),
    )
    assert namespace['COMMIT_SUBJECT_MAX'] == 7


def test_bind_float_fields_applies_bounds() -> None:
    namespace = {}
    bind_float_fields(
        namespace,
        {'fail_under': '95.5'},
        section='defaults',
        bindings=(('FAIL_UNDER', 'fail_under', 0.0, 100.0),),
    )
    assert namespace['FAIL_UNDER'] == 95.5


def test_load_toml_policy_with_env_override(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    policy_path = tmp_path / 'policy.toml'
    write_toml_mapping_text_file(policy_path, '[meta]\nversion = 1\n')
    monkeypatch.setenv('TEST_POLICY_PATH', str(policy_path))
    payload = load_toml_policy(
        env_key='TEST_POLICY_PATH',
        default_rel=Path('.config/tooling/repo/missing.toml'),
    )
    assert payload == {'meta': {'version': 1}}


def test_load_toml_policy_default_walks_from_cwd(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo = tmp_path / 'repo'
    nested = repo / 'packages' / 'di-effect-tooling'
    nested.mkdir(parents=True)
    policy_path = repo / '.config' / 'tooling' / 'repo' / 'sample.toml'
    policy_path.parent.mkdir(parents=True)
    write_toml_mapping_text_file(policy_path, '[meta]\nversion = 2\n')
    monkeypatch.chdir(nested)
    payload = load_toml_policy_default(default_rel=Path('.config/tooling/repo/sample.toml'))
    assert payload == {'meta': {'version': 2}}


def test_load_toml_policy_override_requires_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv('TEST_POLICY_PATH', raising=False)
    payload = load_toml_policy_override(env_key='TEST_POLICY_PATH')
    assert payload is None


def test_load_toml_policy_override_supports_relative_path(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo = tmp_path / 'repo'
    repo.mkdir()
    policy_path = repo / 'override.toml'
    write_toml_mapping_text_file(policy_path, '[meta]\nversion = 3\n')
    monkeypatch.chdir(repo)
    monkeypatch.setenv('TEST_POLICY_PATH', 'override.toml')
    payload = load_toml_policy_override(env_key='TEST_POLICY_PATH')
    assert payload == {'meta': {'version': 3}}


def test_load_toml_policy_strict_uses_default_payload(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo = tmp_path / 'repo'
    nested = repo / 'packages' / 'di-effect-tooling'
    nested.mkdir(parents=True)
    default_path = repo / '.config' / 'tooling' / 'repo' / 'strict.toml'
    default_path.parent.mkdir(parents=True)
    write_toml_mapping_text_file(default_path, '[limits]\nmax = 10\n')
    monkeypatch.chdir(nested)
    monkeypatch.delenv('TEST_POLICY_PATH', raising=False)
    payload = load_toml_policy_strict(
        env_key='TEST_POLICY_PATH',
        default_rel=Path('.config/tooling/repo/strict.toml'),
    )
    assert payload == {'limits': {'max': 10}}


def test_apply_toml_policy_projects_strict_payload(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo = tmp_path / 'repo'
    nested = repo / 'packages' / 'di-effect-tooling'
    nested.mkdir(parents=True)
    default_path = repo / '.config' / 'tooling' / 'repo' / 'strict.toml'
    default_path.parent.mkdir(parents=True)
    write_toml_mapping_text_file(default_path, '[limits]\nmax = 10\n')
    monkeypatch.chdir(nested)
    monkeypatch.delenv('TEST_POLICY_PATH', raising=False)

    assert (
        apply_toml_policy(
            lambda payload: int(payload['limits']['max']) + 1,
            'TEST_POLICY_PATH',
            Path('.config/tooling/repo/strict.toml'),
        )
        == 11
    )


def test_toml_policy_values_projects_into_fresh_namespace(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo = tmp_path / 'repo'
    nested = repo / 'packages' / 'di-effect-tooling'
    nested.mkdir(parents=True)
    default_path = repo / '.config' / 'tooling' / 'repo' / 'strict.toml'
    default_path.parent.mkdir(parents=True)
    write_toml_mapping_text_file(default_path, '[limits]\nmax = 10\n')
    monkeypatch.chdir(nested)
    monkeypatch.delenv('TEST_POLICY_PATH', raising=False)

    def _apply(values: Dict[str, object], payload: dict) -> None:
        values['LIMIT_MAX'] = payload['limits']['max']

    assert toml_policy_values(
        _apply,
        'TEST_POLICY_PATH',
        Path('.config/tooling/repo/strict.toml'),
    ) == {'LIMIT_MAX': 10}


def test_bind_lazy_policy_attributes_eager_binds_for_py36_from_import(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    namespace = {'__name__': 'policy_module', '__file__': __file__}
    loads = []

    def _load_values() -> Dict[str, object]:
        loads.append('load')
        return {'VALUE': 7}

    monkeypatch.setattr(policy_loading.sys, 'version_info', (3, 6, 15))

    bind_lazy_policy_attributes(namespace, names=('VALUE',), values_loader=_load_values)

    assert namespace['VALUE'] == 7
    assert loads == ['load']


def test_load_toml_policy_strict_merges_partial_override(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo = tmp_path / 'repo'
    nested = repo / 'packages' / 'di-effect-tooling'
    nested.mkdir(parents=True)
    default_path = repo / '.config' / 'tooling' / 'repo' / 'strict.toml'
    default_path.parent.mkdir(parents=True)
    write_toml_mapping_text_file(
        default_path,
        '[limits]\nmax = 10\nmin = 2\n\n[paths]\nout = "var/reports/default.json"\n',
    )
    override_path = repo / 'override.toml'
    write_toml_mapping_text_file(override_path, '[limits]\nmax = 20\n')
    monkeypatch.chdir(nested)
    monkeypatch.setenv('TEST_POLICY_PATH', str(override_path))
    payload = load_toml_policy_strict(
        env_key='TEST_POLICY_PATH',
        default_rel=Path('.config/tooling/repo/strict.toml'),
    )
    assert payload == {
        'limits': {'max': 20, 'min': 2},
        'paths': {'out': 'var/reports/default.json'},
    }


def test_load_toml_policy_strict_rejects_unknown_key(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo = tmp_path / 'repo'
    nested = repo / 'packages' / 'di-effect-tooling'
    nested.mkdir(parents=True)
    default_path = repo / '.config' / 'tooling' / 'repo' / 'strict.toml'
    default_path.parent.mkdir(parents=True)
    write_toml_mapping_text_file(default_path, '[limits]\nmax = 10\n')
    override_path = repo / 'override.toml'
    write_toml_mapping_text_file(override_path, '[limits]\nmax = 20\nother = 1\n')
    monkeypatch.chdir(nested)
    monkeypatch.setenv('TEST_POLICY_PATH', str(override_path))
    with pytest.raises(ValueError, match='unknown key'):
        load_toml_policy_strict(
            env_key='TEST_POLICY_PATH',
            default_rel=Path('.config/tooling/repo/strict.toml'),
        )


def test_load_toml_policy_strict_rejects_type_mismatch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo = tmp_path / 'repo'
    nested = repo / 'packages' / 'di-effect-tooling'
    nested.mkdir(parents=True)
    default_path = repo / '.config' / 'tooling' / 'repo' / 'strict.toml'
    default_path.parent.mkdir(parents=True)
    write_toml_mapping_text_file(default_path, '[limits]\nmax = 10\n')
    override_path = repo / 'override.toml'
    write_toml_mapping_text_file(override_path, '[limits]\nmax = "twenty"\n')
    monkeypatch.chdir(nested)
    monkeypatch.setenv('TEST_POLICY_PATH', str(override_path))
    with pytest.raises(ValueError, match='invalid type'):
        load_toml_policy_strict(
            env_key='TEST_POLICY_PATH',
            default_rel=Path('.config/tooling/repo/strict.toml'),
        )


def test_load_toml_policy_strict_accepts_list_item_matching_later_template(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    repo = tmp_path / 'repo'
    nested = repo / 'packages' / 'di-effect-tooling'
    nested.mkdir(parents=True)
    default_path = repo / '.config' / 'tooling' / 'repo' / 'strict.toml'
    default_path.parent.mkdir(parents=True)
    write_toml_mapping_text_file(
        default_path,
        '\n'.join(
            [
                '[[items]]',
                'kind = "simple"',
                'value = 1',
                '',
                '[[items]]',
                'kind = "profiled"',
                'value = 2',
                'extra = true',
            ]
        )
        + '\n',
    )
    override_path = repo / 'override.toml'
    write_toml_mapping_text_file(
        override_path,
        '\n'.join(
            [
                '[[items]]',
                'kind = "override"',
                'value = 3',
                'extra = false',
            ]
        )
        + '\n',
    )
    monkeypatch.chdir(nested)
    monkeypatch.setenv('TEST_POLICY_PATH', str(override_path))
    payload = load_toml_policy_strict(
        env_key='TEST_POLICY_PATH',
        default_rel=Path('.config/tooling/repo/strict.toml'),
    )
    assert payload == {'items': [{'kind': 'override', 'value': 3, 'extra': False}]}


def test_load_toml_policy_strict_allows_open_list_item_schema(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    repo = tmp_path / 'repo'
    nested = repo / 'packages' / 'di-effect-tooling'
    nested.mkdir(parents=True)
    default_path = repo / '.config' / 'tooling' / 'repo' / 'strict.toml'
    default_path.parent.mkdir(parents=True)
    write_toml_mapping_text_file(
        default_path,
        '\n'.join(
            [
                '[[items]]',
                'kind = "keep"',
                'value = 1',
            ]
        )
        + '\n',
    )
    override_path = repo / 'override.toml'
    write_toml_mapping_text_file(
        override_path,
        '\n'.join(
            [
                '[[items]]',
                'kind = "fold"',
                'value = 2',
                'target = "di-effect-core"',
            ]
        )
        + '\n',
    )
    monkeypatch.chdir(nested)
    monkeypatch.setenv('TEST_POLICY_PATH', str(override_path))
    payload = load_toml_policy_strict(
        env_key='TEST_POLICY_PATH',
        default_rel=Path('.config/tooling/repo/strict.toml'),
        open_list_paths=(('items',),),
    )
    assert payload == {
        'items': [{'kind': 'fold', 'value': 2, 'target': 'di-effect-core'}],
    }


def test_load_toml_policy_strict_requires_default(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo = tmp_path / 'repo'
    repo.mkdir()
    monkeypatch.chdir(repo)
    with pytest.raises(FileNotFoundError, match='default policy'):
        load_toml_policy_strict(
            env_key='TEST_POLICY_PATH',
            default_rel=Path('.config/tooling/repo/missing.toml'),
        )


def test_load_toml_pkgdata_profile_strict_uses_packaged_baseline(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo = tmp_path / 'repo'
    nested = repo / 'packages' / 'di-effect-tooling' / 'src'
    nested.mkdir(parents=True)
    monkeypatch.chdir(nested)

    payload = load_toml_pkgdata_profile_strict(
        package='di_effect_tooling',
        pkgdata_rel=('pkgdata', 'profiles', 'automation', 'daily_snapshots.toml'),
        default_rel=Path('.config/tooling/automation/daily_snapshots.toml'),
    )

    assert payload['defaults']['artifacts_dir'] == 'var/artifacts/golden_path'
    assert payload['defaults']['include_examples'] is False


def test_load_toml_pkgdata_profile_strict_merges_repo_override(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo = tmp_path / 'repo'
    nested = repo / 'packages' / 'di-effect-tooling' / 'src'
    override_path = repo / '.config' / 'tooling' / 'automation' / 'daily_snapshots.toml'
    nested.mkdir(parents=True)
    override_path.parent.mkdir(parents=True)
    write_toml_mapping_text_file(
        override_path,
        '[defaults]\ninclude_examples = true\nartifacts_dir = "var/artifacts/custom"\n',
    )
    monkeypatch.chdir(nested)

    payload = load_toml_pkgdata_profile_strict(
        package='di_effect_tooling',
        pkgdata_rel=('pkgdata', 'profiles', 'automation', 'daily_snapshots.toml'),
        default_rel=Path('.config/tooling/automation/daily_snapshots.toml'),
    )

    assert payload['defaults']['include_examples'] is True
    assert payload['defaults']['artifacts_dir'] == 'var/artifacts/custom'
    assert payload['defaults']['include_e2e'] is False


def test_load_toml_pkgdata_profile_strict_normalizes_override_payload(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo = tmp_path / 'repo'
    nested = repo / 'packages' / 'di-effect-tooling' / 'src'
    override_path = repo / '.config' / 'tooling' / 'automation' / 'daily_snapshots.toml'
    removed_key = 'legacy_include_examples'
    nested.mkdir(parents=True)
    override_path.parent.mkdir(parents=True)
    write_toml_mapping_text_file(override_path, f'[defaults]\n{removed_key} = true\n')
    monkeypatch.chdir(nested)

    def _normalize(payload: Dict[object, object]) -> Dict[object, object]:
        defaults = payload.get('defaults')
        if isinstance(defaults, dict) and removed_key in defaults:
            defaults_map = cast(Dict[str, object], defaults)
            defaults_map['include_examples'] = defaults_map.pop(removed_key)
        return payload

    payload = load_toml_pkgdata_profile_strict(
        package='di_effect_tooling',
        pkgdata_rel=('pkgdata', 'profiles', 'automation', 'daily_snapshots.toml'),
        default_rel=Path('.config/tooling/automation/daily_snapshots.toml'),
        normalize_override_payload=_normalize,
    )

    assert payload['defaults']['include_examples'] is True
