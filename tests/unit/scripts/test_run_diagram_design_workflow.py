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


def test_run_builds_default_scope_when_empty(monkeypatch, tmp_path):
    seen_commands = []

    def _fake_run_labeled_command(_label, command, cwd, env=None):  # noqa: ARG001
        seen_commands.append(command)
        return 0

    def _fake_repo_root():
        return tmp_path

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


def test_resolve_graphviz_bin_dir_honors_env_override(monkeypatch, tmp_path):
    suffix = '.exe' if run_diagram_design_workflow.os.name == 'nt' else ''
    graphviz_dir = tmp_path / 'graphviz' / 'bin'
    graphviz_dir.mkdir(parents=True, exist_ok=True)
    (graphviz_dir / f'dot{suffix}').write_text('dot\n', encoding='utf-8')
    (graphviz_dir / f'unflatten{suffix}').write_text('unflatten\n', encoding='utf-8')
    monkeypatch.setenv('DI_EFFECT_GRAPHVIZ_BIN', str(graphviz_dir))
    monkeypatch.setattr(run_diagram_design_workflow, 'find_executable', lambda _name: None)

    resolved = run_diagram_design_workflow._resolve_graphviz_bin_dir()  # noqa: SLF001
    assert resolved == graphviz_dir.resolve()


def test_resolve_graphviz_bin_dir_accepts_env_override_command_name(monkeypatch, tmp_path):
    suffix = '.exe' if run_diagram_design_workflow.os.name == 'nt' else ''
    graphviz_dir = tmp_path / 'graphviz' / 'bin'
    graphviz_dir.mkdir(parents=True, exist_ok=True)
    (graphviz_dir / f'dot{suffix}').write_text('dot\n', encoding='utf-8')
    (graphviz_dir / f'unflatten{suffix}').write_text('unflatten\n', encoding='utf-8')
    resolved_dot = graphviz_dir / f'dot{suffix}'
    monkeypatch.setenv('DI_EFFECT_GRAPHVIZ_BIN', 'custom-dot')
    monkeypatch.setattr(
        run_diagram_design_workflow,
        'find_executable',
        lambda name: str(resolved_dot) if name == 'custom-dot' else None,
    )

    resolved = run_diagram_design_workflow._resolve_graphviz_bin_dir()  # noqa: SLF001
    assert resolved == graphviz_dir.resolve()


def test_resolve_graphviz_bin_dir_uses_programfiles_env_anchor(monkeypatch, tmp_path):
    program_files = tmp_path / 'Program Files'
    graphviz_dir = program_files / 'Graphviz' / 'bin'
    graphviz_dir.mkdir(parents=True, exist_ok=True)
    (graphviz_dir / 'dot.exe').write_text('dot\n', encoding='utf-8')
    (graphviz_dir / 'unflatten.exe').write_text('unflatten\n', encoding='utf-8')
    monkeypatch.delenv('DI_EFFECT_GRAPHVIZ_BIN', raising=False)
    monkeypatch.setattr(run_diagram_design_workflow, '_is_windows_host', lambda: True)
    monkeypatch.setenv('PROGRAMFILES', str(program_files))
    monkeypatch.delenv('ProgramW6432', raising=False)
    monkeypatch.delenv('ProgramFiles(x86)', raising=False)
    monkeypatch.setattr(run_diagram_design_workflow, 'find_executable', lambda _name: None)

    resolved = run_diagram_design_workflow._resolve_graphviz_bin_dir()  # noqa: SLF001

    assert resolved == graphviz_dir.resolve()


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


def test_select_renderer_by_quality_prefers_fewer_edge_node_hits():
    selected, tie_break_applied = run_diagram_design_workflow._select_renderer_by_quality(  # noqa: SLF001
        dagre_metrics={
            'score': 80.0,
            'overlaps': 0,
            'crossings': 0,
            'edge_node_hits': 1,
        },
        elk_metrics={
            'score': 79.0,
            'overlaps': 0,
            'crossings': 3,
            'edge_node_hits': 0,
        },
    )
    assert selected == 'elk'
    assert tie_break_applied is False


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


