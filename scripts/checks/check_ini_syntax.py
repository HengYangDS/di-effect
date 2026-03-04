"""Validate INI/CFG files for parser-safe syntax."""

# ============================================================================
# Imports
# ============================================================================

import argparse
import configparser
from pathlib import Path
from typing import List
from typing import Sequence

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_TARGET_SUFFIXES = ('.ini', '.cfg')

# ============================================================================
# Helpers
# ============================================================================


def _parse_args(argv: Sequence[str]) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(description='Validate INI/CFG syntax.')
    parser.add_argument('paths', nargs='*', help='Optional file paths to validate.')
    return parser.parse_args(list(argv))


def _resolve_targets(root: Path, raw_paths: Sequence[str]) -> List[Path]:
    """Resolve candidate INI/CFG targets."""
    if not raw_paths:
        return iter_repo_paths_by_suffix(root, suffixes=_TARGET_SUFFIXES)

    targets: List[Path] = []
    seen = set()
    for raw in raw_paths:
        path = Path(raw)
        if not path.is_absolute():
            path = root / path
        try:
            resolved = path.resolve()
        except OSError:
            continue
        if not resolved.is_file():
            continue
        if resolved.suffix.lower() not in _TARGET_SUFFIXES:
            continue
        if resolved in seen:
            continue
        seen.add(resolved)
        targets.append(resolved)
    return sorted(targets)


def _validate_ini_file(path: Path) -> str:
    """Return an error message when INI syntax is invalid."""
    parser = configparser.ConfigParser(interpolation=None, strict=True)
    try:
        content = read_text(path, encoding='utf-8-sig')
        parser.read_string(content, source=str(path))
    except configparser.MissingSectionHeaderError:
        # Some tools (for example vale.ini) use a flat key=value config without
        # section headers. Accept these files by validating under a synthetic
        # DEFAULT section.
        try:
            parser.read_string('[DEFAULT]\n' + content, source=str(path))
        except (UnicodeDecodeError, configparser.Error) as exc:
            return str(exc).strip() or exc.__class__.__name__
        return ''
    except (OSError, UnicodeDecodeError, configparser.Error) as exc:
        return str(exc).strip() or exc.__class__.__name__
    return ''


def _collect_issues(targets: Sequence[Path], root: Path) -> List[str]:
    """Collect all INI/CFG syntax issues."""
    issues: List[str] = []
    for path in targets:
        error = _validate_ini_file(path)
        if not error:
            continue
        rel = path.relative_to(root).as_posix()
        issues.append(f'{rel}: {error}')
    return issues


# ============================================================================
# Main
# ============================================================================


def main(argv: Sequence[str] | None = None) -> int:
    """Run INI/CFG syntax validation."""
    root = repo_root()
    args = _parse_args(argv or [])
    targets = _resolve_targets(root, args.paths)
    issues = _collect_issues(targets, root)
    if issues:
        emit_line('INI syntax violations:')
        for issue in issues:
            emit_line(f'- {issue}')
        return 1
    emit_line('INI syntax check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
