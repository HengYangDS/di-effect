"""Validate INI/CFG files for parser-safe syntax."""

# ============================================================================
# Imports
# ============================================================================

import configparser
import sys
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.check_reporting import emit_check_usage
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


def _parse_args(argv: Sequence[str]) -> Tuple[List[str], int]:
    """Parse CLI path arguments."""
    tokens = [item for item in argv if item]
    if any(item in {'-h', '--help'} for item in tokens):
        emit_check_usage(
            'INI syntax',
            usage='python -m scripts.checks.check_ini_syntax [PATH ...]',
            description='Validate INI/CFG syntax for repo files or provided paths.',
        )
        return [], 0
    unsupported = sorted({item for item in tokens if item.startswith('-')})
    if unsupported:
        emit_check_error(
            'INI syntax',
            reason='unsupported option(s): {0}'.format(' '.join(unsupported)),
        )
        return [], 2
    return tokens, 0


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


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run INI/CFG syntax validation."""
    root = repo_root()
    raw_paths, code = _parse_args(argv if argv is not None else sys.argv[1:])
    if code != 0:
        return code
    targets = _resolve_targets(root, raw_paths)
    issues = _collect_issues(targets, root)
    if issues:
        emit_check_failure_report('INI syntax', issues=issues)
        return 1
    emit_check_success('INI syntax')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
