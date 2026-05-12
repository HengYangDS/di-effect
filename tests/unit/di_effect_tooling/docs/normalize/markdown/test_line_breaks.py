"""Tests for di_effect_tooling.docs.normalize.markdown.line_breaks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Set

import pytest

import di_effect_tooling.docs.normalize.markdown.line_breaks as module
from tests._factories import capture_write_text_path
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import silence_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_normalize_text_wraps_plain_paragraph_lines() -> None:
    original = (
        '# Guide\n\n'
        'This sentence is intentionally long enough to exceed the strict Markdown line '
        'length limit without needing any semantic edits.\n'
    )

    normalized, changed = module.normalize_markdown_line_breaks(original, line_length=72)

    assert changed is True
    assert all(len(line) <= 72 for line in normalized.splitlines())
    assert 'strict Markdown\nline length limit' in normalized


def test_normalize_text_wraps_list_items_with_hanging_indent() -> None:
    original = (
        '# Guide\n\n'
        '- This list item is long enough to require a continuation line while preserving '
        'the list marker indentation.\n'
    )

    normalized, changed = module.normalize_markdown_line_breaks(original, line_length=76)

    assert changed is True
    assert all(len(line) <= 76 for line in normalized.splitlines())
    assert '\n  preserving the list marker indentation.' in normalized


def test_normalize_text_wraps_long_code_spans_at_spaces() -> None:
    original = (
        '# Guide\n\n'
        '  `di-effect ci emulation --mode both --act-workflow .config/ci/act.local.yml '
        '--gitlab-pipeline-file .config/ci/gitlab-ci.local.yml`.\n'
    )

    normalized, changed = module.normalize_markdown_line_breaks(original, line_length=88)

    assert changed is True
    assert all(len(line) <= 88 for line in normalized.splitlines())
    assert '  `di-effect ci emulation' in normalized
    assert '  --gitlab-pipeline-file .config/ci/gitlab-ci.local.yml`.' in normalized


def test_normalize_text_converts_unbreakable_list_code_spans_to_fenced_blocks() -> None:
    original = (
        '# Guide\n\n'
        '1. `DI_EFFECT_OUTPUT_JSON=var/artifacts/work_tracking/master_switch_drill/'
        'switch_control_plane/policy.json`\n'
        '1. Next item.\n'
    )

    normalized, changed = module.normalize_markdown_line_breaks(original, line_length=88)

    assert changed is True
    assert normalized == (
        '# Guide\n\n'
        '1. Environment:\n\n'
        '   ```shell\n'
        '   DI_EFFECT_OUTPUT_JSON=var/artifacts/work_tracking/master_switch_drill/'
        'switch_control_plane/policy.json\n'
        '   ```\n\n'
        '1. Next item.\n'
    )


def test_normalize_text_converts_unbreakable_indented_code_spans_to_fenced_blocks() -> None:
    original = (
        '# Guide\n\n'
        '- Related file:\n'
        '  `../../adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-'
        'local-persistence.md`\n'
        '- Next item.\n'
    )

    normalized, changed = module.normalize_markdown_line_breaks(original, line_length=88)

    assert changed is True
    assert normalized == (
        '# Guide\n\n'
        '- Related file:\n\n'
        '  ```text\n'
        '  ../../adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-'
        'local-persistence.md\n'
        '  ```\n\n'
        '- Next item.\n'
    )


def test_normalize_text_preserves_fences_tables_headings_and_references() -> None:
    original = (
        '# Heading that is intentionally longer than the configured test line length\n\n'
        '| Column | Another column that stays table-owned |\n'
        '| ------ | ------------------------------------- |\n'
        '[ref-1]: https://example.com/a/very/long/path/that/stays/reference-owned\n\n'
        '```text\n'
        'This fenced line is intentionally long and should not be wrapped by the normalizer.\n'
        '```\n'
    )

    normalized, changed = module.normalize_markdown_line_breaks(original, line_length=40)

    assert changed is False
    assert normalized == original


def test_run_writes_normalized_line_breaks_via_shared_text_helper(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    target = tmp_path / 'docs' / 'guide.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    original = '# Guide\n\n' + ('word ' * 30).strip() + '\n'
    target.write_text(original, encoding='utf-8')
    expected, changed = module.normalize_markdown_line_breaks(original, line_length=88)
    captured = {}

    assert changed is True
    monkeypatch.setattr(module, 'ROOT', tmp_path)
    monkeypatch.setattr(module, '_iter_markdown_files', lambda _paths: [target])  # noqa: SLF001

    monkeypatch.setattr(module, 'write_text_path', capture_write_text_path(captured))
    silence_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(check=False, paths=[target], line_length=88)
    )

    assert code == 0
    assert captured == {
        'path': target,
        'content': expected,
        'kwargs': {'encoding': 'utf-8', 'newline': '\n'},
    }


def test_iter_markdown_files_defaults_missing_paths_to_repo_root(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}
    target = tmp_path / 'README.md'

    def resolve_paths(
        root: Path,
        *,
        paths: List[Path],
        repo_root: Path,
        skip_roots: Set[str],
        skip_parts: Set[str],
    ) -> List[Path]:
        captured.update(
            {
                'root': root,
                'paths': paths,
                'repo_root': repo_root,
                'skip_roots': skip_roots,
                'skip_parts': skip_parts,
            }
        )
        return [target]

    monkeypatch.setattr(module, 'ROOT', tmp_path)
    monkeypatch.setattr(module, 'resolve_doc_paths', resolve_paths)

    assert module._iter_markdown_files(None) == [target]  # noqa: SLF001
    assert captured['root'] == tmp_path
    assert captured['paths'] == [tmp_path]
    assert captured['repo_root'] == tmp_path
