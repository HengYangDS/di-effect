"""Tests for adaptive notice output governance in check scripts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.repo.section_governance.targets as section_governance_targets
from scripts.checks import check_cross_platform_compat
from scripts.checks import check_doc_freshness
from scripts.checks import check_doc_redirect_mapping_duplication
from scripts.checks import check_module_layout
from scripts.checks import check_non_semantic_naming
from scripts.checks import check_package_init_boundaries
from scripts.checks import check_script_literals
from scripts.checks import check_semantic_identifier_review
from scripts.checks import check_tool_stack_drift
from scripts.checks import check_visibility_paths

# ============================================================================
# Tests
# ============================================================================


def _passthrough_prepare_cli_args(_ctx, **kwargs):
    return SimpleNamespace(**kwargs)


def test_reporting_public_notice_aliases_match_internal_behavior(monkeypatch):
    messages = []
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    rendered = rendering_module.render_check_notice(
        'Module layout',
        notice='unable to resolve git diff; falling back to full scan',
    )
    reporting_module.emit_check_notice(
        'Module layout',
        notice='unable to resolve git diff; falling back to full scan',
    )

    assert (
        rendered == 'Module layout notice: unable to resolve git diff; falling back to full scan.'
    )
    assert messages == [
        'Module layout notice: unable to resolve git diff; falling back to full scan.'
    ]


def test_cross_platform_compat_emits_notice_on_changed_only_fallback(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)
    monkeypatch.setattr(
        check_cross_platform_compat,
        'git_changed_files',
        lambda _root, _base, _head, include_untracked=False: None,  # noqa: ARG005
    )

    candidates = check_cross_platform_compat._resolve_scan_candidates(  # noqa: SLF001
        tmp_path,
        SimpleNamespace(paths=[], changed_only=True, base=None, head=None),
    )

    assert candidates is None
    assert messages == [
        'Cross-platform compatibility notice: '
        'unable to resolve git changed files; falling back to full scan.'
    ]


def test_doc_redirect_mapping_duplication_emits_notice_on_diff_fallback(
    monkeypatch, tmp_path: Path
):
    messages = []
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)
    monkeypatch.setattr(
        check_doc_redirect_mapping_duplication,
        'git_changed_files',
        lambda _root, _base, _head: None,
    )

    scope_paths = check_doc_redirect_mapping_duplication._resolve_scope_paths(  # noqa: SLF001
        tmp_path,
        changed_only=True,
        base=None,
        head=None,
        paths=(),
        redirects_path=check_doc_redirect_mapping_duplication.DEFAULT_REDIRECTS_PATH,
    )

    assert scope_paths is None
    assert messages == [
        'Doc redirect mapping duplication notice: '
        'unable to resolve git diff; falling back to full scan.'
    ]


def test_doc_freshness_emits_notice_on_changed_only_fallback(monkeypatch, tmp_path: Path):
    messages = []
    doc_path = tmp_path / 'docs' / 'guide.md'
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)
    monkeypatch.setattr(check_doc_freshness, '_resolve_changed_files', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        check_doc_freshness, '_collect_class_docs', lambda root, classes: [doc_path]
    )

    docs = check_doc_freshness._resolve_docs_to_check(  # noqa: SLF001
        root=tmp_path,
        policy={},
        classes=(),
        changed_only=True,
        base=None,
        head=None,
        paths=(),
    )

    assert docs == [doc_path]
    assert messages == [
        'Document freshness notice: unable to resolve git diff; falling back to full scan.'
    ]


def test_doc_freshness_emits_notice_when_archive_proposal_is_written(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    check_doc_freshness._write_archive_proposal(  # noqa: SLF001
        tmp_path,
        [{'path': 'docs/guide.md', 'class': 'guide'}],
    )

    assert messages == [
        'Document freshness notice: archive proposal written: '
        'var/reports/docs/archive-candidates.json (1 candidate).'
    ]


def test_doc_freshness_archive_proposal_uses_canonical_json_escaping(tmp_path: Path):
    check_doc_freshness._write_archive_proposal(  # noqa: SLF001
        tmp_path,
        [{'path': 'docs/guide.md', 'label': 'Guide — Archive'}],
    )

    payload = (tmp_path / 'var' / 'reports' / 'docs' / 'archive-candidates.json').read_text(
        encoding='utf-8'
    )

    assert '\\u2014' in payload
    assert '—' not in payload


def test_non_semantic_naming_emits_notice_on_changed_only_fallback(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)
    monkeypatch.setattr(
        check_non_semantic_naming, 'git_changed_files', lambda *args, **kwargs: None
    )
    monkeypatch.setattr(
        check_non_semantic_naming,
        '_iter_default_files',
        lambda root: ['docs/guides/semantic-naming.md'],
    )

    targets = check_non_semantic_naming._resolve_targets(  # noqa: SLF001
        tmp_path,
        changed_only=True,
        base=None,
        head=None,
        paths=(),
    )

    assert targets == ['docs/guides/semantic-naming.md']
    assert messages == [
        'Semantic naming notice: unable to resolve git diff; falling back to full scan.'
    ]


def test_module_layout_emits_defaulting_notice_before_changed_only_skip(
    monkeypatch, tmp_path: Path
):
    messages = []
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)
    monkeypatch.setattr(check_module_layout, 'prepare_cli_args', _passthrough_prepare_cli_args)
    monkeypatch.setattr(check_module_layout, 'configure_pycache_prefix', lambda root: None)
    monkeypatch.setattr(check_module_layout, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_module_layout, '_load_schema', lambda path, root=None: {})
    monkeypatch.setattr(check_module_layout, '_full_scan_allowed', lambda: False)
    monkeypatch.setattr(
        check_module_layout,
        '_resolve_targets',
        lambda root, _schema: [tmp_path / 'packages'],
    )
    monkeypatch.setattr(check_module_layout, 'git_changed_files', lambda *args, **kwargs: [])

    exit_code = check_module_layout.run(  # type: ignore[misc]
        None,
        changed_only=False,
        base=None,
        head=None,
        cache=False,
        cache_path=None,
        paths=[],
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    assert messages == [
        'Module layout notice: defaulting to --changed-only; '
        'set DI_EFFECT_MODULE_LAYOUT_FULL=1 for full scan.',
        'Module layout skipped: no changed governed code files.',
    ]


def test_module_layout_emits_notice_on_diff_fallback(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)
    monkeypatch.setattr(check_module_layout, 'git_changed_files', lambda *args, **kwargs: None)

    targets = check_module_layout._resolve_target_files(  # noqa: SLF001
        tmp_path,
        {},
        base=None,
        head=None,
    )

    assert targets is None
    assert messages == [
        'Module layout notice: unable to resolve git diff; falling back to full scan.'
    ]


def test_package_init_boundary_emits_notice_on_changed_only_fallback(monkeypatch, tmp_path: Path):
    messages = []
    src_root = tmp_path / 'packages' / 'pkg-demo' / 'src'
    target = src_root / 'pkg_demo' / '__init__.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('', encoding='utf-8')
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)
    monkeypatch.setattr(
        check_package_init_boundaries,
        'git_changed_files',
        lambda _root, _base, _head: None,
    )
    monkeypatch.setattr(
        check_package_init_boundaries,
        '_iter_all_targets',
        lambda root, src_roots: [target.resolve()],
    )

    targets = check_package_init_boundaries._resolve_targets(  # noqa: SLF001
        tmp_path,
        (src_root.resolve(),),
        paths=None,
        changed_only=True,
        base=None,
        head=None,
    )

    assert targets == [target.resolve()]
    assert messages == [
        'Package init boundary notice: unable to resolve git diff; falling back to full scan.'
    ]


def test_script_literals_emits_notice_on_changed_only_fallback(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)
    monkeypatch.setattr(check_script_literals, 'git_changed_files', lambda *args, **kwargs: None)
    monkeypatch.setattr(check_script_literals, '_iter_scan_paths', lambda root: [])

    resolved = check_script_literals._resolve_scan_paths(  # noqa: SLF001
        tmp_path,
        check_script_literals._parse_args(['--changed-only']),  # noqa: SLF001
    )

    assert resolved == []
    assert messages == [
        'Script literals notice: unable to resolve git changed files; falling back to full scan.'
    ]


def test_semantic_identifier_review_emits_notice_on_changed_only_fallback(
    monkeypatch, tmp_path: Path
):
    messages = []
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)
    monkeypatch.setattr(
        check_semantic_identifier_review,
        'git_changed_files',
        lambda *_args, **_kwargs: None,
    )
    monkeypatch.setattr(
        check_semantic_identifier_review,
        '_iter_default_targets',
        lambda root: ('packages/pkg/runtime.py',),
    )

    targets, full_scan = check_semantic_identifier_review._resolve_targets(  # noqa: SLF001
        tmp_path,
        changed_only=True,
        base=None,
        head=None,
        paths=(),
    )

    assert targets == ('packages/pkg/runtime.py',)
    assert full_scan is True
    assert messages == [
        'Semantic identifier review notice: unable to resolve git diff; falling back to full scan.'
    ]


def test_tool_stack_drift_emits_notice_on_changed_only_fallback(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)
    monkeypatch.setattr(check_tool_stack_drift, 'git_changed_files', lambda *args, **kwargs: None)
    monkeypatch.setattr(check_tool_stack_drift, '_iter_scan_paths', lambda root: [])

    resolved = check_tool_stack_drift._resolve_scan_paths(  # noqa: SLF001
        tmp_path,
        check_tool_stack_drift._parse_args(['--changed-only']),  # noqa: SLF001
    )

    assert resolved == []
    assert messages == [
        'Tool-stack drift notice: unable to resolve git changed files; falling back to full scan.'
    ]


def test_visibility_paths_emits_notice_on_diff_fallback(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)
    monkeypatch.setattr(check_visibility_paths, 'git_changed_files', lambda *args, **kwargs: None)

    targets = check_visibility_paths._resolve_target_files(  # noqa: SLF001
        tmp_path,
        base=None,
        head=None,
    )

    assert targets is None
    assert messages == [
        'Private import boundary notice: unable to resolve git diff; falling back to full scan.'
    ]


def test_section_governance_emits_notice_on_changed_only_fallback(monkeypatch, tmp_path: Path):
    messages = []
    tracked = tmp_path / 'tracked.py'
    tracked.write_text('print(1)\n', encoding='utf-8')
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)
    monkeypatch.setattr(
        section_governance_targets, 'git_changed_files', lambda *args, **kwargs: None
    )
    monkeypatch.setattr(
        section_governance_targets,
        'git_ls_files',
        lambda *args, **kwargs: [tracked],
    )

    candidates, fallback = section_governance_targets.resolve_candidates(
        tmp_path,
        SimpleNamespace(paths=[], changed_only=True, base=None, head=None),
    )

    assert len(candidates) == 1
    assert candidates[0].path == tracked
    assert candidates[0].rel_path == 'tracked.py'
    assert fallback is True
    assert messages == [
        'Section governance notice: '
        'unable to resolve git changed files; falling back to tracked full scan.'
    ]


def test_section_governance_emits_filesystem_notice_after_git_tracking_fallback(
    monkeypatch, tmp_path: Path
):
    messages = []
    file_path = tmp_path / 'demo.py'
    file_path.write_text('print(1)\n', encoding='utf-8')
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)
    monkeypatch.setattr(
        section_governance_targets, 'git_changed_files', lambda *args, **kwargs: None
    )
    monkeypatch.setattr(section_governance_targets, 'git_ls_files', lambda *args, **kwargs: None)

    candidates, fallback = section_governance_targets.resolve_candidates(
        tmp_path,
        SimpleNamespace(paths=[], changed_only=True, base=None, head=None),
    )

    assert len(candidates) == 1
    assert candidates[0].path == file_path
    assert candidates[0].rel_path == 'demo.py'
    assert fallback is True
    assert messages == [
        'Section governance notice: '
        'unable to resolve git changed files; falling back to tracked full scan.',
        'Section governance notice: '
        'unable to resolve tracked files from git; falling back to filesystem scan.',
    ]
