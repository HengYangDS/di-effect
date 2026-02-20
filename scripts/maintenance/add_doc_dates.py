"""Add 'Last Updated' field to documents missing it.

Uses git history to determine last modification date for each file.

Usage:
    python scripts/maintenance/add_doc_dates.py [--check] [--file FILE]
"""

import argparse
import datetime
import pathlib
import re
import subprocess
import sys


def get_git_last_modified(filepath: pathlib.Path) -> str:
    """Get last modification date from git history.

    Returns:
        Date string in YYYY-MM-DD format, or today's date if not in git
    """
    try:
        result = subprocess.run(
            ['git', 'log', '-1', '--format=%ci', '--', str(filepath)],
            capture_output=True,
            text=True,
            check=True
        )

        if result.stdout.strip():
            # Parse git date (format: 2026-02-20 12:34:56 +0800)
            date_str = result.stdout.strip().split()[0]
            return date_str
        else:
            # File not in git yet, use today
            return datetime.date.today().isoformat()

    except (subprocess.CalledProcessError, FileNotFoundError):
        # Git not available or other error, use today
        return datetime.date.today().isoformat()


def has_date_field(content: str) -> bool:
    """Check if document has a date field."""
    # Look for common date field patterns
    patterns = [
        r'^-\s+\*\*Date:\*\*',
        r'^-\s+\*\*Last Updated:\*\*',
        r'^-\s+\*\*Updated:\*\*',
    ]

    for pattern in patterns:
        if re.search(pattern, content, re.MULTILINE):
            return True

    return False


def add_date_field(content: str, date: str) -> str:
    """Add 'Last Updated' field after Status field if present.

    Args:
        content: Original file content
        date: Date string in YYYY-MM-DD format

    Returns:
        Modified content with date field added
    """
    lines = content.split('\n')
    new_lines = []
    date_added = False

    for i, line in enumerate(lines):
        new_lines.append(line)

        # Look for Status field
        if not date_added and re.match(r'^-\s+\*\*Status:\*\*', line):
            # Check if next line is already a date field
            if i + 1 < len(lines):
                next_line = lines[i + 1]
                if not re.match(r'^-\s+\*\*(?:Date|Last Updated|Updated):\*\*', next_line):
                    # Add date field after status
                    new_lines.append(f'- **Last Updated**: {date}')
                    date_added = True

    return '\n'.join(new_lines)


def process_file(filepath: pathlib.Path, check_only: bool = False) -> bool:
    """Process a single file.

    Args:
        filepath: Path to markdown file
        check_only: If True, only check without modifying

    Returns:
        True if file was modified (or would be in check mode), False otherwise
    """
    try:
        content = filepath.read_text(encoding='utf-8')

        if has_date_field(content):
            return False

        # Get last modification date from git
        date = get_git_last_modified(filepath)

        # Add date field
        new_content = add_date_field(content, date)

        if new_content == content:
            # Could not add date (no Status field or other issue)
            return False

        if not check_only:
            filepath.write_text(new_content, encoding='utf-8', newline='\n')

        return True

    except Exception as e:
        print(f'Error processing {filepath}: {e}', file=sys.stderr)
        return False


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='Add date fields to documentation')
    parser.add_argument('--check', action='store_true',
                       help='Check only, do not modify files')
    parser.add_argument('--file', type=str,
                       help='Process specific file instead of all SSOT docs')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Verbose output')

    args = parser.parse_args()

    # Determine which files to process
    if args.file:
        files = [pathlib.Path(args.file)]
    else:
        docs_dir = pathlib.Path('docs/ssot')
        files = sorted(docs_dir.rglob('*.md'))

    print(f'{"Checking" if args.check else "Processing"} {len(files)} files...\n')

    modified_files = []

    for filepath in files:
        if process_file(filepath, check_only=args.check):
            modified_files.append(filepath)

            if args.verbose:
                print(f'  {"Would add" if args.check else "Added"} date to: {filepath.relative_to("docs/ssot")}')

    # Summary
    print('\n' + '=' * 80)
    print('SUMMARY')
    print('=' * 80)
    print(f'Files {"that need dates" if args.check else "updated"}: {len(modified_files)}')

    if args.check and modified_files:
        print(f'\n[CHECK MODE] Run without --check to add date fields')
        sys.exit(1)
    elif modified_files:
        print(f'\n[OK] Date fields added successfully')
        sys.exit(0)
    else:
        print(f'\n[OK] All files already have date fields')
        sys.exit(0)


if __name__ == '__main__':
    main()
