"""Tests for external project governance CLI surface."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import sys
from pathlib import Path

import pytest

from di_effect_governance.kernel.external.cli import main
from tests._json import load_json_mapping_file
from tests._json import parse_json_mapping_text
from tests._json import write_json_mapping_file

# ============================================================================
# Private Helpers
# ============================================================================


def _write_profile(tmp_path: Path) -> Path:
    project_root = tmp_path / 'external_project'
    source_dir = project_root / 'src'
    source_dir.mkdir(parents=True)
    (source_dir / 'model.py').write_text('VALUE = 1\n', encoding='utf-8')
    profile_path = project_root / 'governance-profile.json'
    write_json_mapping_file(
        profile_path,
        {
            'project': {
                'profile_id': 'quant-fixture',
                'repo_kind': 'python',
                'root_refs': ['.'],
                'command_surfaces': ['pytest'],
            },
            'subjects': {
                'subject_ids': ['project.quant.model'],
                'owner_surfaces': ['src'],
            },
            'policy': {
                'mode': 'observe',
                'allowed_interventions': ['observe'],
            },
            'proof': {
                'proof_set_ids': ['unit'],
                'commands': [f'{sys.executable} -c "print(123)"'],
            },
            'evidence_sink': {
                'sink_id': 'local-json',
                'kind': 'local',
                'refs': ['var/evidence'],
            },
        },
    )
    return profile_path


# ============================================================================
# Tests
# ============================================================================


def test_external_governance_cli_runs_profile_with_filesystem_runtime(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    profile_path = _write_profile(tmp_path)

    exit_code = main(
        [
            '--profile',
            str(profile_path),
            '--filesystem-runtime',
        ]
    )

    output = parse_json_mapping_text(capsys.readouterr().out)
    assert exit_code == 0
    assert output['schema_version'] == 'transition-runtime.gate-a.v1'
    assert output['status'] == 'succeeded'
    assert output['profile_id'] == 'quant-fixture'
    assert output['subject_ids'] == ['project.quant.model']
    assert output['runtime']['supported_modes'] == ['observe', 'advise']
    assert output['runtime']['mutation_supported'] is False
    assert output['runtime']['mutation_executed'] is False
    assert output['runtime']['local_filesystem_runtime'] is True
    assert output['runtime']['advice_produced'] is True
    assert output['runtime']['proof_executed'] is True
    assert output['runtime']['evidence_written'] is True
    assert output['runtime']['chronicle_written'] is True
    assert output['runtime']['projection_published'] is True
    assert output['adapter_refs']['advice']
    assert output['adapter_refs']['proof']
    assert output['adapter_refs']['scanner']
    assert output['backend_refs'] == [
        'governance.runtime.planning',
        'mode.observe',
        'governance.adapter.scanner',
        'governance.adapter.advice',
        'governance.adapter.proof',
        'governance.adapter.evidence',
        'governance.adapter.chronicle',
        'governance.adapter.projection',
    ]
    assert len(output['evidence_refs']) == 6
    for ref in output['evidence_refs']:
        assert Path(ref).exists()
    advice_ref = Path(output['adapter_refs']['advice'][0])
    assert load_json_mapping_file(advice_ref)['schema_version'] == (
        'di-effect.governance.filesystem.advice.v1'
    )
    state_ref = Path(output['adapter_refs']['scanner'][0])
    assert state_ref.parent == profile_path.parent / 'var' / 'evidence' / 'state'


def test_external_governance_cli_can_emit_compact_summary(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    profile_path = _write_profile(tmp_path)

    exit_code = main(
        [
            '--profile',
            str(profile_path),
            '--filesystem-runtime',
            '--output',
            'summary',
        ]
    )

    output = capsys.readouterr().out
    assert exit_code == 0
    assert 'schema: transition-runtime.gate-a.v1' in output
    assert 'profile: quant-fixture mode: observe' in output
    assert 'subjects: project.quant.model' in output
    assert 'mutation: supported=False executed=False' in output
    assert 'proof: executed=True' in output
    assert (
        'local_runtime: filesystem=True advice=True evidence=True chronicle=True projection=True'
        in output
    )


def test_external_governance_cli_runs_tracked_example_profile(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    fixture_root = (
        Path(__file__).resolve().parents[3]
        / 'examples'
        / 'data_platform'
        / 'governance'
        / 'external_runtime_profile'
    )
    project_root = tmp_path / 'external_runtime_profile'
    shutil.copytree(str(fixture_root), str(project_root))
    profile_path = project_root / 'governance-profile.json'
    payload = load_json_mapping_file(profile_path)
    command = f'{sys.executable} -c "print(123)"'
    payload['project']['command_surfaces'] = [command]
    payload['proof']['commands'] = [command]
    write_json_mapping_file(profile_path, payload)

    exit_code = main(
        [
            '--profile',
            str(profile_path),
            '--filesystem-runtime',
        ]
    )

    output = parse_json_mapping_text(capsys.readouterr().out)
    assert exit_code == 0
    assert output['schema_version'] == 'transition-runtime.gate-a.v1'
    assert output['profile_id'] == 'quant-external-runtime'
    assert output['subject_ids'] == ['project.quant.factor_model']
    assert output['runtime']['mutation_supported'] is False
    assert output['runtime']['proof_executed'] is True
