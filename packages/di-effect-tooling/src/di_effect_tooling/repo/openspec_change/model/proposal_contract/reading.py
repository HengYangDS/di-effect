"""Proposal capability contract reading."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.openspec_change.model.proposal_contract.model import (
    ProposalCapabilityContract,
)
from di_effect_tooling.repo.openspec_change.model.proposal_contract.parsing import (
    parse_proposal_capability_sections,
)
from di_effect_tooling.repo.openspec_change.model.proposal_contract.sections import (
    complete_section_mapping,
)
from di_effect_tooling.repo.openspec_change.model.proposal_contract.sections import (
    empty_proposal_capability_sections,
)
from di_effect_tooling.repo.openspec_change.model.proposal_contract.sections import (
    section_capabilities,
)
from di_effect_tooling.repo.openspec_change.model.proposal_contract.validation import (
    validate_proposal_contract,
)

# ============================================================================
# Public API
# ============================================================================


def read_proposal_capability_contract(
    proposal_path: Path,
    *,
    require_facet_coverage: bool = False,
) -> ProposalCapabilityContract:
    """Read and validate one proposal capability contract."""
    sections = empty_proposal_capability_sections()
    if not proposal_path.is_file():
        return ProposalCapabilityContract(
            exists=False,
            sections=sections,
            section_capabilities=section_capabilities(sections),
        )

    text = read_text(proposal_path, encoding='utf-8')
    parsed_sections, seen_titles, parse_errors = parse_proposal_capability_sections(text)
    sections = complete_section_mapping(parsed_sections)
    issues = validate_proposal_contract(
        sections=sections,
        seen_titles=seen_titles,
        parse_errors=parse_errors,
        require_facet_coverage=require_facet_coverage,
    )
    return ProposalCapabilityContract(
        exists=True,
        sections=sections,
        section_capabilities=section_capabilities(sections),
        seen_titles=seen_titles,
        issues=issues,
    )
