"""Tests for workflow artifact-to-source mapping helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.docs.automation.optimize.agentic.workflow.mapping as module

# ============================================================================
# Tests
# ============================================================================


def test_build_replacement_manifest_maps_svg_back_to_source(tmp_path: Path) -> None:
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

    svg_name = module.artifact_svg_name(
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

    manifest = module.build_replacement_manifest(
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
    assert entry['best_svg'].endswith(f'/best/{svg_name}')
    assert manifest['summary']['mapped_files'] == 1
    assert manifest['summary']['unmapped_files'] == 0


def test_build_replacement_manifest_marks_unmapped_files(tmp_path: Path) -> None:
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

    manifest = module.build_replacement_manifest(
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


def test_build_replacement_manifest_uses_provided_source_index(tmp_path: Path) -> None:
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

    manifest = module.build_replacement_manifest(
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
