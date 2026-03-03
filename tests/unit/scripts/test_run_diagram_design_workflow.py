"""Tests for scripts.run.run_diagram_design_workflow."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_diagram_design_workflow

# ============================================================================
# Tests
# ============================================================================


def test_build_likec4_command_contains_expected_parts():
    command = run_diagram_design_workflow._build_likec4_command(  # noqa: SLF001
        models_dir=Path('tools/likec4/models'),
        outdir=Path('var/artifacts/docs/mermaid/likec4'),
        use_dot=True,
    )
    assert '-m' in command
    assert 'di_effect_tooling.tools.likec4' in command
    assert '--' in command
    assert 'gen' in command
    assert 'mermaid' in command
    assert '--use-dot' in command
    assert any(item.replace('\\', '/').endswith('tools/likec4/models') for item in command)


def test_build_compare_command_contains_expected_parts():
    command = run_diagram_design_workflow._build_compare_command(  # noqa: SLF001
        compare_root=Path('examples'),
        compare_jobs=4,
        compare_cache=False,
        compare_scope=[Path('examples/README.md')],
    )
    assert '-m' in command
    assert 'scripts.run.run_mermaid_layout_compare' in command
    assert '--root' in command
    assert 'examples' in command
    assert '--jobs' in command
    assert '--no-cache' in command
    assert any(item.replace('\\', '/').endswith('examples/README.md') for item in command)


def test_run_builds_default_scope_when_empty(monkeypatch):
    seen_commands = []

    def _fake_run_labeled_command(_label, command, cwd, env=None):  # noqa: ARG001
        seen_commands.append(command)
        return 0

    def _fake_repo_root():
        return Path.cwd()

    monkeypatch.setattr(
        run_diagram_design_workflow, 'run_labeled_command', _fake_run_labeled_command
    )
    monkeypatch.setattr(run_diagram_design_workflow, 'repo_root', _fake_repo_root)

    args = SimpleNamespace(
        models_dir='tools/likec4/models',
        candidates_root='var/artifacts/docs/diagram-design/candidates',
        selected_outdir='var/artifacts/docs/mermaid/likec4_best',
        report_path='var/artifacts/docs/diagram-design/report.json',
        showcase_path='var/artifacts/docs/diagram-design/SHOWCASE.md',
        compare_root='examples',
        compare_jobs=None,
        compare_cache=None,
        use_dot=True,
        skip_likec4=True,
        skip_compare=False,
        compare_scope=[],
    )
    assert run_diagram_design_workflow._run(args) == 0  # noqa: SLF001
    assert seen_commands
    compare_cmd = seen_commands[0]
    assert any(item.replace('\\', '/').endswith('examples/README.md') for item in compare_cmd)


def test_score_mermaid_text_counts_back_edges_and_hubs():
    text = '\n'.join(
        [
            'graph LR',
            'A@{ shape: rectangle, label: "A node" }',
            'B@{ shape: rectangle, label: "B node" }',
            'C@{ shape: rectangle, label: "This is a very long label beyond threshold" }',
            'A --> B',
            'B --> C',
            'C --> A',
            'A --> C',
            'A --> C',
            'A --> C',
            'A --> C',
            'A --> C',
            'A --> C',
        ]
    )
    metrics = run_diagram_design_workflow._score_mermaid_text(text)  # noqa: SLF001
    assert metrics['nodes'] == 3
    assert metrics['edges'] == 9
    assert metrics['back_edges'] >= 1
    assert metrics['long_labels'] == 1
    assert metrics['hubs'] >= 1


def test_select_candidate_prefers_dot_on_equal_score():
    selected, tie_break_applied = run_diagram_design_workflow._select_candidate(  # noqa: SLF001
        {
            'likec4-wasm': {'score': 75.0},
            'likec4-dot': {'score': 75.0},
        },
    )
    assert selected == 'likec4-dot'
    assert tie_break_applied is True


def test_select_renderer_prefers_elk_on_equal_score():
    selected, tie_break_applied = run_diagram_design_workflow._select_renderer(  # noqa: SLF001
        dagre_score=72.0,
        elk_score=72.0,
    )
    assert selected == 'elk'
    assert tie_break_applied is True


def test_score_svg_layout_penalizes_overlaps_and_crossings(tmp_path):
    good_svg = tmp_path / 'good.svg'
    bad_svg = tmp_path / 'bad.svg'
    good_svg.write_text(
        '\n'.join(
            [
                '<svg viewBox="0 0 400 220" xmlns="http://www.w3.org/2000/svg">',
                '  <g class="node default" transform="translate(80,70)"><rect x="-30" y="-15" width="60" height="30"/></g>',
                '  <g class="node default" transform="translate(300,70)"><rect x="-30" y="-15" width="60" height="30"/></g>',
                '  <path d="M 80 70 L 300 70"/>',
                '</svg>',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    bad_svg.write_text(
        '\n'.join(
            [
                '<svg viewBox="0 0 400 220" xmlns="http://www.w3.org/2000/svg">',
                '  <g class="node default" transform="translate(100,100)"><rect x="-50" y="-20" width="120" height="60"/></g>',
                '  <g class="node default" transform="translate(120,110)"><rect x="-50" y="-20" width="120" height="60"/></g>',
                '  <path d="M 20 20 L 380 200"/>',
                '  <path d="M 20 200 L 380 20"/>',
                '</svg>',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    good = run_diagram_design_workflow._score_svg_layout(good_svg)  # noqa: SLF001
    bad = run_diagram_design_workflow._score_svg_layout(bad_svg)  # noqa: SLF001
    assert good['score'] > bad['score']
    assert bad['overlaps'] >= 1
    assert bad['crossings'] >= 1


def test_run_selects_best_candidate_and_writes_report(monkeypatch, tmp_path):
    repo = tmp_path
    (repo / 'tools/likec4/models').mkdir(parents=True, exist_ok=True)
    calls = []

    def _fake_run_labeled_command(_label, command, cwd, env=None):  # noqa: ARG001
        calls.append(command)
        assert cwd == repo
        outdir = Path(command[command.index('--outdir') + 1])
        outdir.mkdir(parents=True, exist_ok=True)
        if '--use-dot' in command:
            # Cleaner linear layout should score better.
            outdir.joinpath('index.mmd').write_text(
                '\n'.join(
                    [
                        'graph LR',
                        'A@{ shape: rectangle, label: "A" }',
                        'B@{ shape: rectangle, label: "B" }',
                        'C@{ shape: rectangle, label: "C" }',
                        'A --> B',
                        'B --> C',
                    ]
                )
                + '\n',
                encoding='utf-8',
            )
        else:
            # Dense graph with long labels and back edges should score lower.
            outdir.joinpath('index.mmd').write_text(
                '\n'.join(
                    [
                        'graph LR',
                        'A@{ shape: rectangle, label: "This is a very long label beyond threshold" }',
                        'B@{ shape: rectangle, label: "B" }',
                        'C@{ shape: rectangle, label: "C" }',
                        'A --> B',
                        'B --> C',
                        'C --> A',
                        'A --> C',
                        'A --> C',
                        'A --> C',
                        'A --> C',
                        'A --> C',
                    ]
                )
                + '\n',
                encoding='utf-8',
            )
        return 0

    def _fake_repo_root():
        return repo

    monkeypatch.setattr(run_diagram_design_workflow, 'repo_root', _fake_repo_root)
    monkeypatch.setattr(
        run_diagram_design_workflow,
        '_resolve_graphviz_bin_dir',
        lambda: Path('C:/Program Files/Graphviz/bin'),
    )
    monkeypatch.setattr(
        run_diagram_design_workflow, 'run_labeled_command', _fake_run_labeled_command
    )

    args = SimpleNamespace(
        models_dir='tools/likec4/models',
        candidates_root='var/artifacts/docs/diagram-design/candidates',
        selected_outdir='var/artifacts/docs/mermaid/likec4_best',
        report_path='var/artifacts/docs/diagram-design/report.json',
        showcase_path='var/artifacts/docs/diagram-design/SHOWCASE.md',
        compare_root='examples',
        compare_jobs=None,
        compare_cache=None,
        use_dot=True,
        skip_likec4=False,
        skip_compare=True,
        compare_scope=[],
    )
    assert run_diagram_design_workflow._run(args) == 0  # noqa: SLF001
    assert len(calls) == 2

    report = json.loads(
        (repo / 'var/artifacts/docs/diagram-design/report.json').read_text(encoding='utf-8'),
    )
    assert report['selected'] == 'likec4-dot'
    assert 'selection' in report
    showcase = repo / 'var/artifacts/docs/diagram-design/SHOWCASE.md'
    assert showcase.exists()
    best_file = repo / 'var/artifacts/docs/mermaid/likec4_best/index.mmd'
    assert best_file.exists()
    assert '-->' in best_file.read_text(encoding='utf-8')


def test_run_skips_dot_candidate_when_graphviz_missing(monkeypatch, tmp_path):
    repo = tmp_path
    (repo / 'tools/likec4/models').mkdir(parents=True, exist_ok=True)
    calls = []

    def _fake_run_labeled_command(_label, command, cwd, env=None):  # noqa: ARG001
        calls.append(command)
        assert cwd == repo
        outdir = Path(command[command.index('--outdir') + 1])
        outdir.mkdir(parents=True, exist_ok=True)
        outdir.joinpath('index.mmd').write_text(
            'graph LR\nA@{ shape: rectangle, label: "A" }\nB@{ shape: rectangle, label: "B" }\nA --> B\n',
            encoding='utf-8',
        )
        return 0

    def _fake_repo_root():
        return repo

    monkeypatch.setattr(run_diagram_design_workflow, 'repo_root', _fake_repo_root)
    monkeypatch.setattr(run_diagram_design_workflow, '_resolve_graphviz_bin_dir', lambda: None)
    monkeypatch.setattr(
        run_diagram_design_workflow, 'run_labeled_command', _fake_run_labeled_command
    )

    args = SimpleNamespace(
        models_dir='tools/likec4/models',
        candidates_root='var/artifacts/docs/diagram-design/candidates',
        selected_outdir='var/artifacts/docs/mermaid/likec4_best',
        report_path='var/artifacts/docs/diagram-design/report.json',
        showcase_path='var/artifacts/docs/diagram-design/SHOWCASE.md',
        compare_root='examples',
        compare_jobs=None,
        compare_cache=None,
        use_dot=True,
        skip_likec4=False,
        skip_compare=True,
        compare_scope=[],
    )
    assert run_diagram_design_workflow._run(args) == 0  # noqa: SLF001
    assert len(calls) == 1

    report = json.loads(
        (repo / 'var/artifacts/docs/diagram-design/report.json').read_text(encoding='utf-8'),
    )
    assert report['selected'] == 'likec4-wasm'
    showcase = repo / 'var/artifacts/docs/diagram-design/SHOWCASE.md'
    assert showcase.exists()
