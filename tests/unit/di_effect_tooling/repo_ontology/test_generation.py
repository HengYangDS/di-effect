"""Tests for RepoOS generation runtime."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path
from typing import cast

import pytest

import di_effect_tooling.repo.repo_ontology.generation as generation_module
import di_effect_tooling.repo.repo_ontology.model.constants as repo_ontology_constants
from tests._factories import write_text_fixture
from tests._json import write_json_mapping_file

# ============================================================================
# Private Helpers
# ============================================================================

_GENERATED_AT_UTC = '2026-06-06T00:00:00Z'


def _build_payload(root: Path) -> dict[str, object]:
    return generation_module.build_repo_ontology_payload(
        root,
        generated_at_utc=_GENERATED_AT_UTC,
    )


def _payload_summary(payload: Mapping[str, object]) -> Mapping[str, object]:
    return cast('Mapping[str, object]', payload['summary'])


def _write_repo_meta_fixture(root: Path) -> None:
    write_text_fixture(
        root / repo_ontology_constants.REPO_ASSET_KINDS_PATH,
        '[meta]\nversion = 1\nowner = "architecture-committee"\nupdated = "2026-03-26"\nstatus = "active"\ndescription = "Asset kinds."\n\n[[kind]]\nname = "Capability"\nid_prefix = "cap"\ndefault_plane = "truth"\ndefault_authority = "canonical"\ndescription = "Capability truth."\ncanonical_roots = ["openspec/specs"]\n\n[[kind]]\nname = "Policy"\nid_prefix = "pol"\ndefault_plane = "rule"\ndefault_authority = "canonical"\ndescription = "Policies."\ncanonical_roots = [".config/tooling/repo"]\n\n[[kind]]\nname = "Assembly"\nid_prefix = "pkg"\ndefault_plane = "realization"\ndefault_authority = "canonical"\ndescription = "Assemblies."\ncanonical_roots = ["packages"]\n\n[[kind]]\nname = "GeneratedView"\nid_prefix = "view"\ndefault_plane = "realization"\ndefault_authority = "derived"\ndescription = "Generated views."\ncanonical_roots = ["docs/_generated", "var/artifacts"]\n\n[[kind]]\nname = "ProofSet"\nid_prefix = "prf"\ndefault_plane = "proof"\ndefault_authority = "canonical"\ndescription = "Proof sets."\ncanonical_roots = ["tests"]\n\n[[kind]]\nname = "StateStream"\nid_prefix = "st"\ndefault_plane = "state"\ndefault_authority = "canonical"\ndescription = "State."\ncanonical_roots = ["var"]'
        '\n',
    )
    write_text_fixture(
        root / repo_ontology_constants.REPO_RELATION_TYPES_PATH,
        '[meta]\nversion = 1\nowner = "architecture-committee"\nupdated = "2026-03-26"\nstatus = "active"\ndescription = "Relation types."\n\n[[relation]]\nname = "defines"\ndescription = "Defines target."'
        '\n',
    )
    write_text_fixture(
        root / repo_ontology_constants.REPO_SURFACE_ROLES_PATH,
        '[meta]\nversion = 1\nowner = "architecture-committee"\nupdated = "2026-03-26"\nstatus = "active"\ndescription = "Surface roles."\n\n[coverage_taxonomy]\ncontract_kinds = ["capability_truth", "package_policy", "projection_policy", "proof_policy", "repo_meta", "state_record"]\nevidence_kinds = ["artifact_gate"]\ntransition_kinds = ["projection_transition", "proof_transition", "realization_transition", "rule_transition", "state_transition", "truth_transition"]\nstop_kinds = ["projection_drift"]\n\n[[surface]]\npath = "openspec/specs"\nplane = "truth"\nrole = "capability_truth"\nprimary_asset_kind = "Capability"\nnotes = "Truth."\n\n[[surface]]\npath = ".config/tooling/repo/meta"\nplane = "rule"\nrole = "repo_meta_control"\nprimary_asset_kind = "Policy"\nnotes = "Rule."\n\n[[surface]]\npath = "packages"\nplane = "realization"\nrole = "assemblies"\nprimary_asset_kind = "Assembly"\nnotes = "Assemblies."\n\n[[surface]]\npath = "docs/_generated"\nplane = "realization"\nrole = "generated_views"\nprimary_asset_kind = "GeneratedView"\nnotes = "Generated docs."\n\n[[surface]]\npath = "tests"\nplane = "proof"\nrole = "proof_sets"\nprimary_asset_kind = "ProofSet"\nnotes = "Proof."\n\n[[surface]]\npath = "var"\nplane = "state"\nrole = "runtime_state"\nprimary_asset_kind = "StateStream"\nnotes = "State."\n\n[[coverage]]\nsurface_path = "openspec/specs"\nsubject = "repo.capability"\ncontracts = ["openspec/specs"]\ncontract_kinds = ["capability_truth"]\ntransition = "fixture edit -> ontology validation"\ntransition_kind = "truth_transition"\nevidence = ["fixture proof"]\nevidence_kinds = ["artifact_gate"]\nstop = "fixture drift"\nstop_kind = "projection_drift"\n\n[[coverage]]\nsurface_path = ".config/tooling/repo/meta"\nsubject = "repo.policy"\ncontracts = [".config/tooling/repo/meta"]\ncontract_kinds = ["repo_meta"]\ntransition = "fixture edit -> ontology validation"\ntransition_kind = "rule_transition"\nevidence = ["fixture proof"]\nevidence_kinds = ["artifact_gate"]\nstop = "fixture drift"\nstop_kind = "projection_drift"\n\n[[coverage]]\nsurface_path = "packages"\nsubject = "repo.capability"\ncontracts = ["packages"]\ncontract_kinds = ["package_policy"]\ntransition = "fixture edit -> ontology validation"\ntransition_kind = "realization_transition"\nevidence = ["fixture proof"]\nevidence_kinds = ["artifact_gate"]\nstop = "fixture drift"\nstop_kind = "projection_drift"\n\n[[coverage]]\nsurface_path = "docs/_generated"\nsubject = "repo.docs"\ncontracts = ["docs/_generated"]\ncontract_kinds = ["projection_policy"]\ntransition = "fixture edit -> ontology validation"\ntransition_kind = "projection_transition"\nevidence = ["fixture proof"]\nevidence_kinds = ["artifact_gate"]\nstop = "fixture drift"\nstop_kind = "projection_drift"\n\n[[coverage]]\nsurface_path = "tests"\nsubject = "repo.proof"\ncontracts = ["tests"]\ncontract_kinds = ["proof_policy"]\ntransition = "fixture edit -> ontology validation"\ntransition_kind = "proof_transition"\nevidence = ["fixture proof"]\nevidence_kinds = ["artifact_gate"]\nstop = "fixture drift"\nstop_kind = "projection_drift"\n\n[[coverage]]\nsurface_path = "var"\nsubject = "repo.runtime"\ncontracts = ["var"]\ncontract_kinds = ["state_record"]\ntransition = "fixture edit -> ontology validation"\ntransition_kind = "state_transition"\nevidence = ["fixture proof"]\nevidence_kinds = ["artifact_gate"]\nstop = "fixture drift"\nstop_kind = "projection_drift"'
        '\n',
    )
    write_text_fixture(
        root / repo_ontology_constants.REPO_PROJECTION_CONTRACTS_PATH,
        '[meta]\nversion = 1\nowner = "architecture-committee"\nupdated = "2026-03-26"\nstatus = "active"\ndescription = "Projection contracts."\n\n[[projection]]\nname = "architecture_views"\nowner = "architecture-committee"\ncanonical_inputs = [".config/tooling/repo/meta", "openspec/specs"]\noutputs = ["docs/_generated", "var/artifacts"]\nauthority = "derived"\nrule = "Derived views only."'
        '\n',
    )
    write_text_fixture(
        root / repo_ontology_constants.REPO_AUTHORITY_CONTRACTS_PATH,
        '[meta]\nversion = 1\nowner = "architecture-committee"\nupdated = "2026-04-01"\nstatus = "active"\ndescription = "Authority contracts."\n\n[[authority]]\nname = "repo_meta.principles"\nowner = "architecture-committee"\nowner_path = ".config/tooling/repo/meta/principles.toml"\nrealization_paths = []\nderived_paths = ["docs/_generated/repo_ontology_summary.md"]\nexception_policy = "central_registry_only"\nnotes = "Principles authority."'
        '\n',
    )


# ============================================================================
# Tests
# ============================================================================


def test_build_payload_counts_repo_ontology_sections(tmp_path: Path) -> None:
    _write_repo_meta_fixture(tmp_path)

    payload = _build_payload(tmp_path)
    summary = _payload_summary(payload)

    assert summary['surface_count'] == 6
    assert summary['projection_count'] == 1
    assert summary['authority_count'] == 1
    assert payload['generated_at_utc'] == _GENERATED_AT_UTC
    assert payload['generator'] == 'di_effect_tooling.repo.repo_ontology.generation'


def test_render_markdown_includes_projection_table(tmp_path: Path) -> None:
    _write_repo_meta_fixture(tmp_path)
    payload = _build_payload(tmp_path)

    markdown = generation_module.build_repo_ontology_markdown(  # noqa: SLF001
        payload,
        root=tmp_path,
        output_md=Path('docs/_generated/repo_ontology_summary.md'),
    )

    assert '# Repo Ontology Summary' in markdown
    assert '- Generated at (UTC):' not in markdown
    assert '| `architecture_views` | `derived` |' in markdown
    assert (
        '| `repo_meta.principles` | `.config/tooling/repo/meta/principles.toml` (rule) |'
        in markdown
    )
    assert '| `defines` | Defines target. |' in markdown


def test_check_artifacts_rejects_retired_generated_timestamp_line(tmp_path: Path) -> None:
    _write_repo_meta_fixture(tmp_path)
    payload = _build_payload(tmp_path)
    markdown = generation_module.build_repo_ontology_markdown(  # noqa: SLF001
        payload,
        root=tmp_path,
        output_md=Path('docs/_generated/repo_ontology_summary.md'),
    )
    output_json = tmp_path / 'repo_ontology.json'
    output_md = tmp_path / 'repo_ontology.md'

    write_json_mapping_file(output_json, {}, indent=None)
    output_md.write_text(
        markdown.replace(
            '- Meta root: `.config/tooling/repo/meta`',
            '- Generated at (UTC): 2026-03-05T00:00:00+00:00\n- Meta root: `.config/tooling/repo/meta`',
        ),
        encoding='utf-8',
    )

    assert (
        generation_module.check_repo_ontology_artifacts(  # noqa: SLF001
            payload=payload,
            markdown=markdown,
            output_json=output_json,
            output_md=output_md,
            root=tmp_path,
        )
        == 1
    )


def test_check_artifacts_ignores_missing_default_runtime_json(tmp_path: Path) -> None:
    _write_repo_meta_fixture(tmp_path)
    payload = _build_payload(tmp_path)
    markdown = generation_module.build_repo_ontology_markdown(  # noqa: SLF001
        payload,
        root=tmp_path,
        output_md=Path('docs/_generated/repo_ontology_summary.md'),
    )
    output_md = tmp_path / 'docs/_generated/repo_ontology_summary.md'
    output_md.parent.mkdir(parents=True, exist_ok=True)
    output_md.write_text(markdown, encoding='utf-8')

    assert (
        generation_module.check_repo_ontology_artifacts(  # noqa: SLF001
            payload=payload,
            markdown=markdown,
            output_json=generation_module.REPO_ONTOLOGY_OUTPUT_JSON_PATH,
            output_md=Path('docs/_generated/repo_ontology_summary.md'),
            root=tmp_path,
        )
        == 0
    )


def test_write_artifacts_refreshes_rules_root_surface_coverage_block(tmp_path: Path) -> None:
    _write_repo_meta_fixture(tmp_path)
    rules_path = tmp_path / 'rules' / 'README.md'
    rules_path.parent.mkdir(parents=True)
    rules_path.write_text(
        '# Rules System\n\n'
        '## Coverage Contract\n\n'
        '<!-- repoos:surface-coverage:start -->\n'
        '| stale |\n'
        '<!-- repoos:surface-coverage:end -->\n',
        encoding='utf-8',
    )
    payload = _build_payload(tmp_path)
    markdown = generation_module.build_repo_ontology_markdown(  # noqa: SLF001
        payload,
        root=tmp_path,
        output_md=Path('docs/_generated/repo_ontology_summary.md'),
    )

    generation_module.write_repo_ontology_artifacts(  # noqa: SLF001
        payload=payload,
        markdown=markdown,
        output_json=Path('var/artifacts/repo/repo_ontology.json'),
        output_md=Path('docs/_generated/repo_ontology_summary.md'),
        root=tmp_path,
    )

    rules_text = rules_path.read_text(encoding='utf-8')
    assert '| stale |' not in rules_text
    assert '.config/tooling/repo/meta' in rules_text
    assert 'repo.policy' in rules_text


def test_format_markdown_output_uses_repo_profile(monkeypatch: pytest.MonkeyPatch) -> None:
    root = Path('/repo')
    captured = {}
    payload: dict[str, object] = {'summary': {'surface_count': 6}}

    def _resolve(path: Path) -> object:  # noqa: ANN202
        captured['resolve'] = path
        return path / '.config/lint/markdown'

    def _render(view: object) -> object:  # noqa: ANN202
        captured['payload'] = view
        return 'raw\n'

    def _format(path: Path, content: str, *, config_dir: Path) -> object:  # noqa: ANN202
        captured['path'] = path
        captured['content'] = content
        captured['config_dir'] = config_dir
        return 'formatted\n'

    monkeypatch.setattr(generation_module, 'resolve_mdformat_config_dir', _resolve)
    monkeypatch.setattr(generation_module, 'render_repo_ontology_summary', _render)
    monkeypatch.setattr(generation_module, 'format_markdown', _format)

    result = generation_module.build_repo_ontology_markdown(  # noqa: SLF001
        payload,
        root=root,
        output_md=Path('docs/_generated/repo_ontology_summary.md'),
    )

    assert result == 'formatted\n'
    assert captured == {
        'payload': payload,
        'resolve': root,
        'path': root / 'docs/_generated/repo_ontology_summary.md',
        'content': 'raw\n',
        'config_dir': root / '.config/lint/markdown',
    }


def test_build_markdown_preserves_rendered_output_when_mdformat_runtime_is_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    payload: dict[str, object] = {'summary': {'surface_count': 6}}

    monkeypatch.setattr(generation_module, 'render_repo_ontology_summary', lambda _payload: 'raw\n')
    monkeypatch.setattr(
        generation_module,
        'format_markdown',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            RuntimeError(
                'mdformat runtime is unavailable in the current interpreter '
                '(missing plugin: frontmatter).'
            )
        ),
    )

    result = generation_module.build_repo_ontology_markdown(  # noqa: SLF001
        payload,
        root=Path('/repo'),
        output_md=Path('docs/_generated/repo_ontology_summary.md'),
    )

    assert result == 'raw\n'


def test_write_repo_ontology_artifacts_creates_outputs(tmp_path: Path) -> None:
    _write_repo_meta_fixture(tmp_path)
    payload = _build_payload(tmp_path)
    markdown = generation_module.build_repo_ontology_markdown(  # noqa: SLF001
        payload,
        root=tmp_path,
        output_md=Path('docs/_generated/repo_ontology_summary.md'),
    )
    generation_module.write_repo_ontology_artifacts(  # noqa: SLF001
        payload=payload,
        markdown=markdown,
        output_json=Path('var/artifacts/repo/repo_ontology.json'),
        output_md=Path('docs/_generated/repo_ontology_summary.md'),
        root=tmp_path,
    )
    assert (tmp_path / 'var/artifacts/repo/repo_ontology.json').is_file()
    assert (tmp_path / 'docs/_generated/repo_ontology_summary.md').is_file()
