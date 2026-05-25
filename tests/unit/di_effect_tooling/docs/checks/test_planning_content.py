"""Tests for docs.checks content planning helpers in ``di_effect_tooling.docs.checks``."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.docs.checks.content
from di_effect_tooling.docs.checks.planning import build_doc_check_steps

# ============================================================================
# Tests
# ============================================================================


def test_build_mermaid_command_adds_inline_neutral_gate_for_path_limited_scan() -> None:
    command = di_effect_tooling.docs.checks.content._build_mermaid_command(  # noqa: SLF001
        rel_docs=['docs/README.md'],
        rel_all=['examples/README.md'],
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        path_limited=True,
    )
    assert '--forbid-inline-neutral-theme' in command
    assert '--root' in command
    assert '.' in command
    assert 'examples/README.md' in command


def test_build_mermaid_command_skips_inline_neutral_gate_for_full_scan() -> None:
    command = di_effect_tooling.docs.checks.content._build_mermaid_command(  # noqa: SLF001
        rel_docs=['docs/README.md'],
        rel_all=['examples/README.md'],
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        path_limited=False,
    )
    assert '--forbid-inline-neutral-theme' not in command
    assert 'docs/README.md' in command


def test_is_lychee_excluded_target_preserves_dot_prefixed_hidden_segments() -> None:
    assert (
        di_effect_tooling.docs.checks.content._is_lychee_excluded_target(  # noqa: SLF001
            './.git/vendor/reference.md'
        )
        is True
    )


def test_lychee_fallback_uses_quiet_optional_executable_probe(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(di_effect_tooling.docs.checks.content, 'find_executable', lambda name: None)
    monkeypatch.setattr(
        di_effect_tooling.docs.checks.content,
        'require_executable',
        lambda *_args, **_kwargs: pytest.fail('lychee fallback must not emit required-tool errors'),
    )

    command = di_effect_tooling.docs.checks.content._build_lychee_command(  # noqa: SLF001
        probe='external-links',
        rel_docs=['docs/guide.md'],
        rel_all=['README.md'],
    )

    assert command[:2] == [di_effect_tooling.docs.checks.content.sys.executable, '-c']
    assert 'lychee is not available; skipping external-links link check for this run' in command[2]


def test_build_lychee_command_uses_content_link_probe(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        di_effect_tooling.docs.checks.content,
        'find_executable',
        lambda name: '/usr/bin/lychee',
    )

    command = di_effect_tooling.docs.checks.content._build_lychee_command(  # noqa: SLF001
        probe='local-anchors',
        rel_docs=['docs/guide.md'],
        rel_all=['README.md'],
    )

    assert command[:7] == [
        'di-effect',
        'docs',
        'check',
        'content',
        'link-probe',
        '--probe',
        'local-anchors',
    ]
    assert command[-1] == 'docs/guide.md'


def test_build_doc_check_steps_uses_shared_vale_runtime(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(di_effect_tooling.docs.checks.content, '_has_codespell', lambda: False)
    monkeypatch.setattr(
        di_effect_tooling.docs.checks.content.vale_runtime,
        'has_vale',
        lambda: True,
    )

    steps = build_doc_check_steps(
        rel_all=['README.md'],
        rel_docs=['README.md'],
        rel_ssot=[],
        doc_jobs=None,
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        path_limited=False,
    )

    assert 'Check prose lint (vale)' in [step['label'] for step in steps]


def test_build_doc_check_steps_excludes_vale_step_when_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(di_effect_tooling.docs.checks.content, '_has_codespell', lambda: False)
    monkeypatch.setattr(
        di_effect_tooling.docs.checks.content.vale_runtime,
        'has_vale',
        lambda: False,
    )

    steps = build_doc_check_steps(
        rel_all=['README.md'],
        rel_docs=['README.md'],
        rel_ssot=[],
        doc_jobs=None,
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        path_limited=False,
    )

    assert 'Check prose lint (vale)' not in [step['label'] for step in steps]


def test_build_doc_check_steps_includes_vale_step_when_runtime_available(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(di_effect_tooling.docs.checks.content, '_has_codespell', lambda: False)
    monkeypatch.setattr(
        di_effect_tooling.docs.checks.content,
        'find_executable',
        lambda name: '/usr/bin/lychee',
    )
    monkeypatch.setattr(
        di_effect_tooling.docs.checks.content.vale_runtime,
        'has_vale',
        lambda: True,
    )

    steps = build_doc_check_steps(
        rel_all=['README.md'],
        rel_docs=['README.md'],
        rel_ssot=[],
        doc_jobs=None,
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        markdown_root=None,
        docs_linkcheck_output=None,
        include_ssot=False,
        include_linkcheck=False,
        path_limited=True,
        ssot_mode='fast',
    )
    labels = [step['label'] for step in steps]
    commands = {step['label']: step['command'] for step in steps}

    assert 'Check prose lint (vale)' in labels
    assert commands['Check prose lint (vale)'][:4] == ['di-effect', 'docs', 'check', 'prose']
    assert '--include-ssot' in commands['Check prose lint (vale)']
    assert 'README.md' in commands['Check prose lint (vale)']
    assert commands['Check external links (lychee)'][:7] == [
        'di-effect',
        'docs',
        'check',
        'content',
        'link-probe',
        '--probe',
        'external-links',
    ]
    assert commands['Check local anchors (lychee)'][:7] == [
        'di-effect',
        'docs',
        'check',
        'content',
        'link-probe',
        '--probe',
        'local-anchors',
    ]
