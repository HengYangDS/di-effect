"""Fail when legacy OpenSpec artifact or workflow paths appear in governed text files."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.openspec_artifact_defaults import OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

LEGACY_PATH_MARKERS = (
    'artifacts/spec_toolchain_probe.live.json',
    'var/artifacts/specs/spec_toolchain_probe',
    'openspec/changes/active/',
    'openspec/specs/active/',
)

SCAN_GLOBS = (
    'docs/**/*.md',
    'openspec/**/*.md',
    'scripts/**/*.md',
    '.config/ci/**/*.md',
    '.config/ci/**/*.yml',
    '.config/ci/**/*.yaml',
    '.github/workflows/*.yml',
    '.github/workflows/*.yaml',
    '.gitlab-ci.yml',
)

# ============================================================================
# Helpers
# ============================================================================


def _scan_paths(root: Path) -> List[Path]:
    """Return unique scan paths covered by the contract."""
    paths: List[Path] = []
    seen = set()
    for pattern in SCAN_GLOBS:
        for path in root.glob(pattern):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            if rel in seen:
                continue
            seen.add(rel)
            paths.append(path)
    return sorted(paths)


def _collect_issues(root: Path, paths: Iterable[Path]) -> List[str]:
    """Return legacy path issues from files."""
    issues: List[str] = []
    for path in paths:
        try:
            lines = read_text(path, encoding='utf-8-sig', errors='replace').splitlines()
        except OSError:
            continue
        rel = path.relative_to(root).as_posix()
        for idx, line in enumerate(lines, 1):
            for marker in LEGACY_PATH_MARKERS:
                if marker not in line:
                    continue
                if _is_historical_marker(rel, marker):
                    continue
                issues.append("{0}:{1} contains legacy marker '{2}'".format(rel, idx, marker))
    return issues


def _is_historical_marker(rel_path: str, marker: str) -> bool:
    """Return whether one legacy marker is tolerated in a historical archive path."""
    if marker not in ('openspec/changes/active/', 'openspec/specs/active/'):
        return False
    normalized = '/' + str(rel_path or '').strip('/')
    return '/archive/' in normalized


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    issues = _collect_issues(root, _scan_paths(root))
    if issues:
        emit_line('Legacy OpenSpec artifact paths detected:')
        for issue in issues:
            emit_line('- {0}'.format(issue))
        emit_line('Use {0}.<name>.json.'.format(OPENSPEC_TOOLCHAIN_PROBE_REPORT_PREFIX))
        return 1
    emit_line('OpenSpec artifact path contract check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
