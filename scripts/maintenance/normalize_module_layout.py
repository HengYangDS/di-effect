"""Normalize module layout section ordering and divider spacing."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._git_utils import git_changed_files
from scripts._shared._script_utils import repo_root
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(help='Normalize module layout sections.', add_completion=False)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)

DIVIDER_LINE = '# ============================================================================'
SCHEMA_PATH = SCRIPT_ROOT / '.codex' / 'module_layout.schema.json'
TARGET_DIRS = ('packages', 'tests', 'scripts', 'examples', 'tools')

# ============================================================================
# Helpers
# ============================================================================


def _load_schema(path: Path) -> dict:
    """Load schema."""
    if not path.exists():
        message = f'Module layout schema not found: {path}'
        raise FileNotFoundError(message)
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict):
        raise TypeError('Module layout schema must be a JSON object.')
    return data


def _context_for_path(root: Path, path: Path) -> str:
    """Internal helper for context for path."""
    rel = path.relative_to(root)
    if not rel.parts:
        return 'other'
    head = rel.parts[0]
    if head == 'packages':
        return 'library'
    if head in ('scripts', 'tools'):
        return 'script'
    if head == 'examples':
        return 'example'
    if head == 'tests':
        return 'test'
    return 'other'


def _iter_py_files(root: Path) -> Iterable[Path]:
    """Internal helper for iter py files."""
    for path in root.rglob('*.py'):
        if '__pycache__' in path.parts:
            continue
        yield path


def _strip_blank_edges(lines: List[str]) -> List[str]:
    """Internal helper for strip blank edges."""
    start = 0
    end = len(lines)
    while start < end and lines[start].strip() == '':
        start += 1
    while end > start and lines[end - 1].strip() == '':
        end -= 1
    return lines[start:end]


def _first_nonblank(lines: List[str]) -> Optional[str]:
    """Internal helper for first nonblank."""
    for line in lines:
        if line.strip():
            return line
    return None


def _last_top_level_line(lines: List[str]) -> Optional[str]:
    """Internal helper for last top level line."""
    for line in reversed(lines):
        if not line.strip():
            continue
        if line == line.lstrip():
            return line
    return None


def _is_top_level_def(line: str) -> bool:
    """Return whether top level def."""
    stripped = line.lstrip()
    if stripped.startswith('@'):
        return line == stripped
    return line == stripped and stripped.startswith(('def ', 'class '))


def _starts_with_def_block(lines: List[str]) -> bool:
    """Internal helper for starts with def block."""
    first = _first_nonblank(lines)
    if not first:
        return False
    return _is_top_level_def(first)


def _ends_with_def_block(lines: List[str]) -> bool:
    """Internal helper for ends with def block."""
    last_top = _last_top_level_line(lines)
    if not last_top:
        return False
    stripped = last_top.lstrip()
    return stripped.startswith(('def ', 'class '))


def _extract_sections(lines: List[str]) -> Tuple[List[str], List[Tuple[str, List[str]]], List[str]]:
    """Internal helper for extract sections."""
    prefix: List[str] = []
    sections: List[Tuple[str, List[str]]] = []
    suffix: List[str] = []
    idx = 0

    while idx < len(lines) and lines[idx].rstrip() != DIVIDER_LINE:
        idx += 1
    prefix = lines[:idx]

    while idx < len(lines) - 2:
        if lines[idx].rstrip() != DIVIDER_LINE:
            suffix = lines[idx:]
            break
        header_idx = idx + 1
        if not lines[header_idx].startswith('# '):
            suffix = lines[idx:]
            break
        trailer_idx = header_idx + 1
        if trailer_idx >= len(lines) or lines[trailer_idx].rstrip() != DIVIDER_LINE:
            suffix = lines[idx:]
            break
        name = lines[header_idx].lstrip('#').strip()
        content_start = trailer_idx + 1
        content_end = content_start
        while content_end < len(lines) and lines[content_end].rstrip() != DIVIDER_LINE:
            content_end += 1
        content = lines[content_start:content_end]
        sections.append((name, content))
        idx = content_end
        if idx >= len(lines):
            break

    if idx >= len(lines) and not suffix:
        suffix = []
    return prefix, sections, suffix


def _reorder_sections(
    sections: List[Tuple[str, List[str]]],
    context: str,
    schema: dict,
) -> Tuple[List[Tuple[str, List[str]]], List[str]]:
    """Internal helper for reorder sections."""
    issues: List[str] = []
    contexts = schema.get('contexts', {})
    context_spec = contexts.get(context)
    if context_spec is None:
        return sections, issues
    order = context_spec.get('order', [])
    allow_unknown = bool(context_spec.get('allow_unknown', False))
    aliases = schema.get('aliases', {})

    normalized: List[Tuple[str, List[str], int]] = []
    for name, content in sections:
        canonical = aliases.get(name, name)
        if canonical not in order:
            if not allow_unknown:
                issues.append(f'Unknown section "{canonical}" for context "{context}"')
            normalized.append((canonical, content, len(order)))
            continue
        normalized.append((canonical, content, order.index(canonical)))

    normalized.sort(key=lambda item: (item[2],))
    return [(name, content) for name, content, _ in normalized], issues


def _render_sections(
    prefix: List[str],
    sections: List[Tuple[str, List[str]]],
    suffix: List[str],
) -> List[str]:
    """Internal helper for render sections."""
    output: List[str] = []
    prefix = _strip_blank_edges(prefix)
    if prefix:
        output.extend(prefix)

    prev_ends_with_def = _ends_with_def_block(prefix)
    if sections:
        for name, section_lines in sections:
            starts_with_def = _starts_with_def_block(section_lines)
            if output:
                if output[-1].strip() != '':
                    output.append('')
                if prev_ends_with_def:
                    output.append('')
            output.append(DIVIDER_LINE)
            output.append('# {0}'.format(name))
            output.append(DIVIDER_LINE)
            output.append('')
            if starts_with_def:
                output.append('')
            stripped = _strip_blank_edges(section_lines)
            output.extend(stripped)
            prev_ends_with_def = _ends_with_def_block(section_lines)

    suffix = _strip_blank_edges(suffix)
    if suffix:
        if output and output[-1].strip() != '':
            output.append('')
        output.extend(suffix)
    return output


def _normalize_file(path: Path, schema: dict, context: str, apply: bool) -> Tuple[bool, List[str]]:
    """Normalize file."""
    original = path.read_text(encoding='utf-8')
    lines = original.splitlines()
    if DIVIDER_LINE not in original:
        return False, []
    prefix, sections, suffix = _extract_sections(lines)
    if not sections:
        return False, []
    reordered, issues = _reorder_sections(sections, context, schema)
    if issues:
        return False, issues
    normalized_lines = _render_sections(prefix, reordered, suffix)
    normalized = '\n'.join(normalized_lines) + '\n'
    if normalized == original:
        return False, []
    if apply:
        path.write_text(normalized, encoding='utf-8', newline='\n')
    return True, []


def _collect_targets(
    root: Path,
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
) -> List[Path]:
    """Internal helper for collect targets."""
    if not changed_only:
        targets: List[Path] = []
        for name in TARGET_DIRS:
            target = root / name
            if target.exists():
                targets.extend(_iter_py_files(target))
        return targets

    changed = git_changed_files(root, base, head)
    if changed is None:
        raise RuntimeError('Unable to resolve git diff for changed-only run.')
    files: List[Path] = []
    for path in changed:
        if not path.endswith('.py'):
            continue
        full_path = root / path
        if not full_path.exists():
            continue
        parts = full_path.relative_to(root).parts
        if not parts or parts[0] not in TARGET_DIRS:
            continue
        files.append(full_path)
    return files


def _load_schema_safe(path: Path) -> Optional[dict]:
    """Load schema safe."""
    try:
        return _load_schema(path)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(str(exc))
        return None


def _collect_targets_safe(
    root: Path,
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
) -> Optional[List[Path]]:
    """Internal helper for collect targets safe."""
    try:
        return _collect_targets(root, changed_only, base, head)
    except RuntimeError as exc:
        print(str(exc))
        return None


def _process_targets(
    root: Path,
    targets: List[Path],
    schema: dict,
    apply: bool,
) -> Tuple[List[str], Dict[str, List[str]]]:
    """Internal helper for process targets."""
    changes: List[str] = []
    warnings: Dict[str, List[str]] = {}
    for path in targets:
        context = _context_for_path(root, path)
        if context == 'other':
            continue
        changed, issues = _normalize_file(path, schema, context, apply)
        if issues:
            warnings[str(path.relative_to(root))] = issues
            continue
        if changed:
            changes.append(str(path.relative_to(root)))
    return changes, warnings


def _emit_warnings(warnings: Dict[str, List[str]]) -> None:
    """Emit warnings."""
    if not warnings:
        return
    print('Skipped files with layout warnings:')
    for rel, items in warnings.items():
        for item in items:
            print(f'- {rel}: {item}')


def _emit_changes(changes: List[str], apply: bool) -> None:
    """Emit changes."""
    label = 'Applied normalization:' if apply else 'Planned normalization (use --apply to write):'
    print(label)
    for rel in changes:
        print(f'- {rel}')


@app.command()
def run(
    ctx: typer.Context,
    apply: bool = typer.Option(False, '--apply', help='Write changes to disk.'),
    changed_only: bool = typer.Option(
        True,
        '--changed-only/--all',
        help='Normalize only changed files (default) or all target files.',
    ),
    base: Optional[str] = typer.Option(None, '--base', help='Git base ref for diff.'),
    head: Optional[str] = typer.Option(None, '--head', help='Git head ref for diff.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        apply=apply,
        changed_only=changed_only,
        base=base,
        head=head,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    root = repo_root()
    schema = _load_schema_safe(SCHEMA_PATH)
    if schema is None:
        return 1
    targets = _collect_targets_safe(root, args.changed_only, args.base, args.head)
    if targets is None:
        return 1
    if not targets:
        print('No target files found.')
        return 0

    changes, warnings = _process_targets(root, targets, schema, args.apply)
    _emit_warnings(warnings)

    if not changes:
        print('No normalization needed.')
        return 0

    _emit_changes(changes, args.apply)
    return 0


def main() -> int:
    return run_app(app)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
