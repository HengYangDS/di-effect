"""Tests for scripts.checks.check_semantic_identifier_review."""

# ============================================================================
# Imports
# ============================================================================

import ast
from datetime import date
from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_semantic_identifier_review as module

# ============================================================================
# Helpers
# ============================================================================


def _patch_review_scope(
    monkeypatch,
    *,
    module_tokens=(),
    structured_key_exact_keys=(),
    structured_key_suffixes=(),
    symbol_tokens=(),
    module_entries=(),
    structured_key_entries=(),
    symbol_entries=(),
    scan_roots=('packages',),
    module_scan_roots=None,
    structured_key_exact_scan_roots=None,
    structured_key_scan_roots=None,
    symbol_scan_roots=None,
):
    monkeypatch.setattr(module, 'COMPATIBILITY_SURFACE_MAX_SUNSET_DAYS', 180)
    monkeypatch.setattr(module, 'SCAN_PYTHON_ROOTS', scan_roots)
    monkeypatch.setattr(
        module,
        'MODULE_SCAN_PYTHON_ROOTS',
        module_scan_roots if module_scan_roots is not None else scan_roots,
    )
    monkeypatch.setattr(
        module,
        'STRUCTURED_KEY_EXACT_SCAN_PYTHON_ROOTS',
        structured_key_exact_scan_roots if structured_key_exact_scan_roots is not None else (),
    )
    monkeypatch.setattr(
        module,
        'STRUCTURED_KEY_SCAN_PYTHON_ROOTS',
        structured_key_scan_roots if structured_key_scan_roots is not None else scan_roots,
    )
    monkeypatch.setattr(
        module,
        'SYMBOL_SCAN_PYTHON_ROOTS',
        symbol_scan_roots if symbol_scan_roots is not None else scan_roots,
    )
    monkeypatch.setattr(
        module,
        'ALL_SCAN_PYTHON_ROOTS',
        tuple(
            dict.fromkeys(
                (module_scan_roots if module_scan_roots is not None else scan_roots)
                + (
                    structured_key_exact_scan_roots
                    if structured_key_exact_scan_roots is not None
                    else ()
                )
                + (
                    structured_key_scan_roots
                    if structured_key_scan_roots is not None
                    else scan_roots
                )
                + (symbol_scan_roots if symbol_scan_roots is not None else scan_roots)
            )
        ),
    )
    monkeypatch.setattr(module, 'SKIP_PREFIXES', ())
    monkeypatch.setattr(module, 'SKIP_SEGMENTS', ())
    monkeypatch.setattr(module, 'MODULE_REVIEW_TOKENS', module_tokens)
    monkeypatch.setattr(module, 'STRUCTURED_KEY_REVIEW_EXACT_KEYS', structured_key_exact_keys)
    monkeypatch.setattr(module, 'STRUCTURED_KEY_REVIEW_SUFFIXES', structured_key_suffixes)
    monkeypatch.setattr(module, 'SYMBOL_REVIEW_TOKENS', symbol_tokens)
    monkeypatch.setattr(module, 'MODULE_REVIEW_ENTRIES', module_entries)
    monkeypatch.setattr(module, 'STRUCTURED_KEY_REVIEW_ENTRIES', structured_key_entries)
    monkeypatch.setattr(module, 'SYMBOL_REVIEW_ENTRIES', symbol_entries)


def _write_active_change(tmp_path, slug='retire-shim'):
    change_dir = tmp_path / 'openspec' / 'changes' / slug
    change_dir.mkdir(parents=True, exist_ok=True)
    (change_dir / '.openspec.yaml').write_text(
        'schema: di-effect-spec-driven\ncreated: 2026-03-27\n',
        encoding='utf-8',
    )
    return slug


