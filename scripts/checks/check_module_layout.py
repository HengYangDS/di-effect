"""Fail if module layout rules are violated in key paths."""

# ============================================================================
# Imports
# ============================================================================

import ast
import os
import sys
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

# ============================================================================
# Bootstrap
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

from scripts._shared._bootstrap import configure_pycache_prefix  # noqa: E402

configure_pycache_prefix(SCRIPT_ROOT)

# ============================================================================
# Local Imports
# ============================================================================

from scripts._shared._git_utils import git_changed_files  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402

# ============================================================================
# Configuration
# ============================================================================

DIVIDER_LINE = '# ============================================================================'
DIVIDER_REQUIRED_MIN_LINES_LIBRARY = 120
DIVIDER_REQUIRED_MIN_SECTIONS_LIBRARY = 3
DIVIDER_REQUIRED_MIN_LINES_OTHER = 200
DIVIDER_REQUIRED_MIN_SECTIONS_OTHER = 4
TARGET_DIRS = ('packages', 'tests', 'scripts', 'examples', 'tools')
SCRIPT_BOOTSTRAP_CALLS = {'configure_pycache_prefix'}

# ============================================================================
# File Helpers
# ============================================================================


def _iter_py_files(root: Path) -> Iterable[Path]:
    for path in root.rglob('*.py'):
        if '__pycache__' in path.parts:
            continue
        yield path


# ============================================================================
# AST Helpers
# ============================================================================


def _is_docstring(node: ast.AST) -> bool:
    if not isinstance(node, ast.Expr):
        return False
    value = node.value
    ast_str = getattr(ast, 'Str', None)
    if ast_str is not None and isinstance(value, ast_str):
        return True
    return isinstance(value, ast.Constant) and isinstance(value.value, str)


def _docstring_present(tree: ast.Module) -> bool:
    return ast.get_docstring(tree) is not None


# ============================================================================
# Import Helpers
# ============================================================================


def _import_block_violations(tree: ast.Module, context: str) -> List[str]:  # noqa: C901
    issues: List[str] = []
    if context == 'script':
        allowed_blocks = 3
        import_blocks = 0
        in_import_block = False
        for node in tree.body:
            if _is_docstring(node):
                continue
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                if not in_import_block:
                    import_blocks += 1
                    in_import_block = True
                    if import_blocks > allowed_blocks:
                        issues.append('Import appears after non-import statement')
                continue
            if in_import_block:
                in_import_block = False
        return issues

    saw_non_import = False
    seen_import = False
    for node in tree.body:
        if _is_docstring(node):
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if saw_non_import and seen_import:
                issues.append('Import appears after non-import statement')
            seen_import = True
            continue
        saw_non_import = True
    return issues


def _last_import_line(tree: ast.Module) -> Optional[int]:
    lines = [node.lineno for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom))]
    return max(lines) if lines else None


def _all_assign_line(tree: ast.Module) -> Optional[int]:
    lines: List[int] = []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == '__all__':
                    lines.append(node.lineno)
        elif (
            isinstance(node, (ast.AnnAssign, ast.AugAssign))
            and isinstance(node.target, ast.Name)
            and node.target.id == '__all__'
        ):
            lines.append(node.lineno)
    return min(lines) if lines else None


def _is_all_assign(node: ast.AST) -> bool:
    if isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id == '__all__':
                return True
    elif (
        isinstance(node, (ast.AnnAssign, ast.AugAssign))
        and isinstance(node.target, ast.Name)
        and node.target.id == '__all__'
    ):
        return True
    return False


def _first_public_def_line(tree: ast.Module) -> Optional[int]:
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not (
            node.name.startswith('_')
        ):
            return node.lineno
    return None


# ============================================================================
# Divider Helpers
# ============================================================================


def _divider_status(lines: List[str]) -> bool:
    return any(line.rstrip() == DIVIDER_LINE for line in lines)


def _divider_pair_violations(lines: List[str]) -> List[str]:
    issues: List[str] = []
    idx = 0
    while idx < len(lines):
        if lines[idx].rstrip() != DIVIDER_LINE:
            idx += 1
            continue
        header_idx = idx + 1
        while header_idx < len(lines) and lines[header_idx].strip() == '':
            header_idx += 1
        if header_idx >= len(lines) or not lines[header_idx].startswith('# '):
            issues.append('Section divider must be followed by a section header')
            idx = header_idx
            continue
        trailer_idx = header_idx + 1
        while trailer_idx < len(lines) and lines[trailer_idx].strip() == '':
            trailer_idx += 1
        if trailer_idx >= len(lines) or lines[trailer_idx].rstrip() != DIVIDER_LINE:
            issues.append('Section header must be closed by a divider line')
            idx = trailer_idx
            continue
        idx = trailer_idx + 1
    return issues


