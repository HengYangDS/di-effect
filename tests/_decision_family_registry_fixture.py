"""Shared fixtures for decision-family registry tests."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from tests._json import write_json_mapping_file
from tests._toml import write_toml_text_file

# ============================================================================
# Test Data
# ============================================================================

_REGISTRY_TEXT = (
    """
schema_version = 1

[[families]]
id = "adr"
prefix = "ADR"
root = "docs/decisions/adr"
accepted_root = "docs/decisions/adr/accepted"
archive_root = "docs/decisions/adr/archive"
readme_path = "docs/decisions/adr/README.md"
index_path = "docs/decisions/adr/adr-index.md"
dependency_map_path = "docs/decisions/adr/adr-dependency-map.md"
code_links_path = "docs/decisions/adr/adr-code-links.md"
template_root = "docs/decisions/adr/templates"
template_path = "docs/decisions/adr/templates/adr-template.md"
authority_surface = "Architecture authority"
authority_boundary = "Architecture invariants and runtime contracts."
index_replace_after = "## Index\\n"
index_insert_before = "---\\n\\n## Reading Order"
dependency_map_replace_after = "By ADR:\\n"
dependency_map_insert_before = "[registry-policy-registry-config]:"
required_fields = ["Decision Makers", "Priority", "Status", "Decision Date", "Decision Version", "Decision Change Date", "Record Review Date", "Scope", "Constraints", "Reference map"]
metadata_field_order = ["Decision Makers", "Priority", "Status", "Decision Date", "Decision Version", "Decision Change Date", "Record Review Date", "Supersedes", "Superseded By", "Scope", "Constraints", "Reference map"]
authority_terms = ["architecture", "runtime", "package", "kernel", "contract"]
forbidden_fields = []
cross_family_reference_roles = ["constrains", "depends-on", "governs", "implements", "references", "supersedes"]

[[families]]
id = "dec"
prefix = "DEC"
root = "docs/decisions/dec"
accepted_root = "docs/decisions/dec/accepted"
archive_root = "docs/decisions/dec/archive"
readme_path = "docs/decisions/dec/README.md"
index_path = "docs/decisions/dec/dec-index.md"
dependency_map_path = "docs/decisions/dec/dec-dependency-map.md"
code_links_path = "docs/decisions/dec/dec-code-links.md"
template_root = "docs/decisions/dec/templates"
template_path = "docs/decisions/dec/templates/dec-template.md"
authority_surface = "Tooling and process authority"
authority_boundary = "Tooling, process, projection, and command-plane choices."
index_replace_after = "## Index\\n"
index_insert_before = "---\\n\\n## Reading Order"
dependency_map_replace_after = "## Reference Map\\n"
dependency_map_insert_before = "---\\n\\n## Maintenance Notes"
required_fields = ["Decision Makers", "Status", "Decision Date", "Decision Version", "Decision Change Date", "Record Review Date", "Scope", "Reference map"]
metadata_field_order = ["Decision Makers", "Status", "Decision Date", "Decision Version", "Decision Change Date", "Record Review Date", "Supersedes", "Superseded By", "Scope", "Reference map"]
authority_terms = ["tooling", "process", "governance", "workflow", "registry"]
forbidden_fields = ["Priority", "Constraints"]
cross_family_reference_roles = ["constrains", "depends-on", "governs", "implements", "references", "supersedes"]
""".strip()
    + '\n'
)
_DECISION_FAMILY_REGISTRY_SCHEMA = {
    '$schema': 'https://json-schema.org/draft/2020-12/schema',
    'additionalProperties': False,
    'properties': {
        'families': {
            'items': {
                'additionalProperties': True,
                'required': [
                    'id',
                    'prefix',
                    'root',
                    'accepted_root',
                    'archive_root',
                    'readme_path',
                    'index_path',
                    'dependency_map_path',
                    'code_links_path',
                    'template_root',
                    'template_path',
                    'authority_surface',
                    'authority_boundary',
                    'index_replace_after',
                    'index_insert_before',
                    'dependency_map_replace_after',
                    'dependency_map_insert_before',
                    'required_fields',
                    'metadata_field_order',
                    'authority_terms',
                    'forbidden_fields',
                    'cross_family_reference_roles',
                ],
                'type': 'object',
            },
            'minItems': 2,
            'type': 'array',
        },
        'schema_version': {'const': 1},
    },
    'required': ['schema_version', 'families'],
    'type': 'object',
}
_DECISION_RECORD_MANIFEST_SCHEMA = {
    '$schema': 'https://json-schema.org/draft/2020-12/schema',
    'additionalProperties': False,
    'properties': {
        'families': {
            'items': {
                'additionalProperties': True,
                'required': [
                    'id',
                    'prefix',
                    'root',
                    'accepted_root',
                    'archive_root',
                    'readme_path',
                    'index_path',
                    'dependency_map_path',
                    'code_links_path',
                    'records',
                    'template_root',
                    'template_path',
                    'authority_surface',
                    'authority_boundary',
                    'index_replace_after',
                    'index_insert_before',
                    'dependency_map_replace_after',
                    'dependency_map_insert_before',
                    'required_fields',
                    'metadata_field_order',
                    'authority_terms',
                    'forbidden_fields',
                    'cross_family_reference_roles',
                ],
                'type': 'object',
            },
            'minItems': 2,
            'type': 'array',
        },
        'manifest_path': {'const': 'docs/_meta/decision_record_manifest.json'},
        'records': {
            'items': {
                'additionalProperties': True,
                'required': [
                    'id',
                    'family',
                    'prefix',
                    'title',
                    'status',
                    'version',
                    'decision_changed',
                    'record_reviewed',
                    'path',
                ],
                'type': 'object',
            },
            'type': 'array',
        },
        'registry_path': {'const': 'docs/_meta/decision_families.toml'},
        'schema_version': {'const': 1},
    },
    'required': ['schema_version', 'registry_path', 'manifest_path', 'families', 'records'],
    'type': 'object',
}

# ============================================================================
# Public API
# ============================================================================


def seed_decision_family_registry(root: Path) -> None:
    """Write the minimal tracked ADR/DEC family registry used by tmp-repo tests."""
    path = root / 'docs' / '_meta' / 'decision_families.toml'
    write_toml_text_file(path, _REGISTRY_TEXT, ensure_parent=True)
    schema_dir = root / 'resources' / 'schema' / 'docos'
    write_json_mapping_file(
        schema_dir / 'decision-family-registry.schema.json',
        _DECISION_FAMILY_REGISTRY_SCHEMA,
        ensure_parent=True,
    )
    write_json_mapping_file(
        schema_dir / 'decision-record-manifest.schema.json',
        _DECISION_RECORD_MANIFEST_SCHEMA,
        ensure_parent=True,
    )
