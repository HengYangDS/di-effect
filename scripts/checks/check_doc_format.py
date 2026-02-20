"""Check documentation formatting issues.

Validates:
- Table formatting and alignment
- Heading structure
- List indentation
- Trailing whitespace
- Chinese/English spacing
"""

# ============================================================================
# Imports
# ============================================================================

import pathlib
import re
import sys

# ============================================================================
# Config
# ============================================================================

MAX_ISSUES_PER_FILE = 10
MAX_FILES = 30

# ============================================================================
# Helpers
# ============================================================================


def check_tables(content: str, filepath: str) -> list[str]:
    """Check table formatting issues."""
    issues = []
    lines = content.split('\n')

    for i, line in enumerate(lines, 1):
        # Check for table separator lines
        if re.match(r'^\|[\s\-:|]+\|$', line) and i > 1:
            # Check column count consistency
            prev_line = lines[i - 2]
            if prev_line.startswith('|') and '---' not in prev_line:
                prev_cols = prev_line.count('|')
                curr_cols = line.count('|')
                if prev_cols != curr_cols:
                    issues.append(f'{filepath}:{i} - Table column mismatch')

    return issues


def check_headings(content: str, filepath: str) -> list[str]:
    """Check heading structure."""
    issues = []
    lines = content.split('\n')
    prev_level = 0

    for i, line in enumerate(lines, 1):
        if line.startswith('#'):
            # Count heading level
            level = len(line) - len(line.lstrip('#'))

            # Check for space after #
            if level > 0 and len(line) > level and line[level] != ' ':
                issues.append(f'{filepath}:{i} - Missing space after # in heading')

            # Check for heading level jumps (skip more than 1 level)
            if prev_level > 0 and level > prev_level + 1:
                issues.append(f'{filepath}:{i} - Heading level jump from {prev_level} to {level}')

            prev_level = level

    return issues


def check_lists(content: str, filepath: str) -> list[str]:
    """Check list formatting."""
    issues = []
    lines = content.split('\n')

    for i, line in enumerate(lines, 1):
        # Check for list items
        if re.match(r'^(\s*)[-*+]\s', line):
            indent = len(re.match(r'^(\s*)', line).group(1))
            # Check if indent is multiple of 2 or 4
            if indent % 2 != 0:
                issues.append(f'{filepath}:{i} - Odd list indentation: {indent} spaces')

    return issues


def check_whitespace(content: str, filepath: str) -> list[str]:
    """Check whitespace issues."""
    issues = []
    lines = content.split('\n')

    for i, line in enumerate(lines, 1):
        # Check for trailing whitespace
        if line.rstrip() != line and not line.endswith('  '):
            # Allow two trailing spaces for markdown line breaks
            issues.append(f'{filepath}:{i} - Trailing whitespace')

        # Check for tabs
        if '\t' in line:
            issues.append(f'{filepath}:{i} - Contains tab character')

    return issues


def check_chinese_english_spacing(content: str, filepath: str) -> list[str]:
    """Check spacing between Chinese and English text."""
    issues = []
    lines = content.split('\n')

    for i, line in enumerate(lines, 1):
        # Skip code blocks and links
        if line.strip().startswith('```') or line.strip().startswith('['):
            continue

        # Check for Chinese followed by English without space
        if re.search(r'[\u4e00-\u9fff][a-zA-Z0-9]', line):
            issues.append(f'{filepath}:{i} - Missing space between Chinese and English')

        # Check for English followed by Chinese without space
        if re.search(r'[a-zA-Z0-9][\u4e00-\u9fff]', line):
            issues.append(f'{filepath}:{i} - Missing space between English and Chinese')

    return issues


# ============================================================================
# Main
# ============================================================================


def main() -> None:
    """Run all format checks."""
    docs_dir = pathlib.Path('docs/ssot')
    all_issues = []

    print('=' * 80)
    print('DOCUMENTATION FORMAT CHECK')
    print('=' * 80)
    print()

    for md_file in sorted(docs_dir.rglob('*.md')):
        try:
            content = md_file.read_text(encoding='utf-8')
            filepath = str(md_file.relative_to(docs_dir))

            # Run all checks
            issues = []
            issues.extend(check_tables(content, filepath))
            issues.extend(check_headings(content, filepath))
            issues.extend(check_lists(content, filepath))
            issues.extend(check_whitespace(content, filepath))
            issues.extend(check_chinese_english_spacing(content, filepath))

            all_issues.extend(issues)

        except Exception as e:
            print(f'Error processing {md_file}: {e}')

    # Report results
    if all_issues:
        # Group by file
        by_file = {}
        for issue in all_issues:
            file = issue.split(':')[0]
            by_file.setdefault(file, []).append(issue)

        print(f'Found {len(all_issues)} formatting issues in {len(by_file)} files:\n')

        for file in sorted(by_file.keys())[:MAX_FILES]:
            print(f'\n{file}:')
            for issue in by_file[file][:MAX_ISSUES_PER_FILE]:
                print(f'  {issue.split(":", 1)[1]}')
            if len(by_file[file]) > MAX_ISSUES_PER_FILE:
                print(f'  ... and {len(by_file[file]) - MAX_ISSUES_PER_FILE} more')

        if len(by_file) > MAX_FILES:
            print(f'\n... and {len(by_file) - MAX_FILES} more files')

        sys.exit(1)
    else:
        print('[OK] All format checks passed!')
        sys.exit(0)


if __name__ == '__main__':
    main()