def test_score_svg_layout_penalizes_edge_node_intersections(tmp_path):
    clean_svg = tmp_path / 'clean.svg'
    blocked_svg = tmp_path / 'blocked.svg'
    clean_svg.write_text(
        '\n'.join(
            [
                '<svg viewBox="0 0 520 220" xmlns="http://www.w3.org/2000/svg">',
                '  <g class="node default" transform="translate(80,110)"><rect x="-40" y="-20" width="80" height="40"/></g>',
                '  <g class="node default" transform="translate(260,110)"><rect x="-40" y="-20" width="80" height="40"/></g>',
                '  <g class="node default" transform="translate(440,110)"><rect x="-40" y="-20" width="80" height="40"/></g>',
                '  <path class="flowchart-link" d="M 80 60 L 440 60"/>',
                '</svg>',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    blocked_svg.write_text(
        '\n'.join(
            [
                '<svg viewBox="0 0 520 220" xmlns="http://www.w3.org/2000/svg">',
                '  <g class="node default" transform="translate(80,110)"><rect x="-40" y="-20" width="80" height="40"/></g>',
                '  <g class="node default" transform="translate(260,110)"><rect x="-40" y="-20" width="80" height="40"/></g>',
                '  <g class="node default" transform="translate(440,110)"><rect x="-40" y="-20" width="80" height="40"/></g>',
                '  <path class="flowchart-link" d="M 80 110 L 440 110"/>',
                '</svg>',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    clean = run_diagram_design_workflow._score_svg_layout(clean_svg)  # noqa: SLF001
    blocked = run_diagram_design_workflow._score_svg_layout(blocked_svg)  # noqa: SLF001
    assert clean['edge_node_hits'] == 0
    assert blocked['edge_node_hits'] >= 1
    assert clean['score'] > blocked['score']


def test_score_svg_layout_uses_polyline_for_edge_node_hits(tmp_path):
    curved_svg = tmp_path / 'curved.svg'
    curved_svg.write_text(
        '\n'.join(
            [
                '<svg viewBox="0 0 420 220" xmlns="http://www.w3.org/2000/svg">',
                '  <g class="node default" transform="translate(80,110)"><rect x="-40" y="-20" width="80" height="40"/></g>',
                '  <g class="node default" transform="translate(210,110)"><rect x="-40" y="-20" width="80" height="40"/></g>',
                '  <g class="node default" transform="translate(340,110)"><rect x="-40" y="-20" width="80" height="40"/></g>',
                '  <path class="flowchart-link" d="M 80 110 C 210 20 210 20 340 110"/>',
                '</svg>',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    metrics = run_diagram_design_workflow._score_svg_layout(curved_svg)  # noqa: SLF001
    assert metrics['edge_node_hits'] == 0


def test_aspect_ratio_penalty_only_applies_to_extremes():
    assert run_diagram_design_workflow._aspect_ratio_penalty(1.4) == 0.0  # noqa: SLF001
    assert run_diagram_design_workflow._aspect_ratio_penalty(0.6) > 0.0  # noqa: SLF001
    assert run_diagram_design_workflow._aspect_ratio_penalty(7.2) > 0.0  # noqa: SLF001


def test_build_replacement_manifest_maps_svg_back_to_source(tmp_path):
    repo = tmp_path
    markdown_path = repo / 'examples/README.md'
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(
        '\n'.join(
            [
                '# Example',
                '',
                '```mermaid',
                'flowchart LR',
                'A --> B',
                '```',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    compare_output_root = repo / 'var/artifacts/docs/mermaid/layout-compare'
    for name in ('dagre', 'elk', 'best'):
        (compare_output_root / name).mkdir(parents=True, exist_ok=True)

    svg_name = run_diagram_design_workflow._artifact_svg_name(  # noqa: SLF001
        rel_path=Path('examples/README.md'),
        index=1,
    )
    renderer_quality = {
        'files': {
            svg_name: {
                'selected_renderer': 'elk',
                'tie_break_applied': False,
                'dagre': {'score': 60.0},
                'elk': {'score': 70.0},
            },
        },
    }
    manifest = run_diagram_design_workflow._build_replacement_manifest(  # noqa: SLF001
        compare_output_root=compare_output_root,
        compare_root=repo / 'examples',
        compare_scope=[Path('examples/README.md')],
        repo=repo,
        renderer_quality=renderer_quality,
    )
    entry = manifest['entries'][svg_name]
    assert entry['source_file'] == 'examples/README.md'
    assert entry['block_index'] == 1
    assert entry['start_line'] == 4
    assert entry['selected_renderer'] == 'elk'
    assert entry['best_svg'].endswith('/best/{0}'.format(svg_name))
    assert manifest['summary']['mapped_files'] == 1
    assert manifest['summary']['unmapped_files'] == 0


def test_build_replacement_manifest_marks_unmapped_files(tmp_path):
    repo = tmp_path
    (repo / 'examples').mkdir(parents=True, exist_ok=True)
    compare_output_root = repo / 'var/artifacts/docs/mermaid/layout-compare'
    for name in ('dagre', 'elk', 'best'):
        (compare_output_root / name).mkdir(parents=True, exist_ok=True)

    svg_name = 'unknown_01_0123456789ab.svg'
    renderer_quality = {
        'files': {
            svg_name: {
                'selected_renderer': 'dagre',
                'tie_break_applied': False,
                'dagre': {'score': 61.0},
                'elk': {'score': 60.0},
            },
        },
    }
    manifest = run_diagram_design_workflow._build_replacement_manifest(  # noqa: SLF001
        compare_output_root=compare_output_root,
        compare_root=repo / 'examples',
        compare_scope=[Path('examples')],
        repo=repo,
        renderer_quality=renderer_quality,
    )
    entry = manifest['entries'][svg_name]
    assert entry['source_file'] == ''
    assert entry['block_index'] == 0
    assert entry['start_line'] == 0
    assert manifest['summary']['mapped_files'] == 0
    assert manifest['summary']['unmapped_files'] == 1


def test_evaluate_renderer_quality_filters_out_of_scope_artifacts(tmp_path):
    compare_output_root = tmp_path / 'var/artifacts/docs/mermaid/layout-compare'
    dagre_dir = compare_output_root / 'dagre'
    elk_dir = compare_output_root / 'elk'
    dagre_dir.mkdir(parents=True, exist_ok=True)
    elk_dir.mkdir(parents=True, exist_ok=True)

    shared_keep = 'keep_01_111111111111.svg'
    shared_drop = 'drop_01_222222222222.svg'
    svg_text = (
        '<svg viewBox="0 0 300 120" xmlns="http://www.w3.org/2000/svg">'
        '<g class="node default" transform="translate(70,60)"><rect x="-30" y="-15" width="60" height="30"/></g>'
        '<g class="node default" transform="translate(230,60)"><rect x="-30" y="-15" width="60" height="30"/></g>'
        '<path d="M 70 60 L 230 60"/>'
        '</svg>\n'
    )
    for name in (shared_keep, shared_drop):
        (dagre_dir / name).write_text(svg_text, encoding='utf-8')
        (elk_dir / name).write_text(svg_text, encoding='utf-8')

    quality = run_diagram_design_workflow._evaluate_renderer_quality(  # noqa: SLF001
        compare_output_root,
        include_names={shared_keep},
    )

    assert quality['summary']['files_compared'] == 1
    assert list(quality['files']) == [shared_keep]
    best_file = compare_output_root / 'best' / shared_keep
    dropped_file = compare_output_root / 'best' / shared_drop
    assert best_file.exists()
    assert not dropped_file.exists()


def test_build_replacement_manifest_uses_provided_source_index(tmp_path):
    compare_output_root = tmp_path / 'var/artifacts/docs/mermaid/layout-compare'
    for name in ('dagre', 'elk', 'best'):
        (compare_output_root / name).mkdir(parents=True, exist_ok=True)

    svg_name = 'preindexed_01_abcdef123456.svg'
    renderer_quality = {
        'files': {
            svg_name: {
                'selected_renderer': 'elk',
                'tie_break_applied': False,
                'dagre': {'score': 10.0},
                'elk': {'score': 20.0},
            },
        },
    }
    source_index = {
        svg_name: {
            'source_file': 'docs/demo.md',
            'block_index': 3,
            'start_line': 42,
        },
    }
    manifest = run_diagram_design_workflow._build_replacement_manifest(  # noqa: SLF001
        compare_output_root=compare_output_root,
        compare_root=tmp_path / 'docs',
        compare_scope=[Path('docs/demo.md')],
        repo=tmp_path,
        renderer_quality=renderer_quality,
        source_index=source_index,
    )

    entry = manifest['entries'][svg_name]
    assert entry['source_file'] == 'docs/demo.md'
    assert entry['block_index'] == 3
    assert entry['start_line'] == 42
    assert manifest['summary']['mapped_files'] == 1
    assert manifest['summary']['unmapped_files'] == 0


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
