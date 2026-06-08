"""Tests for di_effect_tooling.docs.normalize.markdown.reference_breaks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.normalize.markdown.reference_breaks as module
from tests._factories import capture_write_text_path
from tests._namespace import TestNamespace
from tests._tooling_output_capture import silence_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_run_writes_normalized_reference_breaks_via_shared_text_helper(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    target = tmp_path / 'docs' / 'guide.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    original = '# Guide\n\n**For runtime** keep one. **See docs** keep two.\n'
    target.write_text(original, encoding='utf-8')
    expected, changed = module._normalize_text(  # noqa: SLF001
        original,
        header_lines=module.HEADER_LINE_LIMIT,
        footer_lines=module.FOOTER_LINE_LIMIT,
    )
    captured = {}

    assert changed is True
    monkeypatch.setattr(module, 'ROOT', tmp_path)
    monkeypatch.setattr(module, '_iter_markdown_files', lambda _paths: [target])  # noqa: SLF001

    monkeypatch.setattr(module, 'write_text_path', capture_write_text_path(captured))
    silence_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            check=False,
            paths=[target],
            header_lines=module.HEADER_LINE_LIMIT,
            footer_lines=module.FOOTER_LINE_LIMIT,
        )
    )

    assert code == 0
    assert captured == {
        'path': target,
        'content': expected,
        'kwargs': {'encoding': 'utf-8', 'newline': '\n'},
    }


def test_normalize_text_preserves_mdformat_wrapped_reference_list_items_with_links() -> None:
    original = (
        '# Guide\n\n'
        '## Cross References\n\n'
        '- **See also**:\n'
        '  [Example](example.md) - Interactive learning\n'
    )

    normalized, changed = module._normalize_text(  # noqa: SLF001
        original,
        header_lines=module.HEADER_LINE_LIMIT,
        footer_lines=module.FOOTER_LINE_LIMIT,
    )

    assert changed is False
    assert normalized == original


def test_normalize_text_merges_plain_reference_list_item_continuations() -> None:
    original = '# Guide\n\n## Cross References\n\n- **For runtime** keep one\n  before release.\n'

    normalized, changed = module._normalize_text(  # noqa: SLF001
        original,
        header_lines=module.HEADER_LINE_LIMIT,
        footer_lines=module.FOOTER_LINE_LIMIT,
    )

    assert changed is True
    assert normalized == (
        '# Guide\n\n## Cross References\n\n- **For runtime** keep one before release.\n'
    )


def test_normalize_text_moves_standalone_long_inline_links_to_reference_definitions() -> None:
    original = (
        '# Guide\n\n'
        '- [`attrs.frozen`](../../../packages/di-effect-example/src/'
        'di_effect_example/runtime/attrs.py)\n'
    )

    normalized, changed = module._normalize_text(  # noqa: SLF001
        original,
        header_lines=module.HEADER_LINE_LIMIT,
        footer_lines=module.FOOTER_LINE_LIMIT,
    )

    assert changed is True
    assert normalized == (
        '# Guide\n\n'
        '- [`attrs.frozen`][ref-1]\n\n'
        '[ref-1]: ../../../packages/di-effect-example/src/di_effect_example/runtime/attrs.py\n'
    )


def test_normalize_text_handles_bold_standalone_links_with_punctuation_suffix() -> None:
    original = (
        '# Guide\n\n'
        '- **[`diagnostics/`](../../../packages/di-effect-core/src/di_effect_core/'
        'diagnostics/)**,\n'
    )

    normalized, changed = module._normalize_text(  # noqa: SLF001
        original,
        header_lines=module.HEADER_LINE_LIMIT,
        footer_lines=module.FOOTER_LINE_LIMIT,
    )

    assert changed is True
    assert normalized == (
        '# Guide\n\n'
        '- **[`diagnostics/`][ref-1]**,\n\n'
        '[ref-1]: ../../../packages/di-effect-core/src/di_effect_core/diagnostics/\n'
    )


def test_normalize_text_moves_standalone_badge_links_to_reference_definitions() -> None:
    original = (
        '# Guide\n\n'
        '[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)]'
        '(https://colab.research.google.com/github/your-org/di-effect/blob/main/'
        'examples/core/notebooks/quickstart/hello_di.ipynb)\n'
    )

    normalized, changed = module._normalize_text(  # noqa: SLF001
        original,
        header_lines=module.HEADER_LINE_LIMIT,
        footer_lines=module.FOOTER_LINE_LIMIT,
    )

    assert changed is True
    assert '[![Open In Colab][ref-1]][ref-2]\n' in normalized
    assert '[ref-1]: https://colab.research.google.com/assets/colab-badge.svg\n' in normalized
    assert (
        '[ref-2]: https://colab.research.google.com/github/your-org/di-effect/blob/main/'
        'examples/core/notebooks/quickstart/hello_di.ipynb\n'
    ) in normalized


def test_normalize_text_expands_long_link_labels_before_reference_definition() -> None:
    original = (
        '# Guide\n\n'
        '- [`packages/di-effect-tooling/src/di_effect_tooling/docs/quality/deep/nested/'
        'adr_code_links.py`](../../packages/di-effect-tooling/src/di_effect_tooling/docs/'
        'quality/deep/nested/adr_code_links.py)\n'
    )

    normalized, changed = module._normalize_text(  # noqa: SLF001
        original,
        header_lines=module.HEADER_LINE_LIMIT,
        footer_lines=module.FOOTER_LINE_LIMIT,
    )

    assert changed is True
    assert '  ([implementation][ref-1])\n' in normalized
    assert (
        '[ref-1]: ../../packages/di-effect-tooling/src/di_effect_tooling/docs/'
        'quality/deep/nested/adr_code_links.py\n'
    ) in normalized
    assert all(len(line) <= module.LINE_LENGTH_LIMIT for line in normalized.splitlines()[:-1])


def test_normalize_text_uses_concrete_label_for_unclassified_targets() -> None:
    original = (
        '# Guide\n\n'
        '- [A very long supporting document label that must move to a semantic reference line]'
        '(../../misc/supporting-note.md)\n'
    )

    normalized, changed = module._normalize_text(  # noqa: SLF001
        original,
        header_lines=module.HEADER_LINE_LIMIT,
        footer_lines=module.FOOTER_LINE_LIMIT,
    )

    assert changed is True
    assert '  ([supporting-note.md][ref-1])\n' in normalized
    assert '([reference][ref-1])' not in normalized


def test_reference_role_label_classifies_common_repo_targets() -> None:
    assert module._reference_role_label('../../../packages/pkg/src/module.py') == 'implementation'  # noqa: SLF001
    assert module._reference_role_label('../../../tests/unit/test_module.py') == 'proof'  # noqa: SLF001
    assert module._reference_role_label('../../../docs/decisions/adr/adr-index.md') == 'authority'  # noqa: SLF001
    assert module._reference_role_label('../../../.config/tooling/repo/policy.toml') == 'registry'  # noqa: SLF001
    assert module._reference_role_label('../../../var/evidence/run.json') == 'evidence'  # noqa: SLF001
    assert (
        module._reference_role_label('../../../docs/guides/reference/runbook-registry.md')
        == 'runbook'
    )  # noqa: SLF001
    assert module._reference_role_label('../../../rules/agents/agents.md') == 'authority'  # noqa: SLF001
    assert (
        module._reference_role_label('../../../skills/di-effect-quality-gate-triage/SKILL.md')
        == 'workflow'
    )  # noqa: SLF001
    assert module._reference_role_label('../../../resources/catalog.toml') == 'resource'  # noqa: SLF001
    assert module._reference_role_label('https://example.com/docs') == 'external'  # noqa: SLF001
    assert module._reference_role_label('../../../misc/supporting-note.md') == 'supporting-note.md'  # noqa: SLF001
    assert module._reference_role_label('#linking-rules') == 'section'  # noqa: SLF001
