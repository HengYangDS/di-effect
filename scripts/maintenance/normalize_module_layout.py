"""Normalize module layout section ordering, divider spacing, and private docstring notes."""

# ============================================================================
# Imports
# ============================================================================

import ast
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.layout import EXAMPLES_DIRNAME
from di_effect_tooling.repo.layout import PACKAGES_DIRNAME
from di_effect_tooling.repo.layout import SCRIPTS_DIRNAME
from di_effect_tooling.repo.layout import TESTS_DIRNAME
from di_effect_tooling.repo.layout import TOOLS_DIRNAME
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

DIVIDER_LINE = '# ============================================================================'
SCHEMA_PATH = SCRIPT_ROOT / 'rules' / 'lint' / 'module_layout.schema.json'
TARGET_DIRS = (
    PACKAGES_DIRNAME,
    TESTS_DIRNAME,
    SCRIPTS_DIRNAME,
    EXAMPLES_DIRNAME,
    TOOLS_DIRNAME,
)
PRIVATE_DOCSTRING_REASON_LABELS = ('Notes:', 'Raises:')

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Normalize module layout sections.', add_completion=False)

# Helpers


@app.command()
def run(
    ctx: typer.Context,
    apply: bool = typer.Option(False, '--apply', help='Write changes to disk.'),
    fix_private_notes: bool = typer.Option(
        True,
        '--fix-private-notes/--no-fix-private-notes',
        help='Add Notes: Private helper. to multi-line private docstrings missing Notes/Raises.',
    ),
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
    """Run the command."""
    args = SimpleNamespace(
        apply=apply,
        fix_private_notes=fix_private_notes,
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
        emit_line('No target files found.')
        return 0

    changes, warnings = _process_targets(root, targets, schema, args.apply, args.fix_private_notes)
    _emit_warnings(warnings)

    if not changes:
        emit_line('No normalization needed.')
        return 0

    _emit_changes(changes, args.apply)
    return 0


# ============================================================================
# Helpers
# ============================================================================


def _load_schema(path: Path) -> dict:
    """Load schema."""
    if not path.exists():
        message = f'Module layout schema not found: {path}'
        raise FileNotFoundError(message)
    data = json.loads(read_text(path, encoding='utf-8'))
    if not isinstance(data, dict):
        raise TypeError('Module layout schema must be a JSON object.')
    return data


def _context_for_path(root: Path, path: Path) -> str:
    """Return context for path."""
    rel = path.relative_to(root)
    if not rel.parts:
        return 'other'
    head = rel.parts[0]
    if head == PACKAGES_DIRNAME:
        return 'library'
    if head in (SCRIPTS_DIRNAME, TOOLS_DIRNAME):
        return 'script'
    if head == EXAMPLES_DIRNAME:
        return 'example'
    if head == TESTS_DIRNAME:
        return 'test'
    return 'other'


def _iter_py_files(root: Path) -> Iterable[Path]:
    """Return iter py files."""
    return iter_repo_paths_by_suffix(root, suffixes=['.py'])


def _strip_blank_edges(lines: List[str]) -> List[str]:
    """Return strip blank edges."""
    start = 0
    end = len(lines)
    while start < end and lines[start].strip() == '':
        start += 1
    while end > start and lines[end - 1].strip() == '':
        end -= 1
    return lines[start:end]


def _is_comment(line: str) -> bool:
    """Return whether line is a comment."""
    stripped = line.strip()
    return bool(stripped) and stripped.startswith('#')


def _first_content_line(lines: List[str]) -> Optional[str]:
    """Return first nonblank, non-comment line."""
    for line in lines:
        stripped = line.strip()
        if not stripped or _is_comment(line):
            continue
        return line
    return None


def _last_top_level_content_line(lines: List[str]) -> Optional[str]:
    """Return last top level non-comment line."""
    for line in reversed(lines):
        stripped = line.strip()
        if not stripped or _is_comment(line):
            continue
        if line == line.lstrip():
            if stripped.startswith((')', ']', '}')):
                continue
            return line
    return None


def _is_top_level_def(line: str) -> bool:
    """Return whether top level def."""
    stripped = line.lstrip()
    if stripped.startswith('@'):
        return line == stripped
    return line == stripped and stripped.startswith(('def ', 'class '))


def _starts_with_def_block(lines: List[str]) -> bool:
    """Return starts with def block."""
    first = _first_content_line(lines)
    if not first:
        return False
    return _is_top_level_def(first)


def _ends_with_def_block(lines: List[str]) -> bool:
    """Return ends with def block."""
    last_top = _last_top_level_content_line(lines)
    if not last_top:
        return False
    stripped = last_top.lstrip()
    return stripped.startswith(('def ', 'class '))


def _has_real_content(lines: List[str]) -> bool:
    """Return whether section has real content."""
    for line in lines:
        stripped = line.strip()
        if not stripped or _is_comment(line):
            continue
        return True
    return False


def _collapse_blank_runs(lines: List[str], max_blank: int = 2) -> List[str]:
    """Collapse top-level blank runs."""
    output: List[str] = []
    blank_run = 0
    last_indent = 0
    for line in lines:
        if line.strip() == '':
            if last_indent == 0:
                blank_run += 1
                if blank_run <= max_blank:
                    output.append('')
                continue
            output.append(line)
            continue
        blank_run = 0
        last_indent = len(line) - len(line.lstrip())
        output.append(line)
    return output


def _remove_decorator_gaps(lines: List[str]) -> List[str]:
    """Remove blank lines between decorators and their defs."""
    output: List[str] = []
    idx = 0
    while idx < len(lines):
        line = lines[idx]
        output.append(line)
        if _is_top_level_def(line) and line.lstrip().startswith('@'):
            lookahead = idx + 1
            while lookahead < len(lines) and lines[lookahead].strip() == '':
                lookahead += 1
            if lookahead < len(lines) and _is_top_level_def(lines[lookahead]):
                idx = lookahead
                continue
        idx += 1
    return output


def _normalize_section_lines(lines: List[str]) -> List[str]:
    """Normalize section content spacing."""
    lines = _strip_blank_edges(lines)
    if not lines:
        return []
    lines = _collapse_blank_runs(lines)
    lines = _remove_decorator_gaps(lines)
    return _strip_blank_edges(lines)


def _private_docstring_note_inserts(
    tree: ast.Module,
    lines: List[str],
    context: str,
) -> List[Tuple[int, List[str]]]:
    """Return inserts for private docstring notes."""
    if context in ('test', 'other'):
        return []
    inserts: List[Tuple[int, List[str]]] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        name = node.name
        if not name.startswith('_') or (name.startswith('__') and name.endswith('__')):
            continue
        docstring = ast.get_docstring(node)
        if not docstring:
            continue
        doc_lines = [line.strip() for line in docstring.splitlines() if line.strip()]
        if len(doc_lines) <= 1:
            continue
        if any(
            line.startswith(label)
            for line in doc_lines
            for label in PRIVATE_DOCSTRING_REASON_LABELS
        ):
            continue
        doc_node = node.body[0] if node.body else None
        if not isinstance(doc_node, ast.Expr):
            continue
        start = getattr(doc_node, 'lineno', None)
        end = getattr(doc_node, 'end_lineno', None)
        if start is None or end is None:
            continue
        insert_at = end - 1
        if insert_at <= 0 or insert_at > len(lines):
            continue
        indent = ' ' * getattr(doc_node, 'col_offset', 4)
        insert_lines: List[str] = []
        if lines[insert_at - 1].strip():
            insert_lines.append('')
        insert_lines.extend(
            [
                f'{indent}Notes:',
                f'{indent}    Private helper.',
            ]
        )
        inserts.append((insert_at, insert_lines))
    return inserts


def _add_private_docstring_notes(text: str, context: str) -> Tuple[str, bool]:
    """Add Notes section to multi-line private docstrings."""
    if context in ('test', 'other'):
        return text, False
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return text, False
    lines = text.splitlines()
    inserts = _private_docstring_note_inserts(tree, lines, context)
    if not inserts:
        return text, False
    for insert_at, insert_lines in sorted(inserts, key=lambda item: item[0], reverse=True):
        lines[insert_at:insert_at] = insert_lines
    return '\n'.join(lines) + '\n', True


def _extract_sections(lines: List[str]) -> Tuple[List[str], List[Tuple[str, List[str]]], List[str]]:
    """Return extract sections."""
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
    """Return reorder sections."""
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
    """Render sections."""
    output: List[str] = []
    prefix = _strip_blank_edges(prefix)
    if prefix:
        output.extend(prefix)

    prev_ends_with_def = _ends_with_def_block(prefix)
    if sections:
        for name, section_lines in sections:
            normalized_lines = _normalize_section_lines(section_lines)
            if not _has_real_content(normalized_lines):
                continue
            starts_with_def = _starts_with_def_block(normalized_lines)
            if output:
                while output and output[-1].strip() == '':
                    output.pop()
                required = 2 if prev_ends_with_def else 1
                output.extend([''] * required)
            output.append(DIVIDER_LINE)
            output.append('# {0}'.format(name))
            output.append(DIVIDER_LINE)
            output.extend([''] * (2 if starts_with_def else 1))
            output.extend(normalized_lines)
            prev_ends_with_def = _ends_with_def_block(normalized_lines)

    suffix = _strip_blank_edges(suffix)
    if suffix:
        if output and output[-1].strip() != '':
            output.append('')
        output.extend(suffix)
    return output


def _normalize_file(
    path: Path,
    schema: dict,
    context: str,
    apply: bool,
    fix_private_notes: bool,
) -> Tuple[bool, List[str]]:
    """Normalize file."""
    original = read_text(path, encoding='utf-8')
    normalized = original
    issues: List[str] = []
    changed = False

    if DIVIDER_LINE in original:
        lines = original.splitlines()
        prefix, sections, suffix = _extract_sections(lines)
        if sections:
            reordered, issues = _reorder_sections(sections, context, schema)
            if issues:
                return False, issues
            normalized_lines = _render_sections(prefix, reordered, suffix)
            normalized = '\n'.join(normalized_lines) + '\n'
            changed = normalized != original

    if fix_private_notes:
        normalized, notes_changed = _add_private_docstring_notes(normalized, context)
        changed = changed or notes_changed

    if not changed:
        return False, []
    if apply:
        write_text(path, normalized, encoding='utf-8', newline='\n')
    return True, []


def _collect_targets(
    root: Path,
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
) -> List[Path]:
    """Return collect targets."""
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
        emit_line(str(exc))
        return None


def _collect_targets_safe(
    root: Path,
    changed_only: bool,
    base: Optional[str],
    head: Optional[str],
) -> Optional[List[Path]]:
    """Return collect targets safe."""
    try:
        return _collect_targets(root, changed_only, base, head)
    except RuntimeError as exc:
        emit_line(str(exc))
        return None


def _process_targets(
    root: Path,
    targets: List[Path],
    schema: dict,
    apply: bool,
    fix_private_notes: bool,
) -> Tuple[List[str], Dict[str, List[str]]]:
    """Return process targets."""
    changes: List[str] = []
    warnings: Dict[str, List[str]] = {}
    for path in targets:
        context = _context_for_path(root, path)
        if context == 'other':
            continue
        changed, issues = _normalize_file(path, schema, context, apply, fix_private_notes)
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
    emit_line('Skipped files with layout warnings:')
    for rel, items in warnings.items():
        for item in items:
            emit_line(f'- {rel}: {item}')


def _emit_changes(changes: List[str], apply: bool) -> None:
    """Emit changes."""
    label = 'Applied normalization:' if apply else 'Planned normalization (use --apply to write):'
    emit_line(label)
    for rel in changes:
        emit_line(f'- {rel}')


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
