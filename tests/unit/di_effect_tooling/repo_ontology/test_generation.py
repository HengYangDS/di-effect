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
    return cast(Mapping[str, object], payload['summary'])


def _write_repo_meta_fixture(root: Path) -> None:
    write_text_fixture(
        root / repo_ontology_constants.REPO_ASSET_KINDS_PATH,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-03-26"',
                'status = "active"',
                'description = "Asset kinds."',
                '',
                '[[kind]]',
                'name = "Capability"',
                'id_prefix = "cap"',
                'default_plane = "truth"',
                'default_authority = "canonical"',
                'description = "Capability truth."',
                'canonical_roots = ["openspec/specs"]',
                '',
                '[[kind]]',
                'name = "Policy"',
                'id_prefix = "pol"',
                'default_plane = "rule"',
                'default_authority = "canonical"',
                'description = "Policies."',
                'canonical_roots = [".config/tooling/repo"]',
                '',
                '[[kind]]',
                'name = "Assembly"',
                'id_prefix = "pkg"',
                'default_plane = "realization"',
                'default_authority = "canonical"',
                'description = "Assemblies."',
                'canonical_roots = ["packages"]',
                '',
                '[[kind]]',
                'name = "GeneratedView"',
                'id_prefix = "view"',
                'default_plane = "realization"',
                'default_authority = "derived"',
                'description = "Generated views."',
                'canonical_roots = ["docs/_generated", "var/artifacts"]',
                '',
                '[[kind]]',
                'name = "ProofSet"',
                'id_prefix = "prf"',
                'default_plane = "proof"',
                'default_authority = "canonical"',
                'description = "Proof sets."',
                'canonical_roots = ["tests"]',
                '',
                '[[kind]]',
                'name = "StateStream"',
                'id_prefix = "st"',
                'default_plane = "state"',
                'default_authority = "canonical"',
                'description = "State."',
                'canonical_roots = ["var"]',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        root / repo_ontology_constants.REPO_RELATION_TYPES_PATH,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-03-26"',
                'status = "active"',
                'description = "Relation types."',
                '',
                '[[relation]]',
                'name = "defines"',
                'description = "Defines target."',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        root / repo_ontology_constants.REPO_SURFACE_ROLES_PATH,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-03-26"',
                'status = "active"',
                'description = "Surface roles."',
                '',
                '[coverage_taxonomy]',
                'contract_kinds = ["capability_truth", "package_policy", "projection_policy", "proof_policy", "repo_meta", "state_record"]',
                'evidence_kinds = ["artifact_gate"]',
                'transition_kinds = ["projection_transition", "proof_transition", "realization_transition", "rule_transition", "state_transition", "truth_transition"]',
                'stop_kinds = ["projection_drift"]',
                '',
                '[[surface]]',
                'path = "openspec/specs"',
                'plane = "truth"',
                'role = "capability_truth"',
                'primary_asset_kind = "Capability"',
                'notes = "Truth."',
                '',
                '[[surface]]',
                'path = ".config/tooling/repo/meta"',
                'plane = "rule"',
                'role = "repo_meta_control"',
                'primary_asset_kind = "Policy"',
                'notes = "Rule."',
                '',
                '[[surface]]',
                'path = "packages"',
                'plane = "realization"',
                'role = "assemblies"',
                'primary_asset_kind = "Assembly"',
                'notes = "Assemblies."',
                '',
                '[[surface]]',
                'path = "docs/_generated"',
                'plane = "realization"',
                'role = "generated_views"',
                'primary_asset_kind = "GeneratedView"',
                'notes = "Generated docs."',
                '',
                '[[surface]]',
                'path = "tests"',
                'plane = "proof"',
                'role = "proof_sets"',
                'primary_asset_kind = "ProofSet"',
                'notes = "Proof."',
                '',
                '[[surface]]',
                'path = "var"',
                'plane = "state"',
                'role = "runtime_state"',
                'primary_asset_kind = "StateStream"',
                'notes = "State."',
                '',
                '[[coverage]]',
                'surface_path = "openspec/specs"',
                'subject = "repo.capability"',
                'contracts = ["openspec/specs"]',
                'contract_kinds = ["capability_truth"]',
                'transition = "fixture edit -> ontology validation"',
                'transition_kind = "truth_transition"',
                'evidence = ["fixture proof"]',
                'evidence_kinds = ["artifact_gate"]',
                'stop = "fixture drift"',
                'stop_kind = "projection_drift"',
                '',
                '[[coverage]]',
                'surface_path = ".config/tooling/repo/meta"',
                'subject = "repo.policy"',
                'contracts = [".config/tooling/repo/meta"]',
                'contract_kinds = ["repo_meta"]',
                'transition = "fixture edit -> ontology validation"',
                'transition_kind = "rule_transition"',
                'evidence = ["fixture proof"]',
                'evidence_kinds = ["artifact_gate"]',
                'stop = "fixture drift"',
                'stop_kind = "projection_drift"',
                '',
                '[[coverage]]',
                'surface_path = "packages"',
                'subject = "repo.capability"',
                'contracts = ["packages"]',
                'contract_kinds = ["package_policy"]',
                'transition = "fixture edit -> ontology validation"',
                'transition_kind = "realization_transition"',
                'evidence = ["fixture proof"]',
                'evidence_kinds = ["artifact_gate"]',
                'stop = "fixture drift"',
                'stop_kind = "projection_drift"',
                '',
                '[[coverage]]',
                'surface_path = "docs/_generated"',
                'subject = "repo.docs"',
                'contracts = ["docs/_generated"]',
                'contract_kinds = ["projection_policy"]',
                'transition = "fixture edit -> ontology validation"',
                'transition_kind = "projection_transition"',
                'evidence = ["fixture proof"]',
                'evidence_kinds = ["artifact_gate"]',
                'stop = "fixture drift"',
                'stop_kind = "projection_drift"',
                '',
                '[[coverage]]',
                'surface_path = "tests"',
                'subject = "repo.proof"',
                'contracts = ["tests"]',
                'contract_kinds = ["proof_policy"]',
                'transition = "fixture edit -> ontology validation"',
                'transition_kind = "proof_transition"',
                'evidence = ["fixture proof"]',
                'evidence_kinds = ["artifact_gate"]',
                'stop = "fixture drift"',
                'stop_kind = "projection_drift"',
                '',
                '[[coverage]]',
                'surface_path = "var"',
                'subject = "repo.runtime"',
                'contracts = ["var"]',
                'contract_kinds = ["state_record"]',
                'transition = "fixture edit -> ontology validation"',
                'transition_kind = "state_transition"',
                'evidence = ["fixture proof"]',
                'evidence_kinds = ["artifact_gate"]',
                'stop = "fixture drift"',
                'stop_kind = "projection_drift"',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        root / repo_ontology_constants.REPO_PROJECTION_CONTRACTS_PATH,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-03-26"',
                'status = "active"',
                'description = "Projection contracts."',
                '',
                '[[projection]]',
                'name = "architecture_views"',
                'owner = "architecture-committee"',
                'canonical_inputs = [".config/tooling/repo/meta", "openspec/specs"]',
                'outputs = ["docs/_generated", "var/artifacts"]',
                'authority = "derived"',
                'rule = "Derived views only."',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        root / repo_ontology_constants.REPO_AUTHORITY_CONTRACTS_PATH,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-04-01"',
                'status = "active"',
                'description = "Authority contracts."',
                '',
                '[[authority]]',
                'name = "repo_meta.principles"',
                'owner = "architecture-committee"',
                'owner_path = ".config/tooling/repo/meta/principles.toml"',
                'realization_paths = []',
                'derived_paths = ["docs/_generated/repo_ontology_summary.md"]',
                'exception_policy = "central_registry_only"',
                'notes = "Principles authority."',
            ]
        )
        + '\n',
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
