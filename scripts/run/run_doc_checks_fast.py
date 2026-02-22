"""Run fast doc checks on changed Markdown files."""

# ============================================================================
# Imports
# ============================================================================

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from scripts._shared._git_utils import git_changed_files
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

EXCLUDE_DIRS = {
    '.git',
    '.venv',
    'venv',
    'var',
    'node_modules',
    'dist',
    'build',
    '.tox',
}

DOCS_DIR = 'docs'
SSOT_DIR = 'ssot'

# ============================================================================
# Helpers
# ============================================================================


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description='Run fast doc checks on changed Markdown files.',
    )
    parser.add_argument(
        'paths',
        nargs='*',
        help='Markdown files or directories to scan (defaults to git diff).',
    )
    parser.add_argument(
        '--base',
        default=None,
        help='Git base ref for diff when no paths are provided.',
    )
    parser.add_argument(
        '--head',
        default=None,
        help='Git head ref for diff when no paths are provided.',
    )
    parser.add_argument(
        '--doc-jobs',
        type=int,
        default=None,
        help='Override doc link check parallelism.',
    )
    parser.add_argument(
        '--mermaid-jobs',
        type=int,
        default=None,
        help='Override Mermaid render parallelism.',
    )
    parser.add_argument(
        '--mermaid-cache',
        dest='mermaid_cache',
        action='store_true',
        help='Enable Mermaid render cache.',
    )
    parser.add_argument(
        '--no-mermaid-cache',
        dest='mermaid_cache',
        action='store_false',
        help='Disable Mermaid render cache.',
    )
    parser.add_argument(
        '--mermaid-config',
        default=None,
        help='Mermaid CLI config file path override.',
    )
    parser.set_defaults(mermaid_cache=None)
    return parser


def _is_excluded(path: Path) -> bool:
    return any(part in EXCLUDE_DIRS for part in path.parts)


def _normalize_path(path: Path, root: Path) -> Path:
    if path.is_absolute():
        return path
    return (root / path).resolve()


def _expand_paths(paths: Iterable[Path], root: Path) -> List[Path]:
    expanded: List[Path] = []
    seen: Set[Path] = set()
    for raw in paths:
        path = _normalize_path(raw, root)
        if path.is_dir():
            for md_path in path.rglob('*.md'):
                if _is_excluded(md_path):
                    continue
                if md_path in seen:
                    continue
                seen.add(md_path)
                expanded.append(md_path)
            continue
        if path.is_file() and path.suffix.lower() == '.md':
            if _is_excluded(path):
                continue
            if path not in seen:
                seen.add(path)
                expanded.append(path)
    return sorted(expanded)


def _collect_changed_markdown(
    root: Path,
    *,
    base: Optional[str],
    head: Optional[str],
) -> Optional[List[Path]]:
    changed = git_changed_files(root, base, head)
    if changed is None:
        return None
    files: List[Path] = []
    seen = set()
    for rel in changed:
        if not rel.lower().endswith('.md'):
            continue
        path = (root / rel).resolve()
        if not path.is_file() or _is_excluded(path):
            continue
        if path in seen:
            continue
        seen.add(path)
        files.append(path)
    return sorted(files)


def _partition_docs(root: Path, paths: Sequence[Path]) -> Tuple[List[Path], List[Path]]:
    docs_root = root / DOCS_DIR
    docs: List[Path] = []
    ssot: List[Path] = []
    for path in paths:
        try:
            rel = path.relative_to(docs_root)
        except ValueError:
            continue
        docs.append(path)
        if rel.parts and rel.parts[0] == SSOT_DIR:
            ssot.append(path)
    return docs, ssot


def _rel_paths(root: Path, paths: Sequence[Path]) -> List[str]:
    return [path.relative_to(root).as_posix() for path in paths]


def _run_command(label: str, command: List[str], *, root: Path) -> int:
    print(f'{label}...')
    result = subprocess.run(command, cwd=str(root), check=False)
    if result.returncode != 0:
        print(f'Failed: {label}')
    return result.returncode


def _resolve_markdown_paths(args: argparse.Namespace, root: Path) -> Optional[List[Path]]:
    raw_paths = [Path(item) for item in args.paths]
    if raw_paths:
        return _expand_paths(raw_paths, root)
    return _collect_changed_markdown(root, base=args.base, head=args.head)


def _build_commands(
    args: argparse.Namespace,
    root: Path,
    *,
    md_paths: Sequence[Path],
    docs_paths: Sequence[Path],
    ssot_paths: Sequence[Path],
) -> List[Tuple[str, List[str]]]:
    rel_all = _rel_paths(root, md_paths)
    rel_docs = _rel_paths(root, docs_paths) if docs_paths else []
    rel_ssot = _rel_paths(root, ssot_paths) if ssot_paths else []
    commands: List[Tuple[str, List[str]]] = []

    mdformat_command = [sys.executable, '-m', 'scripts.run.run_markdown_format', '--check']
    if rel_ssot:
        mdformat_command.append('--include-ssot')
    mdformat_command.extend(rel_all)
    commands.append(('Markdown format (mdformat)', mdformat_command))

    markdownlint_command = [
        sys.executable,
        '-m',
        'scripts.checks.check_markdown_lint',
        *rel_all,
    ]
    commands.append(('Markdown lint', markdownlint_command))

    if rel_docs:
        doc_links_command = [sys.executable, '-m', 'scripts.lint.check_doc_links']
        if args.doc_jobs is not None:
            doc_links_command.extend(['--jobs', str(args.doc_jobs)])
        doc_links_command.extend(rel_docs)
        commands.append(('Doc links', doc_links_command))

        mermaid_command = [
            sys.executable,
            '-m',
            'scripts.run.run_mermaid_render',
            '--root',
            DOCS_DIR,
        ]
        if args.mermaid_jobs is not None:
            mermaid_command.extend(['--jobs', str(args.mermaid_jobs)])
        if args.mermaid_cache is not None:
            mermaid_command.append('--cache' if args.mermaid_cache else '--no-cache')
        if args.mermaid_config:
            mermaid_command.extend(['--mermaid-config', args.mermaid_config])
        mermaid_command.extend(rel_docs)
        commands.append(('Mermaid render', mermaid_command))

    if rel_ssot:
        doc_format_command = [
            sys.executable,
            '-m',
            'scripts.checks.check_doc_format',
            '--warn-only',
            *rel_ssot,
        ]
        commands.append(('SSOT doc format (warn-only)', doc_format_command))

        doc_size_command = [
            sys.executable,
            '-m',
            'scripts.checks.check_doc_size',
            '--warn-only',
            *rel_ssot,
        ]
        commands.append(('SSOT doc size (warn-only)', doc_size_command))

    return commands


def _run_commands(commands: Sequence[Tuple[str, List[str]]], *, root: Path) -> int:
    for label, command in commands:
        exit_code = _run_command(label, command, root=root)
        if exit_code != 0:
            return exit_code
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    args = _build_parser().parse_args()
    root = repo_root()
    md_paths = _resolve_markdown_paths(args, root)
    if md_paths is None:
        print('Unable to resolve git diff; run scripts.run.run_doc_checks for full scan.')
        return 1

    if not md_paths:
        print('No markdown files to check.')
        return 0

    docs_paths, ssot_paths = _partition_docs(root, md_paths)
    commands = _build_commands(
        args,
        root,
        md_paths=md_paths,
        docs_paths=docs_paths,
        ssot_paths=ssot_paths,
    )
    exit_code = _run_commands(commands, root=root)
    if exit_code != 0:
        return exit_code

    print('Fast doc checks completed successfully.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
