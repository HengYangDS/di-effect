"""Tests for forbidden remote-branch audit helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.branch_promotion.remote_audit as module
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_list_remote_tracking_refs_raises_with_command_detail(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        module,
        'run_command',
        lambda *_args, **_kwargs: TestNamespace(
            returncode=2,
            stdout='',
            stderr='fatal: packed refs missing',
        ),
    )

    with pytest.raises(
        RuntimeError,
        match='Unable to list remote-tracking refs for refs/remotes/origin: fatal: packed refs missing',
    ):
        module._list_remote_tracking_refs(tmp_path, remote_name='origin')  # noqa: SLF001


def test_audit_forbidden_remote_branches_filters_and_sorts_entries(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        module,
        'run_command',
        lambda *_args, **_kwargs: TestNamespace(
            returncode=0,
            stdout='\n'.join(
                [
                    'refs/remotes/upstream/main abc123',
                    'refs/remotes/origin/integration/demo bbb222',
                    'refs/remotes/origin/task/demo aaa111',
                ]
            )
            + '\n',
            stderr='',
        ),
    )
    monkeypatch.setattr(
        module,
        'collect_push_publication_violations',
        lambda **_kwargs: ('forbidden publication',),
    )

    result = module.audit_forbidden_remote_branches(tmp_path)

    assert result.scanned_remote_names == ('origin', 'upstream')
    assert result.scanned_remote_ref_count == 3
    assert [entry.branch_name for entry in result.entries] == ['integration/demo', 'task/demo']
    assert [entry.branch_role for entry in result.entries] == ['integration', 'task']