def _non_empty_line_count(lines: List[str]) -> int:
    return sum(1 for line in lines if line.strip())


def _divider_required(tree: ast.Module, lines: List[str], context: str) -> bool:  # noqa: C901
    if not any(not _is_docstring(node) for node in tree.body):
        return False

    defs = [
        node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
    ]
    first_def_line = min((node.lineno for node in defs), default=None)
    has_public_defs = any(not node.name.startswith('_') for node in defs)
    has_private_defs = any(node.name.startswith('_') for node in defs)

    has_constants = False
    has_module_state = False
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)) and not _is_all_assign(
            node
        ):
            if first_def_line is None or node.lineno < first_def_line:
                has_constants = True
            elif node.lineno > first_def_line:
                has_module_state = True

    content_sections = 0
    if has_constants:
        content_sections += 1
    if has_public_defs:
        content_sections += 1
    if has_private_defs:
        content_sections += 1
    if has_module_state:
        content_sections += 1

    if context == 'library':
        if content_sections >= DIVIDER_REQUIRED_MIN_SECTIONS_LIBRARY:
            return True
        if _non_empty_line_count(lines) >= DIVIDER_REQUIRED_MIN_LINES_LIBRARY:
            return True
    else:
        if content_sections >= DIVIDER_REQUIRED_MIN_SECTIONS_OTHER:
            return True
        if _non_empty_line_count(lines) >= DIVIDER_REQUIRED_MIN_LINES_OTHER:
            return True
    return False


def _empty_section_violations(lines: List[str]) -> List[str]:  # noqa: C901
    issues: List[str] = []
    idx = 0
    while idx < len(lines):
        if lines[idx].rstrip() != DIVIDER_LINE:
            idx += 1
            continue
        header_idx = idx + 1
        while header_idx < len(lines) and lines[header_idx].strip() == '':
            header_idx += 1
        if header_idx >= len(lines) or not lines[header_idx].startswith('# '):
            idx = header_idx
            continue
        trailer_idx = header_idx + 1
        while trailer_idx < len(lines) and lines[trailer_idx].strip() == '':
            trailer_idx += 1
        if trailer_idx >= len(lines) or lines[trailer_idx].rstrip() != DIVIDER_LINE:
            idx = trailer_idx
            continue
        content_start = trailer_idx + 1
        content_end = content_start
        while content_end < len(lines) and lines[content_end].rstrip() != DIVIDER_LINE:
            content_end += 1
        has_content = False
        for line in lines[content_start:content_end]:
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith('#'):
                continue
            has_content = True
            break
        if not has_content:
            section_name = lines[header_idx].lstrip('#').strip()
            issues.append(f'Empty section "{section_name}" is not allowed')
        idx = content_end
    return issues


def _exports_section_violations(lines: List[str]) -> List[str]:  # noqa: C901
    issues: List[str] = []
    idx = 0
    while idx < len(lines):
        if lines[idx].rstrip() != DIVIDER_LINE:
            idx += 1
            continue
        header_idx = idx + 1
        while header_idx < len(lines) and lines[header_idx].strip() == '':
            header_idx += 1
        if header_idx >= len(lines) or not lines[header_idx].startswith('# '):
            idx = header_idx
            continue
        header_name = lines[header_idx].lstrip('#').strip()
        trailer_idx = header_idx + 1
        while trailer_idx < len(lines) and lines[trailer_idx].strip() == '':
            trailer_idx += 1
        if trailer_idx >= len(lines) or lines[trailer_idx].rstrip() != DIVIDER_LINE:
            idx = trailer_idx
            continue
        content_start = trailer_idx + 1
        content_end = content_start
        while content_end < len(lines) and lines[content_end].rstrip() != DIVIDER_LINE:
            content_end += 1
        if header_name == 'Public API':
            for line in lines[content_start:content_end]:
                if line.lstrip().startswith('__all__'):
                    issues.append('__all__ must be in an "Exports" section, not "Public API"')
                    break
        idx = content_end
    return issues


# ============================================================================
# Layout Checks
# ============================================================================


def _public_private_violations(tree: ast.Module) -> List[str]:
    issues: List[str] = []
    saw_private = False
    saw_public_after_private = False
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            name = node.name
            if name.startswith('_'):
                if not saw_public_after_private:
                    saw_private = True
                continue
            if saw_private:
                saw_public_after_private = True
    if saw_public_after_private:
        issues.append('Public definitions appear after private helpers')
    return issues


def _module_state_violations(tree: ast.Module) -> List[str]:
    issues: List[str] = []
    saw_def = False
    saw_state = False
    for node in tree.body:
        if _is_docstring(node):
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if saw_state:
                issues.append('Module state must be contiguous at end (defs after state)')
                break
            saw_def = True
            continue
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            if saw_def:
                saw_state = True
            continue
    return issues


