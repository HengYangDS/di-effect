"""Collect CLI inventory for docs and smoke checks."""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
import subprocess
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Sequence

from di_effect_stdlib.io.text import read_text

from ._script_utils import CLI_PACKAGE
from ._script_utils import package_module_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CliEntry',
    'build_cli_inventory',
    'iter_cli_scripts',
]

# ============================================================================
# Config
# ============================================================================

CLI_APP_RE = re.compile(r'\btyper\.Typer\b')

# ============================================================================
# Public API
# ============================================================================


class CliEntry(object):
    __slots__ = ('command', 'purpose', 'source')

    def __init__(self, command: str, purpose: str, source: str) -> None:
        self.command = command
        self.purpose = purpose
        self.source = source


def iter_cli_scripts(root: Path) -> Iterable[Path]:
    candidates = _git_ls_files(root, ['scripts', 'tools'])
    for path in candidates:
        rel = path.relative_to(root)
        if rel.parts and rel.parts[0] == 'scripts' and rel.parts[1] == '_shared':
            continue
        if _is_cli_script(path):
            yield path


def build_cli_inventory(root: Path) -> List[CliEntry]:
    entries: List[CliEntry] = []
    for path in iter_cli_scripts(root):
        rel = path.relative_to(root).as_posix()
        purpose = _module_docstring(path)
        module = path.relative_to(root).with_suffix('').as_posix().replace('/', '.')
        command = f'python -m {module}'
        entries.append(CliEntry(command=command, purpose=purpose, source=rel))

    doctor_path = package_module_path(CLI_PACKAGE, root) / 'doctor.py'
    if doctor_path.exists():
        purpose = _module_docstring(doctor_path)
        entries.append(
            CliEntry(command='di-effect doctor', purpose=purpose, source='di_effect_cli.doctor')
        )
        entries.append(
            CliEntry(
                command='di-effect init',
                purpose='Scaffold CLI config, plugins, and completions.',
                source='di_effect_cli.doctor',
            )
        )

    entries.sort(key=lambda item: item.command)
    return entries


# ============================================================================
# Helpers
# ============================================================================


def _git_ls_files_output(root: Path, args: Sequence[str], pathspecs: Sequence[str]) -> List[str]:
    """Return git ls files output."""
    result = subprocess.run(
        ['git', 'ls-files', *args, '--', *pathspecs],
        cwd=str(root),
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
    )
    if result.returncode != 0:
        return []
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def _git_ls_files(root: Path, pathspecs: Sequence[str]) -> List[Path]:
    """Return git ls files."""
    tracked = _git_ls_files_output(root, (), pathspecs)
    untracked = _git_ls_files_output(root, ('--others', '--exclude-standard'), pathspecs)
    seen = set()
    files: List[Path] = []
    for entry in tracked + untracked:
        if entry in seen or not entry.endswith('.py'):
            continue
        seen.add(entry)
        files.append(root / entry)
    return files


def _is_cli_script(path: Path) -> bool:
    """Return whether cli script."""
    try:
        text = read_text(path, encoding='utf-8-sig')
    except OSError:
        return False
    return CLI_APP_RE.search(text) is not None


def _first_sentence(text: str) -> str:
    """Return first sentence."""
    text = text.strip()
    if not text:
        return ''
    for end in ('.', '!', '?'):
        idx = text.find(end)
        if idx != -1:
            return text[: idx + 1]
    return text


def _module_docstring(path: Path) -> str:
    """Return module docstring."""
    try:
        text = read_text(path, encoding='utf-8-sig')
    except OSError:
        return ''
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return ''
    doc = ast.get_docstring(tree) or ''
    return _first_sentence(doc)
