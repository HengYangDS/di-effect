"""Tests for scripts.checks.check_doc_orphan."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_doc_orphan as module

# ============================================================================
# Helpers
# ============================================================================


def _write_registry(path: Path, entries: List[str]) -> None:
    lines = ['[[docs]]']
    for e in entries:
        lines.append(f'path = "{e}"')
        lines.append('')
        lines.append('[[docs]]')
    # remove trailing [[docs]]
    if entries:
        lines = lines[:-1]
    path.write_text('\n'.join(lines), encoding='utf-8')


def _touch_md(root: Path, rel: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text('# Title\n', encoding='utf-8')


# ============================================================================
# _load_registry_paths
# ============================================================================


def test_load_registry_paths_empty(tmp_path: Path) -> None:
    assert module._load_registry_paths(tmp_path / 'missing.toml') == set()  # noqa: SLF001


def test_load_registry_paths_basic(tmp_path: Path) -> None:
    reg = tmp_path / 'registry.toml'
    reg.write_text(
        '[[docs]]\npath = "docs/architecture/README.md"\n\n'
        '[[docs]]\npath = "docs/onboarding/getting-started.md"\n',
        encoding='utf-8',
    )
    paths = module._load_registry_paths(reg)  # noqa: SLF001
    # load_registry_paths resolves paths relative to the registry's parent dir
    root = reg.parent
    assert (root / 'docs/architecture/README.md').as_posix() in paths
    assert (root / 'docs/onboarding/getting-started.md').as_posix() in paths


# ============================================================================
# _find_orphans
# ============================================================================


def test_find_orphans_none(tmp_path: Path) -> None:
    docs = tmp_path / 'docs'
    _touch_md(docs, 'README.md')
    registered = {'docs/README.md'}
    orphans = module._find_orphans(('docs',), registered)  # noqa: SLF001
    # We are running from tmp_path but find_orphans uses Path("docs") which
    # won't exist in tmp_path context; test with absolute zone instead.
    assert (
        module._find_orphans(  # noqa: SLF001
            (str(docs),), {str(docs / 'README.md').replace('\\', '/')}
        )
        == []
    )


def test_find_orphans_detected(tmp_path: Path) -> None:
    docs = tmp_path / 'docs'
    _touch_md(docs, 'README.md')
    _touch_md(docs, 'orphan.md')
    zone = str(docs)
    registered = {(docs / 'README.md').as_posix()}
    orphans = module._find_orphans(  # noqa: SLF001
        (zone,), registered, exempt_prefixes=(), exempt_names=()
    )
    assert len(orphans) == 1
    assert orphans[0].endswith('orphan.md')


def test_find_orphans_exempt_prefix(tmp_path: Path) -> None:
    docs = tmp_path / 'docs'
    _touch_md(docs, '_build/foo.md')
    zone = str(docs)
    exempt = (f'{zone}/_build/'.replace('\\', '/'),)
    orphans = module._find_orphans((zone,), set(), exempt_prefixes=exempt)  # noqa: SLF001
    assert orphans == []


# ============================================================================
# main
# ============================================================================


def test_main_missing_registry(tmp_path: Path) -> None:
    assert module.main(['--registry', str(tmp_path / 'no.toml')]) == 0


def test_run_emits_skip_when_registry_is_missing(monkeypatch, tmp_path: Path) -> None:
    messages = []
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(registry=str(tmp_path / 'no.toml'), zones=None)
    )

    assert exit_code == 0
    assert messages == [
        'Doc orphan check skipped: registry not found at {0}.'.format(tmp_path / 'no.toml')
    ]


def test_main_ok(tmp_path: Path) -> None:
    reg = tmp_path / 'registry.toml'
    docs = tmp_path / 'docs'
    _touch_md(docs, 'README.md')
    reg.write_text(
        f'[[docs]]\npath = "{(docs / "README.md").as_posix()}"\n',
        encoding='utf-8',
    )
    rc = module.main(['--registry', str(reg), '--zones', str(docs)])
    assert rc == 0


def test_run_emits_success_when_all_markdown_files_are_registered(
    monkeypatch, tmp_path: Path
) -> None:
    messages = []
    reg = tmp_path / 'registry.toml'
    docs = tmp_path / 'docs'
    readme_path = docs / 'README.md'
    _touch_md(docs, 'README.md')
    reg.write_text(
        f'[[docs]]\npath = "{readme_path.as_posix()}"\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(registry=str(reg), zones=[str(docs)])
    )

    assert exit_code == 0
    assert messages == ['Doc orphan check passed: all markdown files are registered (1 entries).']


def test_run_emits_failure_report_when_orphans_are_found(monkeypatch, tmp_path: Path) -> None:
    reports = []
    reg = tmp_path / 'registry.toml'
    docs = tmp_path / 'docs'
    readme_path = docs / 'README.md'
    orphan_path = docs / 'orphan.md'
    _touch_md(docs, 'README.md')
    _touch_md(docs, 'orphan.md')
    reg.write_text(
        f'[[docs]]\npath = "{readme_path.as_posix()}"\n',
        encoding='utf-8',
    )

    def _capture(report, **kwargs):
        reports.append((report, kwargs))

    monkeypatch.setattr(module, 'emit_report', _capture)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(registry=str(reg), zones=[str(docs)])
    )

    assert exit_code == 1
    assert reports == [
        (
            module._render_orphan_report(  # noqa: SLF001
                zones=(str(docs),),
                registered={readme_path.as_posix()},
                orphans=[orphan_path.as_posix()],
            ),
            {
                'level': 'error',
                'report_type': 'doc_orphan',
                'report_title': 'Doc Orphan Check',
                'report_sections': module._orphan_report_sections(  # noqa: SLF001
                    zones=(str(docs),),
                    registered={readme_path.as_posix()},
                    orphans=[orphan_path.as_posix()],
                ),
            },
        )
    ]
