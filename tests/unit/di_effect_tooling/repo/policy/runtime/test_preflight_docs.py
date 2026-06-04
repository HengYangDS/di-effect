"""Tests for documentation policy preflight probes."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.docs.content.markdown.line_breaks.validation as line_break_validation
import di_effect_tooling.docs.content.markdown.reference_labels.validation as reference_label_validation
import di_effect_tooling.docs.quality.markdown.cache as markdown_cache
import di_effect_tooling.docs.quality.markdown.lint_check as markdown_lint_check
import di_effect_tooling.docs.quality.scan_runtime as scan_runtime
import di_effect_tooling.repo.policy.runtime.preflight.docs as module
from tests._policy_preflight_cache_support import preflight_cache_env
from tests._policy_preflight_cache_support import write_preflight_cache_hit

# ============================================================================
# Tests
# ============================================================================


def test_markdown_lint_preflight_cache_hit(tmp_path: Path) -> None:
    doc = tmp_path / 'docs/guide.md'
    doc.parent.mkdir(parents=True)
    doc.write_text('# Guide\n', encoding='utf-8')
    cache_spec = markdown_cache.cache_spec_for_key(markdown_cache.KEY_MARKDOWN_LINT)
    assert cache_spec is not None
    selected_paths = scan_runtime.selected_markdown_paths((), root=tmp_path)
    fingerprint = markdown_cache.compute_markdown_check_fingerprint(
        tmp_path,
        key=cache_spec.key,
        selected_paths=selected_paths,
        option_tokens=(f'config={markdown_lint_check.DEFAULT_CONFIG}',),
    )
    cache_path = tmp_path / 'markdown_lint.json'
    write_preflight_cache_hit(
        cache_path,
        version=cache_spec.version,
        key=cache_spec.key,
        fingerprint=str(fingerprint),
    )

    assert module.markdown_lint_preflight_cache_hit(
        tmp_path,
        {'command': ['di-effect', 'docs', 'check', 'quality', 'markdown-lint']},
        preflight_cache_env(
            cache_path,
            enabled_env=cache_spec.cache_env,
            path_env=cache_spec.cache_path_env,
        ),
    )


def test_markdown_mdformat_preflight_uses_explicit_paths(tmp_path: Path) -> None:
    doc = tmp_path / 'docs/guide.md'
    doc.parent.mkdir(parents=True)
    doc.write_text('# Guide\n', encoding='utf-8')
    cache_spec = markdown_cache.cache_spec_for_key(markdown_cache.KEY_MARKDOWN_MDFORMAT)
    assert cache_spec is not None
    selected_paths = scan_runtime.selected_markdown_paths(('docs/guide.md',), root=tmp_path)
    fingerprint = markdown_cache.compute_markdown_check_fingerprint(
        tmp_path,
        key=cache_spec.key,
        selected_paths=selected_paths,
        raw_paths=('docs/guide.md',),
        option_tokens=('check=True', 'include_ssot=True'),
    )
    cache_path = tmp_path / 'markdown_mdformat.json'
    write_preflight_cache_hit(
        cache_path,
        version=cache_spec.version,
        key=cache_spec.key,
        fingerprint=str(fingerprint),
    )

    assert module.markdown_mdformat_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'di-effect',
                'docs',
                'format',
                'markdown',
                '--check',
                '--include-ssot',
                'docs/guide.md',
            ]
        },
        preflight_cache_env(
            cache_path,
            enabled_env=cache_spec.cache_env,
            path_env=cache_spec.cache_path_env,
        ),
    )


def test_markdown_mdformat_preflight_include_ssot_default_scans_live_openspec_specs(
    tmp_path: Path,
) -> None:
    doc = tmp_path / 'docs/guide.md'
    spec = tmp_path / 'openspec/specs/runtime-readiness/spec.md'
    doc.parent.mkdir(parents=True)
    spec.parent.mkdir(parents=True)
    doc.write_text('# Guide\n', encoding='utf-8')
    spec.write_text('# Runtime Readiness\n', encoding='utf-8')
    cache_spec = markdown_cache.cache_spec_for_key(markdown_cache.KEY_MARKDOWN_MDFORMAT)
    assert cache_spec is not None
    selected_paths = scan_runtime.selected_markdown_paths(
        (),
        default_roots=scan_runtime.default_markdown_roots(include_ssot=True),
        root=tmp_path,
    )
    fingerprint = markdown_cache.compute_markdown_check_fingerprint(
        tmp_path,
        key=cache_spec.key,
        selected_paths=selected_paths,
        option_tokens=('check=True', 'include_ssot=True'),
    )
    cache_path = tmp_path / 'markdown_mdformat.json'
    write_preflight_cache_hit(
        cache_path,
        version=cache_spec.version,
        key=cache_spec.key,
        fingerprint=str(fingerprint),
    )

    assert module.markdown_mdformat_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'di-effect',
                'docs',
                'format',
                'markdown',
                '--check',
                '--include-ssot',
            ]
        },
        preflight_cache_env(
            cache_path,
            enabled_env=cache_spec.cache_env,
            path_env=cache_spec.cache_path_env,
        ),
    )


def test_markdown_mdformat_preflight_expands_targets_file(tmp_path: Path) -> None:
    doc = tmp_path / 'docs/guide.md'
    spec = tmp_path / 'openspec/specs/runtime-readiness/spec.md'
    targets_file = tmp_path / 'var/cache/policy/scoped_targets/markdown-checks.txt'
    doc.parent.mkdir(parents=True)
    spec.parent.mkdir(parents=True)
    targets_file.parent.mkdir(parents=True)
    doc.write_text('# Guide\n', encoding='utf-8')
    spec.write_text('# Runtime Readiness\n', encoding='utf-8')
    targets_file.write_text(
        'docs/guide.md\nopenspec/specs/runtime-readiness/spec.md\n',
        encoding='utf-8',
    )
    cache_spec = markdown_cache.cache_spec_for_key(markdown_cache.KEY_MARKDOWN_MDFORMAT)
    assert cache_spec is not None
    raw_paths = ('docs/guide.md', 'openspec/specs/runtime-readiness/spec.md')
    selected_paths = scan_runtime.selected_markdown_paths(raw_paths, root=tmp_path)
    fingerprint = markdown_cache.compute_markdown_check_fingerprint(
        tmp_path,
        key=cache_spec.key,
        selected_paths=selected_paths,
        raw_paths=raw_paths,
        option_tokens=('check=True', 'include_ssot=True'),
    )
    cache_path = tmp_path / 'markdown_mdformat.json'
    write_preflight_cache_hit(
        cache_path,
        version=cache_spec.version,
        key=cache_spec.key,
        fingerprint=str(fingerprint),
    )

    assert module.markdown_mdformat_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'di-effect',
                'docs',
                'format',
                'markdown',
                '--check',
                '--include-ssot',
                '--targets-file',
                targets_file.relative_to(tmp_path).as_posix(),
            ]
        },
        preflight_cache_env(
            cache_path,
            enabled_env=cache_spec.cache_env,
            path_env=cache_spec.cache_path_env,
        ),
    )


def test_markdown_line_breaks_preflight_matches_runtime_extra_input(tmp_path: Path) -> None:
    doc = tmp_path / 'docs/guide.md'
    doc.parent.mkdir(parents=True)
    doc.write_text('# Guide\n', encoding='utf-8')
    cache_spec = markdown_cache.cache_spec_for_key(markdown_cache.KEY_MARKDOWN_LINE_BREAKS)
    assert cache_spec is not None
    selected_paths = scan_runtime.selected_markdown_paths((), root=tmp_path)
    fingerprint = markdown_cache.compute_markdown_check_fingerprint(
        tmp_path,
        key=cache_spec.key,
        selected_paths=selected_paths,
        extra_input_paths=(Path(line_break_validation.__file__).resolve(),),
    )
    cache_path = tmp_path / 'markdown_line_breaks.json'
    write_preflight_cache_hit(
        cache_path,
        version=cache_spec.version,
        key=cache_spec.key,
        fingerprint=str(fingerprint),
    )

    assert module.markdown_line_breaks_preflight_cache_hit(
        tmp_path,
        {'command': ['di-effect', 'docs', 'check', 'content', 'markdown-line-breaks']},
        preflight_cache_env(
            cache_path,
            enabled_env=cache_spec.cache_env,
            path_env=cache_spec.cache_path_env,
        ),
    )


def test_markdown_reference_labels_preflight_matches_runtime_extra_inputs(tmp_path: Path) -> None:
    doc = tmp_path / 'docs/guide.md'
    policy_path = tmp_path / reference_label_validation.REFERENCE_LABEL_POLICY_PATH
    doc.parent.mkdir(parents=True)
    policy_path.parent.mkdir(parents=True)
    doc.write_text('# Guide\n', encoding='utf-8')
    policy_path.write_text(
        '\n'.join(
            [
                '[reference_labels]',
                'generic_labels = ["source"]',
                'suggested_role_labels = ["authority"]',
                'archive_path_segments = ["archive"]',
                '',
            ]
        ),
        encoding='utf-8',
    )
    cache_spec = markdown_cache.cache_spec_for_key(markdown_cache.KEY_MARKDOWN_REFERENCE_LABELS)
    assert cache_spec is not None
    selected_paths = scan_runtime.selected_markdown_paths((), root=tmp_path)
    fingerprint = markdown_cache.compute_markdown_check_fingerprint(
        tmp_path,
        key=cache_spec.key,
        selected_paths=selected_paths,
        extra_input_paths=(
            Path(reference_label_validation.__file__).resolve(),
            reference_label_validation.REFERENCE_LABEL_POLICY_PATH,
        ),
    )
    cache_path = tmp_path / 'markdown_reference_labels.json'
    write_preflight_cache_hit(
        cache_path,
        version=cache_spec.version,
        key=cache_spec.key,
        fingerprint=str(fingerprint),
    )

    assert module.markdown_reference_labels_preflight_cache_hit(
        tmp_path,
        {'command': ['di-effect', 'docs', 'check', 'content', 'reference-labels']},
        preflight_cache_env(
            cache_path,
            enabled_env=cache_spec.cache_env,
            path_env=cache_spec.cache_path_env,
        ),
    )


def test_markdown_structure_preflight_miss_when_cache_disabled(tmp_path: Path) -> None:
    doc = tmp_path / 'docs/guide.md'
    doc.parent.mkdir(parents=True)
    doc.write_text('# Guide\n', encoding='utf-8')

    assert not module.markdown_structure_preflight_cache_hit(
        tmp_path,
        {'command': ['di-effect', 'docs', 'check', 'content', 'markdown-structure']},
        {},
    )
