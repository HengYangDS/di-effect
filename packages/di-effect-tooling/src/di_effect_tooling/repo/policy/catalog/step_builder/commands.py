"""Private command-building helpers for the policy step builder.

Responsibility: share diff-window, docs-governance, and inline-target command mutations.
Usage: import from sibling private step-builder helpers.
Boundary: command argument mutation only; no step assembly, scope discovery, or execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

import di_effect_tooling.repo.policy.scope.text_targets as policy_text_targets
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.repo.python.target_files import write_scoped_targets_file

# ============================================================================
# Private Helpers
# ============================================================================


def _append_diff_window(
    command: List[str],
    *,
    base: Optional[str],
    head: Optional[str],
) -> None:
    if base:
        command.extend(['--base', base])
    if head:
        command.extend(['--head', head])


def _append_changed_scope(
    command: List[str],
    *,
    base: Optional[str],
    head: Optional[str],
) -> None:
    command.append('--changed-only')
    _append_diff_window(command, base=base, head=head)


def _extend_inline_targets(
    command: List[str],
    targets: List[str],
    *,
    too_long_message: str,
    label: str = '',
    root: Optional[Path] = None,
) -> bool:
    if not targets:
        return False
    if policy_text_targets.should_inline_targets(targets):
        command.extend(targets)
        return True
    if root is not None and label:
        target_file = write_scoped_targets_file(root, label=label, targets=targets)
        command.extend(['--targets-file', target_file.as_posix()])
        emit_line(
            f'{label} targets too long for inline args; '
            f'wrote scoped target file {target_file.as_posix()}.'
        )
        return True
    emit_line(too_long_message)
    return False


def _extend_scoped_targets(
    command: List[str],
    targets: Optional[List[str]],
    *,
    full_scan_required: bool = False,
    too_long_message: str = '',
    label: str = '',
    root: Optional[Path] = None,
) -> bool:
    if full_scan_required:
        return False
    if not targets:
        return False
    if policy_text_targets.should_inline_targets(targets):
        command.extend(targets)
        return True
    if root is None or not label:
        emit_line(
            too_long_message
            or f'{label} targets too long for inline args; using full-scope fallback.'
        )
        return False
    target_file = write_scoped_targets_file(root, label=label, targets=targets)
    command.extend(['--targets-file', target_file.as_posix()])
    emit_line(
        f'{label} targets too long for inline args; '
        f'wrote scoped target file {target_file.as_posix()}.'
    )
    return True
