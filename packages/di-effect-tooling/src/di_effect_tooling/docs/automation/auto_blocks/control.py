"""Documentation auto-block control runtime.

Responsibility: load auto-block policy and update governed documentation blocks.
Usage: invoked through ``di-effect docs auto-blocks``.
Boundary: policy selection plus document block replacement only; block rendering stays separate.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from pathlib import Path

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.docs.automation.auto_blocks.render import render_block

# ============================================================================
# Types and Constants
# ============================================================================

AUTO_BLOCK_START = '<!-- DOC-AUTO: {0} -->'
AUTO_BLOCK_START_SUFFIXED = '<!-- DOC-AUTO: {0}:start -->'
AUTO_BLOCK_END = '<!-- /DOC-AUTO -->'

# ============================================================================
# Public API
# ============================================================================


def load_governance_policy(path: Path) -> dict:
    """Load the docs governance policy as a top-level mapping."""
    return load_toml_mapping(path)


def resolve_governance_path(root: Path, config_value: str) -> Path:
    """Resolve one governance config path under the repository root."""
    path = Path(config_value)
    if not path.is_absolute():
        path = root / path
    if not path.exists():
        raise ValueError(f'Governance config not found: {path}')
    return path


def select_auto_blocks(payload: dict, block_id: str | None) -> list[tuple[str, Path]]:
    """Select configured auto-blocks, optionally limited to one block id."""
    raw = payload.get('auto_blocks', {}) if isinstance(payload, dict) else {}
    selected = []
    if not isinstance(raw, dict):
        return selected
    for name, entry in raw.items():
        if not isinstance(entry, dict) or not entry.get('doc_path'):
            continue
        if block_id and name != block_id:
            continue
        selected.append((str(name), Path(str(entry['doc_path']))))
    return selected


def process_auto_blocks(
    root: Path,
    policy: dict,
    auto_blocks: Iterable[tuple[str, Path]],
    *,
    check: bool,
) -> dict:
    """Update or verify the selected auto-blocks."""
    updated: list[str] = []
    drift: list[str] = []
    for block_id, doc_path in auto_blocks:
        result = _update_doc_block(root, policy, block_id, doc_path, check=check)
        updated_path = result.get('updated_path') if isinstance(result, dict) else None
        if updated_path:
            updated.append(str(updated_path))
            if check and _doc_has_auto_block_drift(root, policy, block_id, doc_path):
                drift.append(doc_path.as_posix())
    if check and drift:
        messages = ['Auto blocks out of date:', *[f'- {path}' for path in drift]]
        return {'drift': drift, 'exit_code': 1, 'messages': messages, 'updated': updated}
    message = 'Auto blocks up to date.' if check else 'Auto blocks updated.'
    return {'drift': [], 'exit_code': 0, 'messages': [message], 'updated': updated}


# ============================================================================
# Private Helpers
# ============================================================================


def _update_doc_block(
    root: Path, policy: dict, block_id: str, doc_path: Path, *, check: bool
) -> dict:
    target = root / doc_path
    if not target.exists():
        return {
            'messages': [f'Auto block target missing: {doc_path.as_posix()}'],
            'updated_path': '',
        }
    content = read_text(target, encoding='utf-8')
    rendered = render_block(block_id, root, policy, doc_path=doc_path)
    start = _resolve_auto_block_start(content, block_id)
    updated = _replace_block(content, start, AUTO_BLOCK_END, rendered)
    if updated == content:
        return {'messages': [], 'updated_path': ''}
    if not check:
        write_text(target, updated, encoding='utf-8', newline='\n')
    return {'messages': [], 'updated_path': doc_path.as_posix()}


def _doc_has_auto_block_drift(root: Path, policy: dict, block_id: str, doc_path: Path) -> bool:
    target = root / doc_path
    if not target.exists():
        return False
    content = read_text(target, encoding='utf-8')
    rendered = render_block(block_id, root, policy, doc_path=doc_path)
    start = _resolve_auto_block_start(content, block_id)
    return _replace_block(content, start, AUTO_BLOCK_END, rendered) != content


def _resolve_auto_block_start(content: str, block_id: str) -> str:
    for start in _auto_block_start_markers(block_id):
        if start in content:
            return start
    return AUTO_BLOCK_START.format(block_id)


def _auto_block_start_markers(block_id: str) -> tuple[str, str]:
    return (AUTO_BLOCK_START.format(block_id), AUTO_BLOCK_START_SUFFIXED.format(block_id))


def _replace_block(content: str, start: str, end: str, block: str) -> str:
    lines = content.splitlines()
    output = []
    index = None
    in_block = False
    for line in lines:
        if not in_block and start in line:
            if index is None:
                index = len(output)
            in_block = True
            continue
        if in_block:
            if end in line:
                in_block = False
            continue
        output.append(line)
    if index is None:
        output.append('')
        index = len(output)
    rendered_lines = block.rstrip('\n').splitlines()
    block_lines = [start, '', *rendered_lines, '', end] if rendered_lines else [start, '', end]
    output[index:index] = block_lines
    return '\n'.join(output).rstrip() + '\n'
