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
root = "docs/adr"
accepted_root = "docs/adr/accepted"
archive_root = "docs/adr/archive"
readme_path = "docs/adr/README.md"
index_path = "docs/adr/adr-index.md"
dependency_map_path = "docs/adr/adr-dependency-map.md"
code_links_path = "docs/adr/adr-code-links.md"
template_root = "docs/adr/templates"
template_path = "docs/adr/templates/adr-template.md"
authority_surface = "Architecture authority"
authority_boundary = "Architecture invariants and runtime contracts."
index_replace_after = "## Index\\n"
index_insert_before = "---\\n\\n## Reading Order"
dependency_map_replace_after = "By ADR:\\n"
dependency_map_insert_before = "[ref-1]:"
required_fields = ["Decision Makers", "Priority", "Status", "Decision Date", "Decision Version", "Decision Change Date", "Record Review Date", "Scope", "Constraints", "Reference map"]
metadata_field_order = ["Decision Makers", "Priority", "Status", "Decision Date", "Decision Version", "Decision Change Date", "Record Review Date", "Supersedes", "Superseded By", "Scope", "Constraints", "Reference map"]
authority_terms = ["architecture", "runtime", "package", "kernel", "contract"]
forbidden_fields = []
cross_family_reference_roles = ["constrains", "depends-on", "governs", "implements", "references", "supersedes"]

[[families]]
id = "dec"
prefix = "DEC"
root = "docs/dec"
accepted_root = "docs/dec/accepted"
archive_root = "docs/dec/archive"
readme_path = "docs/dec/README.md"
index_path = "docs/dec/dec-index.md"
dependency_map_path = "docs/dec/dec-dependency-map.md"
code_links_path = "docs/dec/dec-code-links.md"
template_root = "docs/dec/templates"
template_path = "docs/dec/templates/dec-template.md"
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
        {'schema_version': 1},
        ensure_parent=True,
    )
    write_json_mapping_file(
        schema_dir / 'decision-record-manifest.schema.json',
        {'schema_version': 1},
        ensure_parent=True,
    )
