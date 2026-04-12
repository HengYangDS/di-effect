"""Tests for scripts.run.run_architecture_graphs skip handling."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from di_effect_stdlib.io.text import read_text
from scripts.run import run_architecture_graphs
from tests._json import load_json_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_run_changed_only_skip_writes_summary_and_marker(monkeypatch, tmp_path: Path):
    reason = 'No relevant architecture changes detected; skipping graph generation.'
    messages = []

    monkeypatch.setattr(run_architecture_graphs, 'SCRIPT_ROOT', tmp_path)
    monkeypatch.setattr(
        run_architecture_graphs,
        'DEFAULT_SKIP_MARKER',
        tmp_path / 'var' / 'artifacts' / 'diagrams' / 'skip.txt',
    )
    monkeypatch.setattr(run_architecture_graphs, 'apply_pythonpath', dict)
    monkeypatch.setattr(run_architecture_graphs, '_should_skip_changed_only', lambda args: True)
    monkeypatch.setattr(run_architecture_graphs, 'emit_line', messages.append)
    monkeypatch.setattr(
        run_architecture_graphs,
        'run_labeled_command',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('run_labeled_command should not be called when skipping')
        ),
    )

    summary_path = tmp_path / 'var' / 'reports' / 'architecture' / 'graph-summary.json'
    args = SimpleNamespace(
        package='di_effect_core',
        source=tmp_path / 'packages' / 'di-effect-core' / 'src',
        likec4_dir=tmp_path / 'tools' / 'likec4' / 'models',
        likec4_outdir=tmp_path / 'var' / 'artifacts' / 'diagrams' / 'likec4',
        summary=summary_path,
        continue_on_error=False,
        changed_only=True,
        base='base',
        head='head',
        skip_likec4=True,
        skip_import_linter=True,
        skip_grimp=True,
        skip_pydeps=True,
        skip_pyan=True,
        skip_pyreverse=True,
    )

    exit_code = run_architecture_graphs._run(args)  # noqa: SLF001

    assert exit_code == 0
    payload = load_json_mapping_file(summary_path)
    assert payload['status'] == 'skipped'
    assert payload['reason'] == reason
    assert payload['steps'] == [{'name': 'change_detection', 'status': 'skipped'}]

    marker_path = tmp_path / 'var' / 'artifacts' / 'diagrams' / 'skip.txt'
    assert read_text(marker_path) == reason + '\n'
    assert messages == [
        reason,
        'Skip marker: var/artifacts/diagrams/skip.txt',
        'Summary: var/reports/architecture/graph-summary.json',
    ]
