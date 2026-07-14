"""Tests for Python 3.12 epoch readiness."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_governance.epoch.python312 import build_python312_epoch_readiness
from di_effect_governance.epoch.python312 import python312_epoch_summary_lines
from di_effect_governance.epoch.python312_cli import main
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
    requires_python: str = '>=3.12',
) -> None:
    write_toml_text(
        root.joinpath('pyproject.toml'),
        '\n'.join(
            [
                '[project]',
                f'requires-python = "{requires_python}"',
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


def test_python312_epoch_readiness_reports_runtime_window_blockers(tmp_path: Path) -> None:
    _write_repo_policy(tmp_path, min_python='3.11', default_python='3.12')
    _write_package_pyproject(tmp_path, 'di-effect-core', requires_python='>=3.11')

    payload = build_python312_epoch_readiness(tmp_path, generated_at='2026-05-20T00:00:00Z')
    lines = python312_epoch_summary_lines(payload)

    assert payload['schema_version'] == 'di-effect.python312-epoch-readiness.v1'
    assert payload['target_epoch']['status'] == 'activation-required'
    assert payload['root_python_policy']['default_is_python312'] is True
    assert payload['root_python_policy']['root_min_below_target'] is True
    assert payload['package_python_floors']['packages_below_target_count'] == 1
    assert payload['package_python_floors']['packages_with_upper_bound_count'] == 0
    assert [row['gate'] for row in payload['activation_blockers']] == [
        'root-runtime-window',
        'package-runtime-floors',
    ]
    assert payload['next_action']['kind'] == 'open-python312-epoch-transition'
    assert 'python312_epoch: state=activation-required' in lines[1]
    assert 'python312_metadata_boundary: root_upper_bound=- package_with_upper_bound=0' in lines[2]


def test_python312_epoch_readiness_reports_active_after_floor_switch(tmp_path: Path) -> None:
    _write_repo_policy(tmp_path, min_python='3.12', default_python='3.12')
    _write_package_pyproject(tmp_path, 'di-effect-core', requires_python='>=3.12')

    payload = build_python312_epoch_readiness(tmp_path)

    assert payload['target_epoch']['status'] == 'active'
    assert payload['epoch_switch']['status'] == 'completed'
    assert payload['activation_blockers'] == []
    assert payload['next_action']['kind'] == 'open-post-lts-target-topology'


def test_python312_epoch_readiness_blocks_any_package_metadata_upper_bound(tmp_path: Path) -> None:
    _write_repo_policy(tmp_path, min_python='3.12', default_python='3.12')
    _write_package_pyproject(tmp_path, 'di-effect-core', requires_python='>=3.12,<3.15')

    payload = build_python312_epoch_readiness(tmp_path)

    assert payload['target_epoch']['status'] == 'activation-required'
    assert payload['package_python_floors']['packages_below_target_count'] == 0
    assert payload['package_python_floors']['packages_with_upper_bound_count'] == 1
    assert payload['activation_blockers'] == [
        {
            'gate': 'package-metadata-upper-bounds',
            'reason': 'package requires-python metadata contains an upper bound',
            'count': 1,
            'evidence_refs': ['packages/di-effect-core/pyproject.toml'],
        },
    ]


def test_python312_epoch_readiness_blocks_root_metadata_upper_bound(tmp_path: Path) -> None:
    _write_repo_policy(
        tmp_path,
        min_python='3.12',
        default_python='3.12',
        requires_python='>=3.12,<3.15',
    )
    _write_package_pyproject(tmp_path, 'di-effect-core', requires_python='>=3.12')

    payload = build_python312_epoch_readiness(tmp_path)

    assert payload['target_epoch']['status'] == 'activation-required'
    assert payload['root_python_policy']['requires_python_upper_bound'] == '3.14'
    assert payload['activation_blockers'] == [
        {
            'gate': 'root-metadata-upper-bound',
            'reason': 'root requires-python metadata contains an upper bound',
            'evidence_ref': 'pyproject.toml',
        },
    ]


def test_python312_epoch_cli_emits_json_and_record(
    tmp_path: Path,
    capsys: object,
) -> None:
    _write_repo_policy(tmp_path, min_python='3.11', default_python='3.12')
    _write_package_pyproject(tmp_path, 'di-effect-core', requires_python='>=3.11,<3.14')

    exit_code = main(['--root', str(tmp_path), '--output', 'json', '--record'])

    assert exit_code == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    report_path = tmp_path / 'var/artifacts/coordination/python312_epoch_readiness.json'
    recorded = load_json_mapping_file(report_path)
    assert payload['schema_version'] == 'di-effect.python312-epoch-readiness.v1'
    assert recorded['schema_version'] == payload['schema_version']
