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
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.process.modules import require_module
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.target_batches import batch_python_targets_by_package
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
            target = candidate.as_posix() if not candidate.is_absolute() else full.as_posix()
        else:
            continue
        if target in seen:
            continue
        seen.add(target)
        targets.append(target)
    return targets


def _resolve_default_targets(root: Path) -> List[str]:
    """Resolve default targets from changed package Python files when available."""
    changed = git_changed_files(root, base=None, head=None)
    if changed is None:
        return ['packages']
    raw_args = [
        str(item).replace('\\', '/')
        for item in changed
        if str(item).startswith('packages/') and str(item).endswith(('.py', '.pyi'))
    ]
    targets = _collect_targets(raw_args)
    return targets or ['packages']


def _resolve_targets(raw_args: List[str]) -> List[str]:
    """Resolve targets."""
    if not raw_args:
        return _resolve_default_targets(repo_root())
    return _collect_targets(raw_args)


def _run_pydoclint_targets(root: Path, targets: List[str]) -> int:
    """Run pydoclint once or in stable package batches for changed-file mode."""
    batches = batch_python_targets_by_package(targets) or [targets]
    exit_code = 0
    for batch in batches:
        command = [
            sys.executable,
            '-m',
            'pydoclint.main',
            '--config',
            'pyproject.toml',
            *batch,
        ]
        code = run_labeled_command('Running pydoclint', command, cwd=root)
        if code != 0 and exit_code == 0:
            exit_code = code
    return exit_code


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
    return _run_pydoclint_targets(root, targets)


if __name__ == '__main__':
    raise SystemExit(main())
