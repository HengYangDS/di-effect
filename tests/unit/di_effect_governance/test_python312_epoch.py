"""Tests for Python 3.12 epoch readiness."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_governance.epoch.python312 import build_python312_epoch_readiness
from di_effect_governance.epoch.python312 import python312_epoch_summary_lines
from di_effect_governance.epoch.python312_cli import main
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_stdlib.config.loaders.formats.toml import write_toml_text
from tests._json import load_json_mapping_file
from tests._json import parse_json_mapping_text

# ============================================================================
# Private Helpers
# ============================================================================


def _write_repo_policy(
    root: Path,
    *,
    min_python: str,
    default_python: str,
) -> None:
    write_toml_text(
        root.joinpath('pyproject.toml'),
        '\n'.join(
            [
                '[project]',
                'requires-python = ">=3.12,<3.15"',
                '',
                '[tool.di_effect.python]',
                f'min = "{min_python}"',
                'max = "3.14"',
                f'default = "{default_python}"',
                '',
            ]
        ),
    )


def _write_package_pyproject(
    root: Path,
    package_name: str,
    *,
    requires_python: str,
) -> None:
    package_dir = root / 'packages' / package_name
    package_dir.mkdir(parents=True)
    write_toml_text(
        package_dir.joinpath('pyproject.toml'),
        '\n'.join(
            [
                '[project]',
                f'name = "{package_name}"',
                f'requires-python = "{requires_python}"',
                '',
            ]
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_python312_epoch_readiness_reports_active_floor_blockers(tmp_path: Path) -> None:
    _write_repo_policy(tmp_path, min_python='3.6', default_python='3.12')
    _write_package_pyproject(tmp_path, 'di-effect-core', requires_python='>=3.6,<3.14')
    (tmp_path / 'packages/di-effect-foundation').mkdir(parents=True)
    (tmp_path / '.config/tooling/repo').mkdir(parents=True)
    write_toml_text(tmp_path / '.config/tooling/repo/py36_compat.toml', '[scan]\n')

    payload = build_python312_epoch_readiness(
        tmp_path,
        design_prep_deferred_packs={
            'deferred_post_lts_count': 302,
            'pack_count': 6,
        },
        generated_at='2026-05-20T00:00:00Z',
    )
    lines = python312_epoch_summary_lines(payload)

    assert payload['schema_version'] == 'di-effect.python312-epoch-readiness.v1'
    assert payload['target_epoch']['status'] == 'activation-required'
    assert payload['root_python_policy']['default_is_python312'] is True
    assert payload['package_python_floors']['packages_below_target_count'] == 1
    assert payload['package_python_floors']['packages_excluding_target_max_count'] == 1
    assert payload['compat_boundary']['must_retire_for_epoch_switch'] is True
    assert payload['design_prep']['deferred_post_lts_count'] == 302
    assert payload['design_prep']['promotes_deferred_to_current_support'] is False
    assert [row['gate'] for row in payload['activation_blockers']] == [
        'package-runtime-floors',
        'package-runtime-upper-bounds',
        'retired-compat-boundary',
    ]
    assert payload['next_action']['kind'] == 'open-python312-epoch-transition'
    assert 'python312_epoch: state=activation-required' in lines[1]
    assert 'python312_terminal_window: root_max=3.14 package_excluding_target_max=1' in lines[2]
    assert 'design_prep_epoch_evidence: deferred_entries=302 deferred_packs=6' in lines


def test_python312_epoch_readiness_reports_active_after_floor_switch(tmp_path: Path) -> None:
    _write_repo_policy(tmp_path, min_python='3.12', default_python='3.12')
    _write_package_pyproject(tmp_path, 'di-effect-core', requires_python='>=3.12,<3.15')

    payload = build_python312_epoch_readiness(
        tmp_path,
        design_prep_deferred_packs={
            'deferred_post_lts_count': 0,
            'pack_count': 0,
        },
    )

    assert payload['target_epoch']['status'] == 'active'
    assert payload['epoch_switch']['status'] == 'completed'
    assert payload['activation_blockers'] == []
    assert {
        'gate': 'design-prep-deferred-evidence',
        'status': 'cleared',
    } in payload['activation_gates']
    assert payload['next_action']['kind'] == 'open-post-lts-target-topology'


def test_python312_epoch_readiness_projects_deferred_transition_candidate(
    tmp_path: Path,
) -> None:
    _write_repo_policy(tmp_path, min_python='3.12', default_python='3.12')
    _write_package_pyproject(tmp_path, 'di-effect-core', requires_python='>=3.12,<3.15')

    payload = build_python312_epoch_readiness(
        tmp_path,
        design_prep_deferred_packs={
            'deferred_post_lts_count': 302,
            'pack_count': 6,
            'recommended_pack_id': 'post-lts/target-capability-proposals',
            'recommended_transition_candidate_id': (
                'python312-epoch/post-lts-target-capability-proposals'
            ),
            'recommended_task_branch': 'task/post-lts-target-capability-proposals-transition',
            'recommended_pack': {
                'pack_id': 'post-lts/target-capability-proposals',
                'transition_candidate_id': ('python312-epoch/post-lts-target-capability-proposals'),
                'suggested_task_branch': ('task/post-lts-target-capability-proposals-transition'),
                'prerequisite_refs': ['post-LTS backend boundary'],
                'evidence_refs': ['var/artifacts/coordination/design_prep_deferred_packs.json'],
            },
        },
    )
    lines = python312_epoch_summary_lines(payload)

    assert payload['target_epoch']['status'] == 'ready-for-epoch-switch'
    assert payload['design_prep']['recommended_pack_id'] == ('post-lts/target-capability-proposals')
    assert payload['design_prep']['recommended_transition_candidate_id'] == (
        'python312-epoch/post-lts-target-capability-proposals'
    )
    assert payload['design_prep']['recommended_task_branch'] == (
        'task/post-lts-target-capability-proposals-transition'
    )
    assert payload['design_prep']['recommended_prerequisite_refs'] == ['post-LTS backend boundary']
    assert payload['design_prep']['recommended_evidence_refs'] == [
        'var/artifacts/coordination/design_prep_deferred_packs.json'
    ]
    assert payload['next_action']['kind'] == 'open-python312-epoch-transition'
    assert {
        'gate': 'design-prep-deferred-evidence',
        'status': 'present',
    } in payload['activation_gates']
    assert payload['next_action']['selected_pack_id'] == ('post-lts/target-capability-proposals')
    assert payload['next_action']['suggested_task_branch'] == (
        'task/post-lts-target-capability-proposals-transition'
    )
    assert (
        'design_prep_epoch_candidate: pack=post-lts/target-capability-proposals '
        'candidate=python312-epoch/post-lts-target-capability-proposals '
        'branch=task/post-lts-target-capability-proposals-transition'
    ) in lines


def test_python312_epoch_readiness_derives_candidate_from_stale_pack_artifact(
    tmp_path: Path,
) -> None:
    _write_repo_policy(tmp_path, min_python='3.12', default_python='3.12')
    _write_package_pyproject(tmp_path, 'di-effect-core', requires_python='>=3.12,<3.15')

    payload = build_python312_epoch_readiness(
        tmp_path,
        design_prep_deferred_packs={
            'deferred_post_lts_count': 284,
            'pack_count': 2,
            'packs': [
                {'pack_id': 'post-lts/docs-taxonomy-and-architecture'},
                {
                    'pack_id': 'post-lts/target-capability-proposals',
                    'requires': ['post-LTS backend boundary'],
                },
            ],
        },
    )

    assert payload['design_prep']['recommended_pack_id'] == ('post-lts/target-capability-proposals')
    assert payload['design_prep']['recommended_transition_candidate_id'] == (
        'python312-epoch/post-lts-target-capability-proposals'
    )
    assert payload['design_prep']['recommended_task_branch'] == (
        'task/post-lts-target-capability-proposals-transition'
    )
    assert payload['design_prep']['recommended_prerequisite_refs'] == ['post-LTS backend boundary']


def test_python312_epoch_readiness_blocks_stale_upper_bounds(tmp_path: Path) -> None:
    _write_repo_policy(tmp_path, min_python='3.12', default_python='3.12')
    _write_package_pyproject(tmp_path, 'di-effect-core', requires_python='>=3.12,<3.14')

    payload = build_python312_epoch_readiness(
        tmp_path,
        design_prep_deferred_packs={
            'deferred_post_lts_count': 0,
            'pack_count': 0,
        },
    )

    assert payload['target_epoch']['status'] == 'activation-required'
    assert payload['package_python_floors']['packages_below_target_count'] == 0
    assert payload['package_python_floors']['packages_excluding_target_max_count'] == 1
    assert payload['activation_blockers'] == [
        {
            'gate': 'package-runtime-upper-bounds',
            'reason': 'package runtime upper bounds exclude Python 3.14',
            'count': 1,
            'evidence_refs': ['packages/di-effect-core/pyproject.toml'],
        }
    ]


def test_python312_epoch_readiness_reads_deferred_packs_from_artifact_root(
    tmp_path: Path,
) -> None:
    code_root = tmp_path / 'task-checkout'
    artifact_root = tmp_path / 'primary-checkout'
    code_root.mkdir()
    artifact_root.mkdir()
    _write_repo_policy(code_root, min_python='3.6', default_python='3.12')
    _write_package_pyproject(code_root, 'di-effect-core', requires_python='>=3.6,<3.14')
    write_json_mapping(
        artifact_root / 'var/artifacts/coordination/design_prep_deferred_packs.json',
        {
            'deferred_post_lts_count': 302,
            'pack_count': 6,
        },
        ensure_parent=True,
        sort_keys=True,
    )

    payload = build_python312_epoch_readiness(
        code_root,
        design_prep_artifact_root=artifact_root,
    )

    assert payload['root'] == code_root.resolve().as_posix()
    assert payload['design_prep']['deferred_post_lts_count'] == 302
    assert payload['design_prep']['deferred_pack_count'] == 6


def test_python312_epoch_cli_emits_json_and_record(
    tmp_path: Path,
    capsys: object,
) -> None:
    _write_repo_policy(tmp_path, min_python='3.6', default_python='3.12')
    _write_package_pyproject(tmp_path, 'di-effect-core', requires_python='>=3.6,<3.14')

    exit_code = main(['--root', str(tmp_path), '--output', 'json', '--record'])

    assert exit_code == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    report_path = tmp_path / 'var/artifacts/coordination/python312_epoch_readiness.json'
    recorded = load_json_mapping_file(report_path)
    assert payload['schema_version'] == 'di-effect.python312-epoch-readiness.v1'
    assert recorded['schema_version'] == payload['schema_version']
