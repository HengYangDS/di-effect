"""Run pydoclint with repo defaults.

Responsibility: lint Python docstrings with repo config and baseline.
Usage: python -m scripts.run.run_pydoclint [paths...]
Boundary: only lint Python sources; skip when pydoclint is unavailable.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import List
from typing import Set

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.process.modules import require_module
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Helpers
# ============================================================================


def _collect_targets(raw_args: List[str]) -> List[str]:
    """Collect targets."""
    root = repo_root()
    targets: List[str] = []
    seen: Set[str] = set()
    for raw in raw_args:
        candidate = Path(raw)
        full = candidate if candidate.is_absolute() else root / candidate
        if full.is_dir() or (full.is_file() and candidate.suffix in {'.py', '.pyi'}):
            target = str(candidate) if not candidate.is_absolute() else str(full)
        else:
            continue
        if target in seen:
            continue
        seen.add(target)
        targets.append(target)
    return targets


def _resolve_targets(raw_args: List[str]) -> List[str]:
    """Resolve targets."""
    if not raw_args:
        return ['packages']
    return _collect_targets(raw_args)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    if not require_module(
        'pydoclint',
        install_hint='pydoclint not installed; install dev requirements to enable',
    ):
        return 1
    root = repo_root()
    targets = _resolve_targets(sys.argv[1:])
    if not targets:
        emit_line('No Python files to lint.')
        return 0
    command = [
        sys.executable,
        '-m',
        'pydoclint.main',
        '--config',
        'pyproject.toml',
        *targets,
    ]
    return run_labeled_command('Running pydoclint', command, cwd=root)


if __name__ == '__main__':
    raise SystemExit(main())
