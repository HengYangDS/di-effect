"""Tests for markdown reference-label validation."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING
from typing import cast

import pytest

import di_effect_tooling.docs.content.markdown.reference_labels.validation as validation
from di_effect_tooling.docs.content.markdown.reference_labels.validation import (
    REFERENCE_LABEL_POLICY_PATH,
)
from di_effect_tooling.docs.content.markdown.reference_labels.validation import (
    _collect_reference_label_findings,
)
from di_effect_tooling.docs.content.markdown.reference_labels.validation import _fix_hint
from di_effect_tooling.docs.content.markdown.reference_labels.validation import (
    _selected_reference_label_paths,
)
from di_effect_tooling.docs.content.markdown.reference_labels.validation import (
    load_reference_label_policy,
)
from di_effect_tooling.repo.runtime.markdown.reference_labels import CanonicalTargetLabel
from di_effect_tooling.repo.runtime.markdown.reference_labels import ReferenceLabelPolicy
from di_effect_tooling.repo.runtime.markdown.reference_labels import (
    collect_reference_label_line_findings,
)
from tests._toml import write_toml_mapping_text_file

if TYPE_CHECKING:
    from collections.abc import Callable

# ============================================================================
# Tests
# ============================================================================


def _collect_test_line_findings(
    path: Path,
    lines: list[str],
    *,
    policy: ReferenceLabelPolicy | None = None,
    root: Path | None = None,
) -> list[str]:
    active_policy = load_reference_label_policy() if policy is None else policy
    return collect_reference_label_line_findings(path, lines, policy=active_policy, root=root)


def test_collect_line_findings_rejects_generic_source_link_label(tmp_path: Path) -> None:
    path = tmp_path / 'guide.md'
    lines = ['Use ([source][ref-1]) for the implementation.']

    findings = _collect_test_line_findings(path, lines)

    assert findings == [f'{path}:1: replace generic link label "source"']


def test_collect_reference_label_line_findings_reuses_line_validator(tmp_path: Path) -> None:
    path = tmp_path / 'guide.md'
    lines = ['Use ([source][ref-1]) for the implementation.']

    findings = _collect_test_line_findings(path, lines)

    assert findings == [f'{path}:1: replace generic link label "source"']


def test_collect_line_findings_rejects_generic_reference_link_label(tmp_path: Path) -> None:
    path = tmp_path / 'guide.md'
    lines = ['Use ([reference][ref-1]) for the target.']

    findings = _collect_test_line_findings(path, lines)

    assert findings == [f'{path}:1: replace generic link label "reference"']


def test_collect_line_findings_rejects_generic_inline_provenance_label(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'guide.md'
    lines = [
        'Template drift check source: '
        '[`ci/templates.py`](../packages/tooling/repo/ci/templates.py).'
    ]

    findings = _collect_test_line_findings(path, lines)

    assert findings == [
        f'{path}:1: replace generic provenance label "source:" with a semantic role label',
    ]


def test_collect_line_findings_rejects_generic_continuation_provenance_label(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'guide.md'
    lines = [
        '- Hosted template sync source:\n',
        '  [`ci/templates.py`][implementation-templates]\n',
    ]

    findings = _collect_test_line_findings(path, lines)

    assert findings == [
        f'{path}:1: replace generic provenance label "source:" with a semantic role label',
    ]


def test_collect_line_findings_accepts_semantic_role_labels(tmp_path: Path) -> None:
    path = tmp_path / 'guide.md'
    lines = [
        'Use ([implementation][ref-1]) for code.',
        'Use ([proof][ref-2]) for tests.',
        'Use ([authority][ref-3]) for decisions.',
        'Use [SSOT Reference Map][ref-4] for the owner map.',
        'Template drift check implementation: '
        '[`ci/templates.py`](../packages/tooling/repo/ci/templates.py).',
    ]

    findings = _collect_test_line_findings(path, lines)

    assert findings == []


def test_collect_line_findings_rejects_generic_reference_keys_in_semantic_paths(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'rules' / 'example.md'
    lines = [
        'Use [Runbook][ref-1] for proof.\n',
        '\n',
        '[ref-1]: ../docs/runbook.md\n',
    ]
    policy = ReferenceLabelPolicy(
        generic_labels=frozenset({'source'}),
        suggested_role_labels=('authority',),
        archive_path_segments=frozenset({'archive'}),
        generic_definition_label_patterns=(re.compile(r'^ref-[0-9]+$'),),
        semantic_definition_label_path_globs=('rules/**/*.md',),
        semantic_definition_label_prefixes=('runbook',),
    )

    findings = _collect_test_line_findings(path, lines, policy=policy, root=tmp_path)

    assert findings == [
        f'{path}:1: replace generic reference key "ref-1"',
        f'{path}:3: replace generic reference key "ref-1"',
    ]


def test_collect_line_findings_allows_generic_reference_keys_outside_semantic_paths(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'docs' / 'example.md'
    lines = ['Use [Runbook][ref-1] for proof.\n', '[ref-1]: runbook.md\n']
    policy = ReferenceLabelPolicy(
        generic_labels=frozenset({'source'}),
        suggested_role_labels=('authority',),
        archive_path_segments=frozenset({'archive'}),
        generic_definition_label_patterns=(re.compile(r'^ref-[0-9]+$'),),
        semantic_definition_label_path_globs=('rules/**/*.md',),
        semantic_definition_label_prefixes=('runbook',),
    )

    findings = _collect_test_line_findings(path, lines, policy=policy, root=tmp_path)

    assert findings == []


def test_collect_line_findings_rejects_unqualified_reference_keys_in_semantic_paths(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'rules' / 'example.md'
    lines = [
        'Use [Policy][policy] for placement.\n',
        '\n',
        '[policy]: ../.config/tooling/repo/policy.toml\n',
    ]
    policy = ReferenceLabelPolicy(
        generic_labels=frozenset({'source'}),
        suggested_role_labels=('authority',),
        archive_path_segments=frozenset({'archive'}),
        generic_definition_label_patterns=(re.compile(r'^ref-[0-9]+$'),),
        semantic_definition_label_path_globs=('rules/**/*.md',),
        semantic_definition_label_prefixes=('policy', 'runbook'),
    )

    findings = _collect_test_line_findings(path, lines, policy=policy, root=tmp_path)

    assert findings == [
        f'{path}:1: replace non-semantic reference key "policy" with "<prefix>-<meaning>"',
        f'{path}:3: replace non-semantic reference key "policy" with "<prefix>-<meaning>"',
    ]


def test_collect_line_findings_applies_prefix_taxonomy_without_generic_patterns(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'rules' / 'example.md'
    lines = [
        'Use [Policy][policy] for placement.\n',
        'Use [Runbook][runbook-policy-gates] for proof.\n',
    ]
    policy = ReferenceLabelPolicy(
        generic_labels=frozenset({'source'}),
        suggested_role_labels=('authority',),
        archive_path_segments=frozenset({'archive'}),
        semantic_definition_label_path_globs=('rules/**/*.md',),
        semantic_definition_label_prefixes=('policy', 'runbook'),
    )

    findings = _collect_test_line_findings(path, lines, policy=policy, root=tmp_path)

    assert findings == [
        f'{path}:1: replace non-semantic reference key "policy" with "<prefix>-<meaning>"',
    ]


def test_collect_line_findings_accepts_prefix_qualified_reference_keys_in_semantic_paths(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'rules' / 'example.md'
    lines = [
        'Use [Policy][policy-agent-guide-contract] for placement.\n',
        '\n',
        '[policy-agent-guide-contract]: ../.config/tooling/repo/policy.toml\n',
    ]
    policy = ReferenceLabelPolicy(
        generic_labels=frozenset({'source'}),
        suggested_role_labels=('authority',),
        archive_path_segments=frozenset({'archive'}),
        generic_definition_label_patterns=(re.compile(r'^ref-[0-9]+$'),),
        semantic_definition_label_path_globs=('rules/**/*.md',),
        semantic_definition_label_prefixes=('policy', 'runbook'),
    )

    findings = _collect_test_line_findings(path, lines, policy=policy, root=tmp_path)

    assert findings == []


def test_collect_line_findings_rejects_noncanonical_target_label(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'rules' / 'example.md'
    lines = ['Use [system/tao.md](../system/tao.md) for judgment.\n']
    policy = ReferenceLabelPolicy(
        generic_labels=frozenset({'source'}),
        suggested_role_labels=('authority',),
        archive_path_segments=frozenset({'archive'}),
        canonical_target_label_path_globs=('rules/**/*.md',),
        canonical_target_labels=(
            CanonicalTargetLabel(
                target_path='system/tao.md',
                labels=('Tao source text',),
            ),
        ),
    )

    findings = _collect_test_line_findings(path, lines, policy=policy, root=tmp_path)

    assert findings == [
        f'{path}:1: replace link label "system/tao.md" for target "system/tao.md" '
        'with "Tao source text"',
    ]


def test_collect_line_findings_checks_reference_style_target_labels(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'rules' / 'example.md'
    lines = [
        'Use [rules/README.md][policy-rules] for placement.\n',
        '\n',
        '[policy-rules]: README.md\n',
    ]
    policy = ReferenceLabelPolicy(
        generic_labels=frozenset({'source'}),
        suggested_role_labels=('authority',),
        archive_path_segments=frozenset({'archive'}),
        canonical_target_label_path_globs=('rules/**/*.md',),
        canonical_target_labels=(
            CanonicalTargetLabel(
                target_path='rules/README.md',
                labels=('Rules System',),
            ),
        ),
    )

    findings = _collect_test_line_findings(path, lines, policy=policy, root=tmp_path)

    assert findings == [
        f'{path}:1: replace link label "rules/readme.md" for target "rules/README.md" '
        'with "Rules System"',
    ]


def test_collect_line_findings_keeps_canonical_target_scope_bounded(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'docs' / 'example.md'
    lines = ['Use [system/tao.md](../system/tao.md) for judgment.\n']
    policy = ReferenceLabelPolicy(
        generic_labels=frozenset({'source'}),
        suggested_role_labels=('authority',),
        archive_path_segments=frozenset({'archive'}),
        canonical_target_label_path_globs=('rules/**/*.md',),
        canonical_target_labels=(
            CanonicalTargetLabel(
                target_path='system/tao.md',
                labels=('Tao source text',),
            ),
        ),
    )

    findings = _collect_test_line_findings(path, lines, policy=policy, root=tmp_path)

    assert findings == []


def test_collect_line_findings_allows_anchor_specific_labels(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'rules' / 'example.md'
    lines = ['Use [Coverage Contract](README.md#coverage-contract) for rule closure.\n']
    policy = ReferenceLabelPolicy(
        generic_labels=frozenset({'source'}),
        suggested_role_labels=('authority',),
        archive_path_segments=frozenset({'archive'}),
        canonical_target_label_path_globs=('rules/**/*.md',),
        canonical_target_labels=(
            CanonicalTargetLabel(
                target_path='rules/README.md',
                labels=('Rules System',),
            ),
        ),
    )

    findings = _collect_test_line_findings(path, lines, policy=policy, root=tmp_path)

    assert findings == []


def test_default_policy_rejects_raw_machine_authority_target_labels() -> None:
    root = Path.cwd()
    path = root / 'AGENTS.md'
    lines = [
        '- Machine-readable agent manifest: '
        '[docs/_meta/agent_manifest.json](docs/_meta/agent_manifest.json)\n',
        '- Active directive payload: '
        '[docs/_meta/agent_directives/command_plane_convergence.json]'
        '[directive-command-plane]\n',
        '\n',
        '[directive-command-plane]: docs/_meta/agent_directives/command_plane_convergence.json\n',
    ]

    findings = _collect_test_line_findings(
        path,
        lines,
        policy=load_reference_label_policy(root),
        root=root,
    )

    assert findings == [
        f'{path}:1: replace link label "docs/_meta/agent_manifest.json" for target '
        '"docs/_meta/agent_manifest.json" with "agent manifest"',
        f'{path}:2: replace link label '
        '"docs/_meta/agent_directives/command_plane_convergence.json" for target '
        '"docs/_meta/agent_directives/command_plane_convergence.json" with '
        '"command-plane directive JSON"',
    ]


def test_default_policy_rejects_generic_keys_on_active_repository_surfaces() -> None:
    policy = load_reference_label_policy()
    root = Path.cwd()
    rel_paths = (
        'README.md',
        '.config/README.md',
        '.config/ci/README.md',
        'docs/README.md',
        'docs/guides/reference/documentation-style-guide.md',
        'examples/index.md',
        'examples/reference.md',
        'openspec/changes/README.md',
        'openspec/specs/document-lifecycle/spec.md',
        'packages/di-effect-core/README.md',
        'packages/README.md',
        'skills/di-effect-quality-gate-triage/SKILL.md',
        'tools/mcp/README.md',
        'tools/README.md',
    )

    findings = [
        finding
        for rel_path in rel_paths
        for finding in _collect_test_line_findings(
            root / rel_path,
            [
                'Use [Target][ref-1] for proof.\n',
                '\n',
                '[ref-1]: target.md\n',
            ],
            policy=policy,
            root=root,
        )
    ]

    assert findings == [
        finding
        for rel_path in rel_paths
        for finding in (
            f'{root / rel_path}:1: replace generic reference key "ref-1"',
            f'{root / rel_path}:3: replace generic reference key "ref-1"',
        )
    ]


def test_collect_line_findings_ignores_domain_source_words_and_fences(tmp_path: Path) -> None:
    path = tmp_path / 'guide.md'
    lines = [
        'Treat Tao as the source of truth.',
        'Classify the observed signal source: remote GitLab pipeline.',
        '- **Reference map**: [Guide Index](README.md)',
        'The literal `([source][ref-*])` demonstrates the rejected pattern.',
        'The literal `([reference][ref-*])` demonstrates another rejected pattern.',
        '```markdown',
        '([source][ref-1])',
        '([reference][ref-2])',
        'source: [`target.py`](target.py)',
        '```',
        '    def __init__(self, source: object) -> None:',
        'Configure `--source-provider` when needed.',
    ]

    findings = _collect_test_line_findings(path, lines)

    assert findings == []


def test_collect_reference_label_findings_skips_archive_paths(tmp_path: Path) -> None:
    path = tmp_path / 'docs' / 'decisions' / 'dec' / 'archive' / 'record.md'
    path.parent.mkdir(parents=True)
    path.write_text('Historical ([source][ref-1]) link.\n', encoding='utf-8')

    default_findings = _collect_reference_label_findings([path])
    explicit_archive_findings = _collect_reference_label_findings([path], include_archive=True)

    assert default_findings == []
    assert explicit_archive_findings == [f'{path}:1: replace generic link label "source"']


def test_reference_label_policy_loads_native_markdown_policy(tmp_path: Path) -> None:
    policy_path = tmp_path / '.config' / 'tooling' / 'repo' / 'doc_native_markdown.toml'
    policy_path.parent.mkdir(parents=True)
    write_toml_mapping_text_file(
        policy_path,
        '[reference_labels]\ngeneric_labels = ["placeholder"]\ngeneric_definition_label_patterns = ["^ref-[0-9]+$"]\nsemantic_definition_label_path_globs = ["rules/**/*.md"]\nsemantic_definition_label_prefixes = ["authority", "proof"]\ncanonical_target_label_path_globs = ["rules/**/*.md"]\nsuggested_role_labels = ["authority", "proof"]\narchive_path_segments = ["records"]\n[[reference_labels.canonical_target_labels]]\ntarget = "system/tao.md"\nlabels = ["Tao source text"]\n'
        '\n',
    )
    policy = load_reference_label_policy(tmp_path)
    findings = _collect_test_line_findings(
        tmp_path / 'guide.md',
        ['Use ([placeholder][ref-1]) for the target.'],
        policy=policy,
    )
    archived_path = tmp_path / 'docs' / 'records' / 'old.md'
    archived_path.parent.mkdir(parents=True)
    archived_path.write_text('Historical ([placeholder][ref-1]) link.\n', encoding='utf-8')

    assert policy.generic_labels == frozenset({'placeholder'})
    assert policy.generic_definition_label_patterns[0].pattern == '^ref-[0-9]+$'
    assert policy.semantic_definition_label_path_globs == ('rules/**/*.md',)
    assert policy.semantic_definition_label_prefixes == ('authority', 'proof')
    assert policy.canonical_target_label_path_globs == ('rules/**/*.md',)
    assert policy.canonical_target_labels == (
        CanonicalTargetLabel(target_path='system/tao.md', labels=('Tao source text',)),
    )
    assert 'authority, proof' in _fix_hint(policy)
    assert findings == [f'{tmp_path / "guide.md"}:1: replace generic link label "placeholder"']
    assert _collect_reference_label_findings([archived_path], policy=policy) == []


def test_run_includes_reference_label_policy_in_cache_fingerprint(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    policy_path = tmp_path / REFERENCE_LABEL_POLICY_PATH
    policy_path.parent.mkdir(parents=True)
    write_toml_mapping_text_file(
        policy_path,
        '[reference_labels]\ngeneric_labels = ["source"]\ngeneric_definition_label_patterns = ["^ref-[0-9]+$"]\nsemantic_definition_label_path_globs = ["rules/**/*.md"]\nsemantic_definition_label_prefixes = ["authority"]\nsuggested_role_labels = ["authority"]\narchive_path_segments = ["archive"]\n'
        '\n',
    )
    captured: dict[str, object] = {}

    def fake_fingerprint(*_args: object, **kwargs: object) -> str:
        captured['extra_input_paths'] = kwargs['extra_input_paths']
        return 'fingerprint'

    def fake_issue_check(**kwargs: object) -> int:
        fingerprint_provider = cast('Callable[[], str]', kwargs['fingerprint_provider'])
        collect_issues = cast('Callable[[], list[str]]', kwargs['collect_issues'])
        fingerprint_provider()
        assert collect_issues() == []
        captured['hint'] = kwargs['hint']
        return 0

    monkeypatch.setattr(validation, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        validation.markdown_check_cache,
        'compute_markdown_check_fingerprint',
        fake_fingerprint,
    )
    monkeypatch.setattr(validation, 'run_fingerprint_issue_check', fake_issue_check)
    result = validation.run(SimpleNamespace(paths=None, cache=True, cache_path=None))

    assert result == 0
    extra_input_paths = captured['extra_input_paths']
    assert isinstance(extra_input_paths, tuple)
    assert REFERENCE_LABEL_POLICY_PATH in extra_input_paths
    assert 'authority' in str(captured['hint'])


def test_default_selection_scans_live_governed_markdown_outside_docs(
    tmp_path: Path,
) -> None:
    docs_path = tmp_path / 'docs' / 'guide.md'
    examples_path = tmp_path / 'examples' / 'index.md'
    specs_path = tmp_path / 'openspec' / 'specs' / 'proof' / 'spec.md'
    archive_path = tmp_path / 'openspec' / 'changes' / 'archive' / 'old' / 'spec.md'
    docs_path.parent.mkdir(parents=True)
    examples_path.parent.mkdir(parents=True)
    specs_path.parent.mkdir(parents=True)
    archive_path.parent.mkdir(parents=True)
    docs_path.write_text('Docs ([source][ref-1]) link.\n', encoding='utf-8')
    examples_path.write_text('Example ([source][ref-4]) link.\n', encoding='utf-8')
    specs_path.write_text('Spec ([source][ref-2]) link.\n', encoding='utf-8')
    archive_path.write_text('Archive ([source][ref-3]) link.\n', encoding='utf-8')

    selected_paths = _selected_reference_label_paths(None, root=tmp_path)
    findings = _collect_reference_label_findings(selected_paths, root=tmp_path)

    assert findings == [
        f'{docs_path}:1: replace generic link label "source"',
        f'{docs_path}:1: replace generic reference key "ref-1"',
        f'{examples_path}:1: replace generic link label "source"',
        f'{examples_path}:1: replace generic reference key "ref-4"',
        f'{specs_path}:1: replace generic link label "source"',
        f'{specs_path}:1: replace generic reference key "ref-2"',
    ]
