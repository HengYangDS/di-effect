"""Tests for external project governance CLI surface."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from pathlib import Path

from di_effect_governance.kernel.external.cli import main

# ============================================================================
# Private Helpers
# ============================================================================


def _write_profile(tmp_path: Path) -> Path:
    project_root = tmp_path / 'external_project'
    source_dir = project_root / 'src'
    source_dir.mkdir(parents=True)
    (source_dir / 'model.py').write_text('VALUE = 1\n', encoding='utf-8')
    profile_path = project_root / 'governance-profile.json'
    profile_path.write_text(
        json.dumps(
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
                    'commands': ['{} -c "print(123)"'.format(sys.executable)],
                },
                'evidence_sink': {
                    'sink_id': 'local-json',
                    'kind': 'local',
                    'refs': ['var/evidence'],
                },
            },
            indent=2,
            sort_keys=True,
        ),
        encoding='utf-8',
    )
    return profile_path


# ============================================================================
# Tests
# ============================================================================


def test_external_governance_cli_runs_profile_with_filesystem_runtime(
    tmp_path: Path,
    capsys,
) -> None:
    profile_path = _write_profile(tmp_path)

    exit_code = main(
        [
            '--profile',
            str(profile_path),
            '--filesystem-runtime',
        ]
    )

    output = json.loads(capsys.readouterr().out)
    assert exit_code == 0
    assert output['status'] == 'succeeded'
    assert output['profile_id'] == 'quant-fixture'
    assert output['subject_ids'] == ['project.quant.model']
    assert output['backend_refs'] == [
        'governance.runtime.planning',
        'mode.observe',
        'governance.adapter.scanner',
        'governance.adapter.proof',
        'governance.adapter.evidence',
        'governance.adapter.chronicle',
        'governance.adapter.projection',
    ]
    assert len(output['evidence_refs']) == 5
    for ref in output['evidence_refs']:
        assert Path(ref).exists()