def _side_effect_violations(tree: ast.Module, context: str) -> List[str]:
    issues: List[str] = []
    for node in tree.body:
        if _is_docstring(node):
            continue
        if (
            context == 'script'
            and isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Call)
            and isinstance(node.value.func, ast.Name)
            and node.value.func.id in SCRIPT_BOOTSTRAP_CALLS
        ):
            continue
        if isinstance(node, ast.Expr):
            issues.append('Import-time expression (side effect) is not allowed')
            break
    return issues


# ============================================================================
# File Checks
# ============================================================================


def _context_for_path(root: Path, path: Path) -> str:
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


def _check_file(root: Path, path: Path) -> Tuple[List[str], List[str]]:
    text = path.read_text(encoding='utf-8')
    lines = text.splitlines()
    has_divider = _divider_status(lines)
    context = _context_for_path(root, path)

    issues: List[str] = []
    warnings: List[str] = []

    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        issues.append(f'Parse error: {exc.msg} (line {exc.lineno})')
        return issues, warnings

    if not _docstring_present(tree):
        issues.append('Missing module docstring')

    issues.extend(_import_block_violations(tree, context))
    issues.extend(_side_effect_violations(tree, context))

    all_line = _all_assign_line(tree)
    if all_line is not None:
        last_import = _last_import_line(tree)
        if last_import is not None and all_line <= last_import:
            issues.append('__all__ must appear after imports')
        first_public = _first_public_def_line(tree)
        if first_public is not None and all_line > first_public:
            issues.append('__all__ must appear before public definitions')

    if context == 'library':
        issues.extend(_public_private_violations(tree))
        issues.extend(_module_state_violations(tree))

    if _divider_required(tree, lines, context) and not has_divider:
        issues.append('Missing section dividers for module structure')
    if has_divider:
        issues.extend(_divider_pair_violations(lines))
        issues.extend(_empty_section_violations(lines))
        issues.extend(_exports_section_violations(lines))

    return issues, warnings


# ============================================================================
# CLI
# ============================================================================


def _parse_args(argv: List[str]) -> Tuple[bool, Optional[str], Optional[str]]:
    changed_only = False
    base: Optional[str] = None
    head: Optional[str] = None
    idx = 0
    while idx < len(argv):
        arg = argv[idx]
        if arg == '--changed-only':
            changed_only = True
        elif arg == '--base' and idx + 1 < len(argv):
            base = argv[idx + 1]
            idx += 1
        elif arg == '--head' and idx + 1 < len(argv):
            head = argv[idx + 1]
            idx += 1
        elif arg.startswith('--base='):
            base = arg.split('=', 1)[1]
        elif arg.startswith('--head='):
            head = arg.split('=', 1)[1]
        idx += 1
    return changed_only, base, head


def main() -> int:  # noqa: C901, PLR0912
    root = repo_root()
    changed_only, base, head = _parse_args(sys.argv[1:])
    full_scan_allowed = os.getenv('DI_EFFECT_MODULE_LAYOUT_FULL', '').strip().lower() in (
        '1',
        'true',
        'yes',
    )
    if not changed_only and not full_scan_allowed:
        changed_only = True
        print('Defaulting to --changed-only (set DI_EFFECT_MODULE_LAYOUT_FULL=1 for full scan).')
    targets = [root / name for name in TARGET_DIRS if (root / name).exists()]

    target_files: Optional[List[Path]] = None
    if changed_only:
        changed = git_changed_files(root, base, head)
        if changed is None:
            print('Unable to resolve git diff; falling back to full scan.')
        else:
            changed_paths = [root / path for path in changed if path.endswith('.py')]
            target_files = [
                path
                for path in changed_paths
                if path.exists()
                and path.relative_to(root).parts[:1]
                and path.relative_to(root).parts[0] in TARGET_DIRS
            ]
            if not target_files:
                print('No changed Python files under target paths.')
                return 0

    offenders: List[Tuple[Path, List[str]]] = []
    warnings: List[Tuple[Path, List[str]]] = []

    if target_files is not None:
        for path in target_files:
            issues, warn = _check_file(root, path)
            if issues:
                offenders.append((path, issues))
            if warn:
                warnings.append((path, warn))
    else:
        for target in targets:
            for path in _iter_py_files(target):
                issues, warn = _check_file(root, path)
                if issues:
                    offenders.append((path, issues))
                if warn:
                    warnings.append((path, warn))

    if warnings:
        print('Module layout warnings:')
        for path, items in warnings:
            rel = path.relative_to(root)
            for item in items:
                print(f'- {rel}: {item}')

    if offenders:
        print('Module layout check failed:')
        for path, items in offenders:
            rel = path.relative_to(root)
            for item in items:
                print(f'- {rel}: {item}')
        return 1

    print('Module layout check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