def _compatibility_surface_entry(**overrides):
    values = {
        'path': 'packages/pkg/legacy_utils.py',
        'decision': 'compatibility_surface',
        'reason': 'legacy bridge',
        'candidate': 'subject.py',
        'canonical_import': 'pkg.subject',
        'owner': 'package:pkg',
        'sunset': '2026-06-30',
        'notice_path': 'docs/migration.md',
        'change_slug': 'retire-shim',
        'allowed_legacy_import_paths': (),
    }
    values.update(overrides)
    return module.SemanticIdentifierModuleReview(**values)


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_unreviewed_module_candidate(tmp_path, monkeypatch):
    path = tmp_path / 'packages' / 'pkg' / 'helpers.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('"""legacy bucket"""\n', encoding='utf-8')
    _patch_review_scope(monkeypatch, module_tokens=('helpers',))

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('packages/pkg/helpers.py',),
        full_scan=False,
    )

    assert issues == ['packages/pkg/helpers.py: unreviewed module naming bucket token(s): helpers']


def test_collect_issues_flags_unreviewed_symbol_candidate(tmp_path, monkeypatch):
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


def test_collect_issues_scans_test_module_names_without_symbol_review(tmp_path, monkeypatch):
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


def test_collect_issues_flags_stale_module_review_entry(tmp_path, monkeypatch):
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
                reason='legacy bucket',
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
        'packages/pkg/subject.py: stale module review entry no longer matches review tokens'
    ]


def test_collect_issues_flags_missing_compatibility_surface_candidate_path(tmp_path, monkeypatch):
    path = tmp_path / 'packages' / 'pkg' / 'legacy_utils.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('"""legacy bridge"""\n', encoding='utf-8')
    _write_active_change(tmp_path)
    notice = tmp_path / 'docs' / 'migration.md'
    notice.parent.mkdir(parents=True, exist_ok=True)
    notice.write_text(
        'pkg.legacy_utils\npkg.subject\n2026-06-30\n',
        encoding='utf-8',
    )
    _patch_review_scope(
        monkeypatch,
        module_tokens=('utils',),
        module_entries=(_compatibility_surface_entry(),),
    )

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('packages/pkg/legacy_utils.py',),
        full_scan=True,
    )

    assert issues == [
        'packages/pkg/legacy_utils.py: compatibility surface candidate path not found: packages/pkg/subject.py'
    ]


def test_collect_issues_flags_expired_compatibility_surface(tmp_path, monkeypatch):
    legacy = tmp_path / 'packages' / 'pkg' / 'legacy_utils.py'
    subject = tmp_path / 'packages' / 'pkg' / 'subject.py'
    legacy.parent.mkdir(parents=True, exist_ok=True)
    legacy.write_text('"""legacy bridge"""\n', encoding='utf-8')
    subject.write_text('"""subject module"""\n', encoding='utf-8')
    _write_active_change(tmp_path)
    notice = tmp_path / 'docs' / 'migration.md'
    notice.parent.mkdir(parents=True, exist_ok=True)
    notice.write_text(
        'pkg.legacy_utils\npkg.subject\n2026-06-30\n',
        encoding='utf-8',
    )
    _patch_review_scope(
        monkeypatch,
        module_tokens=('utils',),
        module_entries=(_compatibility_surface_entry(),),
    )
    monkeypatch.setattr(module, '_today', lambda: date(2026, 7, 1))

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('packages/pkg/legacy_utils.py',),
        full_scan=True,
    )

    assert issues == [
        'packages/pkg/legacy_utils.py: compatibility surface sunset expired on 2026-06-30'
    ]


