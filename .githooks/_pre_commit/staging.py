"""Private pre-commit scope helpers and bindings."""

# ============================================================================
# Imports
# ============================================================================

from functools import partial
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from _pre_commit.runtime.process.git_scope import _read_index
from _pre_commit.runtime.process.git_scope import _staged_files
from _pre_commit.runtime.process.git_scope import _unstaged_files
from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _PreCommitScopeRuntimeBindings:
    """Bound pre-commit staged-scope helpers for one runtime assembly."""

    staged_files: Callable[[], List[str]]
    unstaged_files: Callable[..., List[str]]
    read_index: Callable[[str], Optional[bytes]]
    check_violations: Callable[[Sequence[str]], Dict[str, List[str]]]


def _build_pre_commit_scope_runtime_bindings(
    *,
    run_command: Callable[..., object],
) -> _PreCommitScopeRuntimeBindings:
    """Return typed pre-commit staged-scope bindings for one runtime assembly."""
    read_index = partial(_read_index, run_command=run_command)
    return _PreCommitScopeRuntimeBindings(
        staged_files=partial(_staged_files, run_command=run_command),
        unstaged_files=partial(_unstaged_files, run_command=run_command),
        read_index=read_index,
        check_violations=partial(_check_violations, read_index=read_index),
    )


def _check_violations(
    staged_paths: Sequence[str],
    *,
    read_index: Callable[[str], Optional[bytes]],
) -> Dict[str, List[str]]:
    """Check staged files for encoding and line-ending violations."""
    violations: Dict[str, List[str]] = {}
    for path in staged_paths:
        data = read_index(path)
        if data is None or b'\0' in data:
            continue
        issues = []
        if data.startswith(b'\xef\xbb\xbf'):
            issues.append('BOM')
        if b'\r' in data:
            issues.append('CRLF/CR')
        try:
            data.decode('utf-8')
        except UnicodeDecodeError:
            issues.append('non-UTF-8')
        if issues:
            violations[path] = issues
    return violations
