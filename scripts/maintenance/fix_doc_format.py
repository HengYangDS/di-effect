"""Fix common documentation formatting issues.

Automatically repairs:
- List indentation (normalize to 2 spaces)
- Trailing whitespace
- Multiple blank lines
- Line endings (LF only)

Usage:
    python scripts/maintenance/fix_doc_format.py [--check] [--file FILE]
"""

import pathlib
import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from scripts._shared._bootstrap import configure_pycache_prefix
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

app = typer.Typer(help='Fix common SSOT documentation formatting issues.', add_completion=False)

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))
configure_pycache_prefix(SCRIPT_ROOT)


def fix_list_indentation(content: str) -> tuple[str, int]:
    """Fix list indentation to use 2-space increments.

    Returns:
        Tuple of (fixed_content, num_fixes)
    """
    lines = content.split('\n')
    fixed_lines = []
    fixes = 0

    for line in lines:
        # Match list items with any indentation
        match = re.match(r'^(\s*)([-*+])\s+(.*)$', line)
        if match:
            indent, marker, text = match.groups()
            indent_len = len(indent)

            # Normalize to nearest 2-space multiple
            if indent_len % 2 != 0:
                # Round down to nearest even number
                new_indent = ' ' * (indent_len - 1)
                fixed_lines.append(f'{new_indent}{marker} {text}')
                fixes += 1
            else:
                fixed_lines.append(line)
        else:
            fixed_lines.append(line)

    return '\n'.join(fixed_lines), fixes


def fix_trailing_whitespace(content: str) -> tuple[str, int]:
    """Remove trailing whitespace from all lines.

    Returns:
        Tuple of (fixed_content, num_fixes)
    """
    lines = content.split('\n')
    fixed_lines = []
    fixes = 0

    for line in lines:
        stripped = line.rstrip()
        if stripped != line:
            fixes += 1
        fixed_lines.append(stripped)

    return '\n'.join(fixed_lines), fixes


def fix_multiple_blank_lines(content: str) -> tuple[str, int]:
    """Replace multiple consecutive blank lines with single blank line.

    Returns:
        Tuple of (fixed_content, num_fixes)
    """
    # Replace 3+ blank lines with 2
    original = content
    content = re.sub(r'\n\n\n+', '\n\n', content)

    fixes = original.count('\n\n\n') - content.count('\n\n\n')
    return content, fixes


def fix_line_endings(content: str) -> tuple[str, int]:
    """Ensure LF line endings only.

    Returns:
        Tuple of (fixed_content, num_fixes)
    """
    if '\r\n' in content:
        fixed = content.replace('\r\n', '\n')
        fixes = content.count('\r\n')
        return fixed, fixes
    return content, 0


def fix_file(filepath: pathlib.Path, check_only: bool = False) -> dict:
    """Fix formatting issues in a single file.

    Args:
        filepath: Path to markdown file
        check_only: If True, only check without modifying

    Returns:
        Dictionary with fix counts per type
    """
    try:
        content = filepath.read_text(encoding='utf-8')
        original_content = content

        fixes = {
            'list_indentation': 0,
            'trailing_whitespace': 0,
            'multiple_blank_lines': 0,
            'line_endings': 0,
        }

        # Apply fixes
        content, fixes['line_endings'] = fix_line_endings(content)
        content, fixes['list_indentation'] = fix_list_indentation(content)
        content, fixes['trailing_whitespace'] = fix_trailing_whitespace(content)
        content, fixes['multiple_blank_lines'] = fix_multiple_blank_lines(content)

        total_fixes = sum(fixes.values())

        if total_fixes > 0 and not check_only:
            filepath.write_text(content, encoding='utf-8', newline='\n')

        return fixes

    except Exception as e:
        print(f'Error processing {filepath}: {e}', file=sys.stderr)
        return {}


@app.command()
def run(
    ctx: typer.Context,
    check: bool = typer.Option(False, '--check', help='Check only, do not modify files.'),
    file: Optional[pathlib.Path] = typer.Option(
        None, '--file', help='Fix specific file instead of all SSOT docs.'
    ),
    verbose: bool = typer.Option(False, '--verbose', '-v', help='Verbose output.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Main entry point."""
    args = SimpleNamespace(check=check, file=file, verbose=verbose)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    # Determine which files to process.
    if file:
        files = [file]
    else:
        docs_dir = pathlib.Path('docs/ssot')
        files = sorted(docs_dir.rglob('*.md'))

    total_fixes_by_type = {
        'list_indentation': 0,
        'trailing_whitespace': 0,
        'multiple_blank_lines': 0,
        'line_endings': 0,
    }

    files_fixed = 0

    print(f'{"Checking" if check else "Fixing"} {len(files)} files...\n')

    for filepath in files:
        fixes = fix_file(filepath, check_only=check)

        if not fixes:
            continue

        total_file_fixes = sum(fixes.values())

        if total_file_fixes > 0:
            files_fixed += 1

            if verbose:
                print(f'{filepath.relative_to("docs/ssot")}:')
                for fix_type, count in fixes.items():
                    if count > 0:
                        print(f'  {fix_type}: {count}')

            for fix_type, count in fixes.items():
                total_fixes_by_type[fix_type] += count

    # Summary.
    print('\n' + '=' * 80)
    print('SUMMARY')
    print('=' * 80)
    print(f'Files {"checked" if check else "fixed"}: {files_fixed}')
    print('\nFixes by type:')
    for fix_type, count in sorted(total_fixes_by_type.items()):
        if count > 0:
            print(f'  {fix_type}: {count}')

    total_all = sum(total_fixes_by_type.values())
    print(f'\nTotal fixes: {total_all}')

    if check and total_all > 0:
        print('\n[CHECK MODE] Run without --check to apply fixes')
        return 1
    if total_all > 0:
        print('\n[OK] Formatting fixes applied successfully')
        return 0
    print('\n[OK] No formatting issues found')
    return 0


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