def test_collect_issues_flags_compatibility_surface_with_distant_sunset(tmp_path, monkeypatch):
    legacy = tmp_path / 'packages' / 'pkg' / 'legacy_utils.py'
    subject = tmp_path / 'packages' / 'pkg' / 'subject.py'
    legacy.parent.mkdir(parents=True, exist_ok=True)
    legacy.write_text('"""legacy bridge"""\n', encoding='utf-8')
    subject.write_text('"""subject module"""\n', encoding='utf-8')
    _write_active_change(tmp_path)
    notice = tmp_path / 'docs' / 'migration.md'
    notice.parent.mkdir(parents=True, exist_ok=True)
    notice.write_text(
        'pkg.legacy_utils\npkg.subject\n2027-01-01\n',
        encoding='utf-8',
    )
    _patch_review_scope(
        monkeypatch,
        module_tokens=('utils',),
        module_entries=(_compatibility_surface_entry(sunset='2027-01-01'),),
    )
    monkeypatch.setattr(module, '_today', lambda: date(2026, 3, 27))
    monkeypatch.setattr(module, 'COMPATIBILITY_SURFACE_MAX_SUNSET_DAYS', 180)

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('packages/pkg/legacy_utils.py',),
        full_scan=True,
    )

    assert issues == [
        'packages/pkg/legacy_utils.py: compatibility surface sunset exceeds max window of 180 days: 2027-01-01'
    ]


def test_collect_issues_flags_missing_compatibility_surface_notice_path(tmp_path, monkeypatch):
    legacy = tmp_path / 'packages' / 'pkg' / 'legacy_utils.py'
    subject = tmp_path / 'packages' / 'pkg' / 'subject.py'
    legacy.parent.mkdir(parents=True, exist_ok=True)
    legacy.write_text('"""legacy bridge"""\n', encoding='utf-8')
    subject.write_text('"""subject module"""\n', encoding='utf-8')
    _write_active_change(tmp_path)
    _patch_review_scope(
        monkeypatch,
        module_tokens=('utils',),
        module_entries=(_compatibility_surface_entry(),),
    )

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('packages/pkg/legacy_utils.py',),
        full_scan=True,
    )

    assert issues == [
        'packages/pkg/legacy_utils.py: compatibility surface notice path not found: docs/migration.md'
    ]


def test_collect_issues_flags_notice_missing_required_fragments(tmp_path, monkeypatch):
    legacy = tmp_path / 'packages' / 'pkg' / 'legacy_utils.py'
    subject = tmp_path / 'packages' / 'pkg' / 'subject.py'
    notice = tmp_path / 'docs' / 'migration.md'
    legacy.parent.mkdir(parents=True, exist_ok=True)
    notice.parent.mkdir(parents=True, exist_ok=True)
    legacy.write_text('"""legacy bridge"""\n', encoding='utf-8')
    subject.write_text('"""subject module"""\n', encoding='utf-8')
    notice.write_text('pkg.legacy_utils\npkg.subject\n', encoding='utf-8')
    _write_active_change(tmp_path)
    _patch_review_scope(
        monkeypatch,
        module_tokens=('utils',),
        module_entries=(_compatibility_surface_entry(),),
    )

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('packages/pkg/legacy_utils.py',),
        full_scan=True,
    )

    assert issues == [
        'packages/pkg/legacy_utils.py: compatibility surface notice missing fragment(s) in docs/migration.md: 2026-06-30'
    ]


def test_collect_issues_flags_missing_compatibility_surface_change_slug(tmp_path, monkeypatch):
    legacy = tmp_path / 'packages' / 'pkg' / 'legacy_utils.py'
    subject = tmp_path / 'packages' / 'pkg' / 'subject.py'
    notice = tmp_path / 'docs' / 'migration.md'
    legacy.parent.mkdir(parents=True, exist_ok=True)
    notice.parent.mkdir(parents=True, exist_ok=True)
    legacy.write_text('"""legacy bridge"""\n', encoding='utf-8')
    subject.write_text('"""subject module"""\n', encoding='utf-8')
    notice.write_text(
        'pkg.legacy_utils\npkg.subject\n2026-06-30\n',
        encoding='utf-8',
    )
    _patch_review_scope(
        monkeypatch,
        module_tokens=('utils',),
        module_entries=(_compatibility_surface_entry(),),
    )

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('packages/pkg/legacy_utils.py',),
        full_scan=True,
    )

    assert issues == [
        'packages/pkg/legacy_utils.py: compatibility surface change slug not found under openspec/changes: retire-shim'
    ]


