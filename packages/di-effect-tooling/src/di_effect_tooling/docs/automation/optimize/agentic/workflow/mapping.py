"""Map Mermaid SVG artifacts back to source Markdown blocks."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.docs.runtime.paths import resolve_doc_paths
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

_FENCE_START_RE = re.compile(r'^\s*([`~]{3,})\s*mermaid(?:\s+.*)?$')
_FENCE_END_RE = re.compile(r'^\s*([`~]{3,})\s*$')

# ============================================================================
# Public API
# ============================================================================


def artifact_svg_name(*, rel_path: Path, index: int) -> str:
    """Build rendered SVG artifact filename from source path and block index."""
    digest = hashlib.sha256(f'{rel_path.as_posix()}:{index}'.encode()).hexdigest()[:12]
    return f'{rel_path.stem.replace(" ", "_")}_{index:02d}_{digest}.svg'


def build_replacement_manifest(
    *,
    compare_output_root: Path,
    compare_root: Path,
    compare_scope: List[Path],
    repo: Path,
    renderer_quality: Dict[str, object],
    source_index: Optional[Dict[str, Dict[str, object]]] = None,
) -> Dict[str, object]:
    """Build a manifest mapping selected SVG artifacts to source Mermaid blocks."""
    if source_index is None:
        source_index = build_artifact_source_index(
            compare_root=compare_root,
            compare_scope=compare_scope,
            repo=repo,
        )
    entries: Dict[str, Dict[str, object]] = {}
    mapped = 0
    unmapped = 0
    files = mapping_or_empty(renderer_quality.get('files'))
    for svg_name in sorted(files):
        metrics = mapping_or_empty(files.get(svg_name))
        source = source_index.get(svg_name)
        if source is None:
            mapped_source = {'source_file': '', 'block_index': 0, 'start_line': 0}
            unmapped += 1
        else:
            mapped_source = source
            mapped += 1
        entries[svg_name] = {
            **mapped_source,
            'selected_renderer': metrics.get('selected_renderer', ''),
            'tie_break_applied': metrics.get('tie_break_applied', False),
            'best_svg': (compare_output_root / 'best' / svg_name).as_posix(),
            'dagre_svg': (compare_output_root / 'dagre' / svg_name).as_posix(),
            'elk_svg': (compare_output_root / 'elk' / svg_name).as_posix(),
            'dagre': metrics.get('dagre', {}),
            'elk': metrics.get('elk', {}),
        }
    return {
        'summary': {
            'total_files': len(entries),
            'mapped_files': mapped,
            'unmapped_files': unmapped,
            'compare_root': str(compare_root),
            'compare_scope': [path.as_posix() for path in compare_scope],
        },
        'entries': entries,
    }


def build_artifact_source_index(
    *,
    compare_root: Path,
    compare_scope: List[Path],
    repo: Path,
) -> Dict[str, Dict[str, object]]:
    """Build index from rendered SVG filename to source block metadata."""
    source_index: Dict[str, Dict[str, object]] = {}
    for markdown_path in _resolve_compare_markdown_files(
        compare_root=compare_root,
        compare_scope=compare_scope,
        repo=repo,
    ):
        rel_path = markdown_path.relative_to(repo)
        for block_index, start_line in enumerate(
            _extract_mermaid_block_start_lines(markdown_path), 1
        ):
            source_index[artifact_svg_name(rel_path=rel_path, index=block_index)] = {
                'source_file': rel_path.as_posix(),
                'block_index': block_index,
                'start_line': start_line,
            }
    return source_index


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_compare_markdown_files(
    *, compare_root: Path, compare_scope: List[Path], repo: Path
) -> List[Path]:
    normalized_scope = [path if path.is_absolute() else repo / path for path in compare_scope]
    if not normalized_scope:
        normalized_scope = [compare_root]
    return resolve_doc_paths(repo, paths=normalized_scope, repo_root=repo)


def _extract_mermaid_block_start_lines(path: Path) -> List[int]:
    try:
        lines = read_lines(path, encoding='utf-8')
    except OSError:
        return []
    start_lines: List[int] = []
    in_mermaid = False
    fence_char = ''
    fence_len = 0
    current_start_line = 0
    for line_no, line in enumerate(lines, 1):
        stripped = line.strip()
        if not in_mermaid:
            match = _FENCE_START_RE.match(stripped)
            if match:
                fence_char = match.group(1)[0]
                fence_len = len(match.group(1))
                current_start_line = line_no + 1
                in_mermaid = True
            continue
        end_match = _FENCE_END_RE.match(stripped)
        if (
            end_match
            and end_match.group(1)[0] == fence_char
            and len(end_match.group(1)) >= fence_len
        ):
            start_lines.append(current_start_line)
            current_start_line = 0
            in_mermaid = False
            fence_char = ''
            fence_len = 0
    return start_lines
