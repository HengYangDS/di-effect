"""Tests for di_effect_tooling.repo.policy.checks.cli.governance.language.identifier_review."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path

import pytest

import di_effect_tooling.cli.reporting.checks.rendering as rendering_module
import di_effect_tooling.cli.reporting.checks.report as reporting_module
import di_effect_tooling.repo.policy.checks.cli.governance.language.identifier_review as module
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from tests._namespace import TestNamespace
from tests._policy_check_cli_reporting_support import capture_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _patch_review_scope(
    monkeypatch: pytest.MonkeyPatch,
    *,
    module_tokens: object = (),
    module_max_name_length_roots: object = None,
    module_max_name_length: object = 0,
    structured_key_exact_keys: object = (),
    structured_key_suffixes: object = (),
    symbol_tokens: object = (),
    symbol_max_name_length: object = 0,
    module_entries: object = (),
    structured_key_entries: object = (),
    symbol_entries: object = (),
    scan_roots: object = ('packages',),
    module_scan_roots: object = None,
    structured_key_exact_scan_roots: object = None,
    structured_key_scan_roots: object = None,
    symbol_scan_roots: object = None,
) -> None:
    active_module_scan_roots = module_scan_roots if module_scan_roots is not None else scan_roots
    active_module_max_name_length_roots = (
        module_max_name_length_roots
        if module_max_name_length_roots is not None
        else active_module_scan_roots
    )
    active_structured_key_exact_scan_roots = (
        structured_key_exact_scan_roots if structured_key_exact_scan_roots is not None else ()
    )
    active_structured_key_scan_roots = (
        structured_key_scan_roots if structured_key_scan_roots is not None else scan_roots
    )
    active_symbol_scan_roots = symbol_scan_roots if symbol_scan_roots is not None else scan_roots
    review_policy = module.SemanticIdentifierReviewPolicy(
        scan_python_roots=scan_roots,
        module_scan_python_roots=active_module_scan_roots,
        structured_key_exact_scan_python_roots=active_structured_key_exact_scan_roots,
        structured_key_scan_python_roots=active_structured_key_scan_roots,
        symbol_scan_python_roots=active_symbol_scan_roots,
        skip_prefixes=(),
        skip_segments=(),
        module_tokens=module_tokens,
        module_max_name_length_python_roots=active_module_max_name_length_roots,
        module_max_name_length=module_max_name_length,
        structured_key_exact_keys=structured_key_exact_keys,
        structured_key_suffixes=structured_key_suffixes,
        symbol_tokens=symbol_tokens,
        symbol_max_name_length=symbol_max_name_length,
        module_entries=module_entries,
        structured_key_entries=structured_key_entries,
        symbol_entries=symbol_entries,
    )
    monkeypatch.setattr(
        module.review_policy,
        'load_semantic_identifier_review_policy',
        lambda: review_policy,
    )


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_unreviewed_module_candidate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / 'packages' / 'pkg' / 'helpers.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('"""module bucket"""\n', encoding='utf-8')
    _patch_review_scope(monkeypatch, module_tokens=('helpers',))

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('packages/pkg/helpers.py',),
        full_scan=False,
    )

    assert issues == ['packages/pkg/helpers.py: unreviewed module naming bucket token(s): helpers']


def test_collect_issues_flags_unreviewed_symbol_candidate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / 'packages' / 'pkg' / 'runtime.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('def current_subject():\n    return None\n', encoding='utf-8')
    _patch_review_scope(monkeypatch, symbol_tokens=('current',))

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('packages/pkg/runtime.py',),
        full_scan=False,
    )

    assert issues == [
        'packages/pkg/runtime.py:1:current_subject: unreviewed symbol review token(s): current'
    ]


def test_collect_issues_flags_unreviewed_overlong_module_candidate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / 'packages' / 'pkg' / 'overlong_module_projection_surface.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('"""specific module"""\n', encoding='utf-8')
    _patch_review_scope(monkeypatch, module_max_name_length=30)

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('packages/pkg/overlong_module_projection_surface.py',),
        full_scan=False,
    )

    assert issues == [
        'packages/pkg/overlong_module_projection_surface.py: unreviewed overlong module name: '
        'length 34 >= 30'
    ]


def test_collect_issues_flags_unreviewed_overlong_symbol_candidate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / 'packages' / 'pkg' / 'runtime.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        'def build_subject_projection_for_primary_orchestration_cycle_fields():\n    return None\n',
        encoding='utf-8',
    )
    _patch_review_scope(monkeypatch, symbol_max_name_length=60)

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('packages/pkg/runtime.py',),
        full_scan=False,
    )

    assert issues == [
        'packages/pkg/runtime.py:1:'
        'build_subject_projection_for_primary_orchestration_cycle_fields: '
        'unreviewed overlong symbol name: length 63 >= 60'
    ]


def test_collect_issues_scans_test_module_names_without_symbol_review(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / 'tests' / 'test_current_helpers.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('def current_subject():\n    return None\n', encoding='utf-8')
    _patch_review_scope(
        monkeypatch,
        module_tokens=('helpers',),
        symbol_tokens=('current',),
        module_scan_roots=('tests',),
        symbol_scan_roots=('packages',),
    )

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('tests/test_current_helpers.py',),
        full_scan=False,
    )

    assert issues == [
        'tests/test_current_helpers.py: unreviewed module naming bucket token(s): helpers'
    ]


def test_collect_issues_skips_test_module_length_when_length_roots_exclude_tests(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / 'tests' / 'test_descriptive_behavior_projection_surface.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('def current_subject():\n    return None\n', encoding='utf-8')
    _patch_review_scope(
        monkeypatch,
        module_max_name_length=30,
        module_scan_roots=('tests',),
        module_max_name_length_roots=('packages',),
    )

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('tests/test_descriptive_behavior_projection_surface.py',),
        full_scan=False,
    )

    assert issues == []


def test_collect_issues_flags_stale_module_review_entry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / 'packages' / 'pkg' / 'subject.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('"""specific module"""\n', encoding='utf-8')
    _patch_review_scope(
        monkeypatch,
        module_tokens=('helpers',),
        module_entries=(
            module.SemanticIdentifierModuleReview(
                path='packages/pkg/subject.py',
                decision='rename_planned',
                reason='rename pending',
                candidate='subject_core.py',
            ),
        ),
    )

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('packages/pkg/subject.py',),
        full_scan=True,
    )

    assert issues == [
        'packages/pkg/subject.py: stale module review entry no longer matches review triggers'
    ]


def test_main_returns_zero_on_help_without_running_review(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: None,
    )
    monkeypatch.setattr(module, '_run', lambda args: (_ for _ in ()).throw(AssertionError))

    assert module.main(['--help']) == 0


def test_collect_issues_flags_stale_symbol_review_entry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / 'packages' / 'pkg' / 'runtime.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('def subject():\n    return None\n', encoding='utf-8')
    _patch_review_scope(
        monkeypatch,
        symbol_tokens=('current',),
        symbol_entries=(
            module.SemanticIdentifierSymbolReview(
                path='packages/pkg/runtime.py',
                symbol='current_subject',
                decision='retain',
                reason='runtime selector',
            ),
        ),
    )

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('packages/pkg/runtime.py',),
        full_scan=True,
    )

    assert issues == [
        'packages/pkg/runtime.py:current_subject: stale symbol review entry no longer matches review triggers or symbol disappeared'
    ]


def test_collect_issues_flags_unreviewed_structured_key_candidate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / 'packages' / 'pkg' / 'runtime.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("payload = {'merge_owner': 'task-1'}\n", encoding='utf-8')
    _patch_review_scope(monkeypatch, structured_key_suffixes=('_owner',))

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('packages/pkg/runtime.py',),
        full_scan=False,
    )

    assert issues == [
        'packages/pkg/runtime.py:1:merge_owner: unreviewed structured key suffix(es): _owner'
    ]


def test_collect_issues_flags_unreviewed_structured_key_exact_candidate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / 'packages' / 'pkg' / 'runtime.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("payload = {'owner': 'agent-1'}\n", encoding='utf-8')
    _patch_review_scope(
        monkeypatch,
        structured_key_exact_keys=('owner',),
        structured_key_exact_scan_roots=('packages',),
    )

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('packages/pkg/runtime.py',),
        full_scan=False,
    )

    assert issues == [
        'packages/pkg/runtime.py:1:owner: unreviewed structured key exact key(s): owner'
    ]


def test_collect_issues_flags_unreviewed_structured_key_exact_candidate_from_mapping_get(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / 'packages' / 'pkg' / 'runtime.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("payload = current_task.get('owner', '')\n", encoding='utf-8')
    _patch_review_scope(
        monkeypatch,
        structured_key_exact_keys=('owner',),
        structured_key_exact_scan_roots=('packages',),
    )

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('packages/pkg/runtime.py',),
        full_scan=False,
    )

    assert issues == [
        'packages/pkg/runtime.py:1:owner: unreviewed structured key exact key(s): owner'
    ]


def test_collect_issues_flags_unreviewed_structured_key_exact_candidate_from_selector_helper(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / 'packages' / 'pkg' / 'runtime.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("present = _event_has(event, 'owner')\n", encoding='utf-8')
    _patch_review_scope(
        monkeypatch,
        structured_key_exact_keys=('owner',),
        structured_key_exact_scan_roots=('packages',),
    )

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('packages/pkg/runtime.py',),
        full_scan=False,
    )

    assert issues == [
        'packages/pkg/runtime.py:1:owner: unreviewed structured key exact key(s): owner'
    ]


def test_collect_issues_flags_stale_structured_key_review_entry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / 'packages' / 'pkg' / 'runtime.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("payload = {'shared_file_owner_task_id': 'task-1'}\n", encoding='utf-8')
    _patch_review_scope(
        monkeypatch,
        structured_key_suffixes=('_owner',),
        structured_key_entries=(
            module.SemanticIdentifierStructuredKeyReview(
                path='packages/pkg/runtime.py',
                key='merge_owner',
                decision='retain',
                reason='compatibility field',
            ),
        ),
    )

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('packages/pkg/runtime.py',),
        full_scan=True,
    )

    assert issues == [
        'packages/pkg/runtime.py:merge_owner: stale structured key review entry no longer matches review buckets or key disappeared'
    ]


def test_collect_issues_flags_stale_structured_key_exact_review_entry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / 'packages' / 'pkg' / 'runtime.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("payload = {'responsible_agent_id': 'agent-1'}\n", encoding='utf-8')
    _patch_review_scope(
        monkeypatch,
        structured_key_exact_keys=('owner',),
        structured_key_exact_scan_roots=('packages',),
        structured_key_entries=(
            module.SemanticIdentifierStructuredKeyReview(
                path='packages/pkg/runtime.py',
                key='owner',
                decision='retain',
                reason='compatibility field',
            ),
        ),
    )

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('packages/pkg/runtime.py',),
        full_scan=True,
    )

    assert issues == [
        'packages/pkg/runtime.py:owner: stale structured key review entry no longer matches review buckets or key disappeared'
    ]


def test_render_summary_includes_structured_key_inventory(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_review_scope(
        monkeypatch,
        module_entries=(
            module.SemanticIdentifierModuleReview(
                path='packages/pkg/helpers.py',
                decision='retain',
                reason='module bucket',
                candidate='',
            ),
        ),
        structured_key_entries=(
            module.SemanticIdentifierStructuredKeyReview(
                path='packages/pkg/runtime.py',
                key='catalog_owner',
                decision='retain',
                reason='metadata contract',
            ),
        ),
        symbol_entries=(
            module.SemanticIdentifierSymbolReview(
                path='packages/pkg/runtime.py',
                symbol='current_subject',
                decision='retain',
                reason='runtime selector',
            ),
        ),
    )

    assert module._render_summary() == (  # noqa: SLF001
        'modules=1 (retain=1); structured_keys=1 (retain=1); symbols=1 (retain=1)'
    )


def test_run_skips_when_no_relevant_files_changed(monkeypatch: pytest.MonkeyPatch) -> None:
    emitted = capture_lines(monkeypatch)
    monkeypatch.setattr(
        module,
        '_resolve_targets',
        lambda *_args, **_kwargs: ((), False),
    )

    exit_code = module._run(  # noqa: SLF001
        TestNamespace(
            changed_only=True,
            base='origin/main',
            head='HEAD',
            paths=[],
        )
    )

    assert exit_code == 0
    assert emitted == ['Semantic identifier review skipped: no relevant files changed.']


def test_run_emits_failure_report_when_review_issues_are_found(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = []
    issues = [
        'packages/pkg/runtime.py:1:current_subject: unreviewed symbol review token(s): current'
    ]
    report_sections = reporting_module._check_failure_sections(issues=issues)  # noqa: SLF001

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_resolve_targets',
        lambda *_args, **_kwargs: (('packages/pkg/runtime.py',), False),
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda _root, *, targets, full_scan: [  # noqa: ARG005
            'packages/pkg/runtime.py:1:current_subject: unreviewed symbol review token(s): current'
        ],
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(  # noqa: SLF001
        TestNamespace(
            changed_only=False,
            base=None,
            head=None,
            paths=[],
        )
    )

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Semantic identifier review',
                issues=issues,
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': 'Semantic identifier review',
                'report_sections': report_sections,
            },
        )
    ]


def test_run_emits_success_summary_when_review_is_clean(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_resolve_targets',
        lambda *_args, **_kwargs: (('packages/pkg/runtime.py',), True),
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda _root, *, targets, full_scan: [],  # noqa: ARG005
    )  # noqa: SLF001
    _patch_review_scope(
        monkeypatch,
        module_entries=(
            module.SemanticIdentifierModuleReview(
                path='packages/pkg/helpers.py',
                decision='retain',
                reason='module bucket',
                candidate='',
            ),
        ),
        structured_key_entries=(
            module.SemanticIdentifierStructuredKeyReview(
                path='packages/pkg/runtime.py',
                key='catalog_owner',
                decision='retain',
                reason='metadata contract',
            ),
        ),
        symbol_entries=(
            module.SemanticIdentifierSymbolReview(
                path='packages/pkg/runtime.py',
                symbol='current_subject',
                decision='retain',
                reason='runtime selector',
            ),
        ),
    )
    exit_code = module._run(  # noqa: SLF001
        TestNamespace(
            changed_only=False,
            base=None,
            head=None,
            paths=[],
        )
    )

    assert exit_code == 0
    assert messages == [
        'Semantic identifier review passed: '
        'modules=1 (retain=1); structured_keys=1 (retain=1); symbols=1 (retain=1).'
    ]


def test_compute_semantic_identifier_review_fingerprint_tracks_full_scope_files(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    target = tmp_path / 'packages' / 'pkg' / 'runtime.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('value = 1\n', encoding='utf-8')
    _patch_review_scope(monkeypatch)
    policy_view = module.review_policy.load_semantic_identifier_review_policy()

    first = module.compute_semantic_identifier_review_fingerprint(
        tmp_path,
        policy_view=policy_view,
    )
    second = module.compute_semantic_identifier_review_fingerprint(
        tmp_path,
        policy_view=policy_view,
    )

    assert first
    assert first == second
    assert (
        module.compute_semantic_identifier_review_fingerprint(
            tmp_path,
            changed_only=True,
            policy_view=policy_view,
        )
        is None
    )

    os.utime(target, (target.stat().st_atime + 10, target.stat().st_mtime + 10))

    assert (
        module.compute_semantic_identifier_review_fingerprint(
            tmp_path,
            policy_view=policy_view,
        )
        == first
    )

    target.write_text('value = 2\n', encoding='utf-8')

    assert (
        module.compute_semantic_identifier_review_fingerprint(
            tmp_path,
            policy_view=policy_view,
        )
        != first
    )


def test_compute_semantic_identifier_review_fingerprint_is_worktree_neutral(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _patch_review_scope(monkeypatch)
    policy_view = module.review_policy.load_semantic_identifier_review_policy()
    first = tmp_path / 'first'
    second = tmp_path / 'second'
    for root in (first, second):
        target = root / 'packages' / 'pkg' / 'runtime.py'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text('value = 1\n', encoding='utf-8')

    assert module.compute_semantic_identifier_review_fingerprint(
        first,
        policy_view=policy_view,
    ) == module.compute_semantic_identifier_review_fingerprint(
        second,
        policy_view=policy_view,
    )


def test_run_skips_full_scope_semantic_identifier_review_on_cache_hit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_lines(monkeypatch)
    target = tmp_path / 'packages' / 'pkg' / 'runtime.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('value = 1\n', encoding='utf-8')
    _patch_review_scope(monkeypatch)
    policy_view = module.review_policy.load_semantic_identifier_review_policy()
    fingerprint = module.compute_semantic_identifier_review_fingerprint(
        tmp_path,
        policy_view=policy_view,
    )
    cache_path = tmp_path / module.DEFAULT_CACHE_PATH
    write_json_document(
        cache_path,
        {
            'version': module.CACHE_VERSION,
            'entries': {module.CACHE_KEY: {'fingerprint': fingerprint}},
        },
        indent=2,
        sort_keys=True,
        encoding='utf-8',
        ensure_parent=True,
    )

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda *_args, **_kwargs: pytest.fail('cache hit should skip identifier scanning'),
    )  # noqa: SLF001
    monkeypatch.setenv(module.CACHE_ENV, '1')
    monkeypatch.setenv(module.CACHE_PATH_ENV, str(cache_path))

    exit_code = module._run(  # noqa: SLF001
        TestNamespace(
            changed_only=False,
            base=None,
            head=None,
            paths=[],
        )
    )

    assert exit_code == 0
    assert messages == ['Semantic identifier review skipped: cache hit.']