def test_collect_issues_flags_missing_allowed_legacy_import_path(tmp_path, monkeypatch):
    legacy = tmp_path / 'packages' / 'pkg' / 'legacy_utils.py'
    subject = tmp_path / 'packages' / 'pkg' / 'subject.py'
    notice = tmp_path / 'docs' / 'migration.md'
    legacy.parent.mkdir(parents=True, exist_ok=True)
    notice.parent.mkdir(parents=True, exist_ok=True)
    legacy.write_text('"""legacy bridge"""\n', encoding='utf-8')
    subject.write_text('"""subject module"""\n', encoding='utf-8')
    notice.write_text(
        'pkg.legacy_utils\npkg.subject\n2026-06-30\n',
        encoding='utf-8',
    )
    _write_active_change(tmp_path)
    _patch_review_scope(
        monkeypatch,
        module_tokens=('utils',),
        module_entries=(
            _compatibility_surface_entry(
                allowed_legacy_import_paths=('tests/unit/pkg/test_legacy_utils.py',)
            ),
        ),
    )

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('packages/pkg/legacy_utils.py',),
        full_scan=True,
    )

    assert issues == [
        'packages/pkg/legacy_utils.py: compatibility surface allowed legacy import path not found: tests/unit/pkg/test_legacy_utils.py'
    ]


def test_collect_issues_flags_stale_symbol_review_entry(tmp_path, monkeypatch):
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
        'packages/pkg/runtime.py:current_subject: stale symbol review entry no longer matches review tokens or symbol disappeared'
    ]


def test_collect_issues_flags_unreviewed_structured_key_candidate(tmp_path, monkeypatch):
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


def test_collect_issues_flags_unreviewed_structured_key_exact_candidate(tmp_path, monkeypatch):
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


def test_collect_issues_flags_unreviewed_structured_key_exact_candidate_with_ast_str(
    tmp_path, monkeypatch
):
    class _SyntheticStr(ast.AST):
        _fields = ('s',)

        def __init__(self, value: str, *, lineno: int = 1) -> None:
            self.s = value
            self.lineno = lineno

    path = tmp_path / 'packages' / 'pkg' / 'runtime.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("payload = {'owner': 'agent-1'}\n", encoding='utf-8')
    monkeypatch.setattr(
        module.ast,
        'parse',
        lambda _source: ast.Module(
            body=[
                ast.Assign(
                    targets=[ast.Name(id='payload', ctx=ast.Store())],
                    value=ast.Dict(
                        keys=[_SyntheticStr('owner')],
                        values=[_SyntheticStr('agent-1')],
                    ),
                )
            ],
            type_ignores=[],
        ),
    )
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
    tmp_path, monkeypatch
):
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
    tmp_path, monkeypatch
):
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


def test_collect_issues_flags_stale_structured_key_review_entry(tmp_path, monkeypatch):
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
                reason='legacy field',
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


def test_collect_issues_flags_stale_structured_key_exact_review_entry(tmp_path, monkeypatch):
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
                reason='legacy field',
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


def test_render_summary_includes_structured_key_inventory(monkeypatch):
    _patch_review_scope(
        monkeypatch,
        module_entries=(
            module.SemanticIdentifierModuleReview(
                path='packages/pkg/helpers.py',
                decision='retain',
                reason='legacy bucket',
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


def test_run_skips_when_no_relevant_files_changed(monkeypatch):
    emitted = []
    monkeypatch.setattr(reporting_module, 'emit_line', emitted.append)
    monkeypatch.setattr(
        module,
        '_resolve_targets',
        lambda *_args, **_kwargs: ((), False),
    )

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            changed_only=True,
            base='origin/main',
            head='HEAD',
            paths=[],
        )
    )

    assert exit_code == 0
    assert emitted == ['Semantic identifier review skipped: no relevant files changed.']


def test_run_emits_failure_report_when_review_issues_are_found(monkeypatch, tmp_path):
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
        SimpleNamespace(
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


def test_run_emits_success_summary_when_review_is_clean(monkeypatch, tmp_path):
    messages = []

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
                reason='legacy bucket',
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
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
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
