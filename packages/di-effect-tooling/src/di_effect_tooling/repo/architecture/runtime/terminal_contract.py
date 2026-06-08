"""Terminal architecture contract helpers.

Responsibility: expose terminal IR families and selected framework role membranes as structured
target evidence.
Usage: import from architecture proof tests, planning projections, and future policy checks.
Boundary: read-only contract validation only; no provider execution, backend execution, network IO,
or native runtime invocation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Sequence
from pathlib import Path

from attrs import field
from attrs import frozen

from di_effect_contracts.repo.data.platform_roles import DataPlatformRoleRecord
from di_effect_contracts.repo.data.platform_roles import validate_data_platform_role_records
from di_effect_contracts.repo.ir.families import IR_RAIL_CAPABILITY
from di_effect_contracts.repo.ir.families import IR_RAIL_SYSTEM
from di_effect_contracts.repo.ir.families import IRFamily
from di_effect_contracts.repo.ir.families import validate_ir_families
from di_effect_contracts.repo.proofs.hot_path.policy.validation import (
    validate_native_hot_path_proof_packs,
)
from di_effect_contracts.repo.proofs.hot_path.records.packs import NativeHotPathProofPack
from di_effect_contracts.repo.providers.frameworks import SUPPORT_STATUS_CURRENT_LTS
from di_effect_contracts.repo.providers.frameworks import FrameworkRoleMembrane
from di_effect_contracts.repo.providers.frameworks import validate_framework_role_membranes
from di_effect_contracts.repo.style.audits import ImplementationStyleAudit
from di_effect_contracts.repo.style.audits import validate_implementation_style_audits
from di_effect_contracts.repo.style.examples import ImplementationStyleExample
from di_effect_contracts.repo.style.examples import validate_implementation_style_examples
from di_effect_contracts.repo.style.gates import ImplementationStyleGate
from di_effect_contracts.repo.style.gates import validate_implementation_style_gates
from di_effect_contracts.repo.style.pilots import ImplementationStylePilot
from di_effect_contracts.repo.style.pilots import validate_implementation_style_pilots
from di_effect_contracts.repo.subjects.cards import SubjectCard
from di_effect_contracts.repo.subjects.cards import validate_subject_cards
from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.repo.architecture.runtime.terminal.data_platform.roles import (
    REQUIRED_TERMINAL_DATA_PLATFORM_MECHANISMS,
)
from di_effect_tooling.repo.architecture.runtime.terminal.data_platform.roles import (
    REQUIRED_TERMINAL_DATA_PLATFORM_ROLES,
)
from di_effect_tooling.repo.architecture.runtime.terminal.data_platform.roles import (
    terminal_data_platform_roles,
)
from di_effect_tooling.repo.architecture.runtime.terminal.hot_path_proof_pack import (
    REQUIRED_TERMINAL_HOT_PATH_PROOF_PACKS,
)
from di_effect_tooling.repo.architecture.runtime.terminal.hot_path_proof_pack import (
    terminal_hot_path_proof_packs,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_audits import (
    REQUIRED_TERMINAL_STYLE_AUDITS,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_audits import (
    REQUIRED_TERMINAL_STYLE_SURFACES,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_audits import terminal_style_audits
from di_effect_tooling.repo.architecture.runtime.terminal.style_examples import (
    REQUIRED_TERMINAL_STYLE_EXAMPLE_RAILS,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_examples import (
    REQUIRED_TERMINAL_STYLE_EXAMPLE_SURFACES,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_examples import (
    REQUIRED_TERMINAL_STYLE_EXAMPLES,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_examples import (
    terminal_style_examples,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_gates import (
    REQUIRED_TERMINAL_STYLE_GATE_SURFACES,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_gates import (
    REQUIRED_TERMINAL_STYLE_GATES,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_gates import terminal_style_gates
from di_effect_tooling.repo.architecture.runtime.terminal.style_pilots import (
    REQUIRED_TERMINAL_STYLE_PILOT_RAILS,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_pilots import (
    REQUIRED_TERMINAL_STYLE_PILOTS,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_pilots import terminal_style_pilots
from di_effect_tooling.repo.architecture.runtime.terminal.subject_cards import (
    REQUIRED_TERMINAL_SUBJECT_CARD_KINDS,
)
from di_effect_tooling.repo.architecture.runtime.terminal.subject_cards import (
    REQUIRED_TERMINAL_SUBJECT_CARDS,
)
from di_effect_tooling.repo.architecture.runtime.terminal.subject_cards import (
    terminal_subject_cards,
)
from di_effect_tooling.repo.architecture.runtime.terminal_ir_taxonomy import (
    REQUIRED_TERMINAL_IR_FAMILIES,
)
from di_effect_tooling.repo.architecture.runtime.terminal_ir_taxonomy import terminal_ir_families
from di_effect_tooling.repo.architecture.runtime.terminal_role_membranes import (
    REQUIRED_TERMINAL_ROLE_MEMBRANES,
)
from di_effect_tooling.repo.architecture.runtime.terminal_role_membranes import (
    terminal_role_membranes,
)

# ============================================================================
# Types and Constants
# ============================================================================

TERMINAL_ARCHITECTURE_CONTRACT_SCHEMA_VERSION = 'di-effect.terminal-architecture-contract.v1'
TERMINAL_ARCHITECTURE_CONTRACT_ID = 'terminal-architecture.di-effect-kernel-compiler'
TERMINAL_SUPPORT_CLAIM = 'target-contract-only'
TERMINAL_PUBLIC_FLOW = ('Declare', 'Compile', 'Run', 'Prove', 'Evolve')
TERMINAL_IMPLEMENTATION_FLOW = (
    'Declaration',
    'ArtifactEnvelope',
    'TypedIR',
    'EffectProgram',
    'InjectedHandlerEnv',
    'Result',
    'EvidenceBundle',
    'ChronicleFact',
)
_ACTIVE_DOC_SKIP_PARTS = frozenset({'archive', '_generated'})
_CURRENT_SUPPORT_MARKERS = (
    'current-active',
    'current active',
    'current support',
    'implemented support',
    'production support',
)
_TARGET_QUALIFIERS = (
    'does not claim',
    'do not claim',
    'not claim',
    'target-design',
    'target design',
    'target-contract',
    'target contract',
    'not current',
    'non-claim',
    'non-claims',
    'unsupported',
    'deferred',
    'optional probe',
    'compatibility lane',
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class TerminalArchitectureContract:
    """Read-only terminal architecture contract."""

    contract_id: str = TERMINAL_ARCHITECTURE_CONTRACT_ID
    public_flow: tuple[str, ...] = TERMINAL_PUBLIC_FLOW
    implementation_flow: tuple[str, ...] = TERMINAL_IMPLEMENTATION_FLOW
    support_claim: str = TERMINAL_SUPPORT_CLAIM
    subject_cards: tuple[SubjectCard, ...] = field(factory=tuple, converter=tuple)
    ir_families: tuple[IRFamily, ...] = field(factory=tuple, converter=tuple)
    role_membranes: tuple[FrameworkRoleMembrane, ...] = field(factory=tuple, converter=tuple)
    style_audits: tuple[ImplementationStyleAudit, ...] = field(factory=tuple, converter=tuple)
    style_examples: tuple[ImplementationStyleExample, ...] = field(factory=tuple, converter=tuple)
    style_gates: tuple[ImplementationStyleGate, ...] = field(factory=tuple, converter=tuple)
    style_pilots: tuple[ImplementationStylePilot, ...] = field(factory=tuple, converter=tuple)
    data_platform_roles: tuple[DataPlatformRoleRecord, ...] = field(
        factory=tuple,
        converter=tuple,
    )
    hot_path_proof_packs: tuple[NativeHotPathProofPack, ...] = field(
        factory=tuple,
        converter=tuple,
    )

    def __attrs_post_init__(self) -> None:
        """Install default terminal evidence rows when omitted."""
        if not self.subject_cards:
            object.__setattr__(self, 'subject_cards', terminal_subject_cards())
        if not self.ir_families:
            object.__setattr__(self, 'ir_families', terminal_ir_families())
        if not self.role_membranes:
            object.__setattr__(self, 'role_membranes', terminal_role_membranes())
        if not self.style_audits:
            object.__setattr__(self, 'style_audits', terminal_style_audits())
        if not self.style_examples:
            object.__setattr__(self, 'style_examples', terminal_style_examples())
        if not self.style_gates:
            object.__setattr__(self, 'style_gates', terminal_style_gates())
        if not self.style_pilots:
            object.__setattr__(self, 'style_pilots', terminal_style_pilots())
        if not self.data_platform_roles:
            object.__setattr__(self, 'data_platform_roles', terminal_data_platform_roles())
        if not self.hot_path_proof_packs:
            object.__setattr__(
                self,
                'hot_path_proof_packs',
                terminal_hot_path_proof_packs(),
            )

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly terminal contract projection."""
        return {
            'schema_version': TERMINAL_ARCHITECTURE_CONTRACT_SCHEMA_VERSION,
            'contract_id': self.contract_id,
            'public_flow': list(self.public_flow),
            'implementation_flow': list(self.implementation_flow),
            'support_claim': self.support_claim,
            'subject_cards': [row.to_dict() for row in self.subject_cards],
            'ir_families': [row.to_dict() for row in self.ir_families],
            'role_membranes': [row.to_dict() for row in self.role_membranes],
            'style_audits': [row.to_dict() for row in self.style_audits],
            'style_examples': [row.to_dict() for row in self.style_examples],
            'style_gates': [row.to_dict() for row in self.style_gates],
            'style_pilots': [row.to_dict() for row in self.style_pilots],
            'data_platform_roles': [row.to_dict() for row in self.data_platform_roles],
            'hot_path_proof_packs': [row.to_dict() for row in self.hot_path_proof_packs],
        }


def terminal_architecture_contract() -> TerminalArchitectureContract:
    """Return the terminal architecture target contract."""
    return TerminalArchitectureContract()


def validate_terminal_architecture_contract(
    contract: TerminalArchitectureContract,
) -> tuple[str, ...]:
    """Return validation issues for one terminal architecture contract."""
    issues = []
    if contract.support_claim != TERMINAL_SUPPORT_CLAIM:
        issues.append(f'support claim must be {TERMINAL_SUPPORT_CLAIM}')
    if contract.public_flow != TERMINAL_PUBLIC_FLOW:
        issues.append(
            'terminal public flow must remain Declare -> Compile -> Run -> Prove -> Evolve'
        )
    if contract.implementation_flow != TERMINAL_IMPLEMENTATION_FLOW:
        issues.append('terminal implementation flow must preserve DI-Effect lowering order')
    issues.extend(_validate_terminal_subject_cards(contract.subject_cards))
    issues.extend(validate_terminal_ir_families(contract.ir_families))
    issues.extend(validate_terminal_role_membranes(contract.role_membranes))
    issues.extend(validate_terminal_style_audits(contract.style_audits))
    issues.extend(_validate_terminal_style_examples(contract.style_examples))
    issues.extend(_validate_terminal_style_gates(contract.style_gates))
    issues.extend(validate_terminal_style_pilots(contract.style_pilots))
    issues.extend(_validate_terminal_data_platform_roles(contract.data_platform_roles))
    issues.extend(validate_terminal_hot_path_proof_packs(contract.hot_path_proof_packs))
    return tuple(issues)


def validate_terminal_ir_families(families: Sequence[IRFamily]) -> tuple[str, ...]:
    """Return validation issues for terminal IR-family records."""
    return validate_ir_families(
        families,
        required_family_ids=REQUIRED_TERMINAL_IR_FAMILIES,
        required_rails=(IR_RAIL_SYSTEM, IR_RAIL_CAPABILITY),
        missing_label='terminal IR families',
    )


def validate_terminal_role_membranes(
    membranes: Sequence[FrameworkRoleMembrane],
) -> tuple[str, ...]:
    """Return validation issues for terminal role membrane records."""
    return validate_framework_role_membranes(
        membranes,
        required_membrane_ids=REQUIRED_TERMINAL_ROLE_MEMBRANES,
        missing_label='terminal role membranes',
    )


def validate_terminal_style_audits(
    audits: Sequence[ImplementationStyleAudit],
) -> tuple[str, ...]:
    """Return validation issues for terminal implementation style audit records."""
    return validate_implementation_style_audits(
        audits,
        required_audit_ids=REQUIRED_TERMINAL_STYLE_AUDITS,
        required_surface_kinds=REQUIRED_TERMINAL_STYLE_SURFACES,
        missing_label='terminal implementation style audits',
    )


def validate_terminal_style_pilots(
    pilots: Sequence[ImplementationStylePilot],
) -> tuple[str, ...]:
    """Return validation issues for terminal implementation style pilot records."""
    return validate_implementation_style_pilots(
        pilots,
        required_pilot_ids=REQUIRED_TERMINAL_STYLE_PILOTS,
        required_rails=REQUIRED_TERMINAL_STYLE_PILOT_RAILS,
        missing_label='terminal implementation style pilots',
    )


def validate_terminal_hot_path_proof_packs(
    proof_packs: Sequence[NativeHotPathProofPack],
) -> tuple[str, ...]:
    """Return validation issues for terminal hot-path proof-pack records."""
    return validate_native_hot_path_proof_packs(
        proof_packs,
        required_proof_pack_ids=REQUIRED_TERMINAL_HOT_PATH_PROOF_PACKS,
        missing_label='terminal native hot-path proof packs',
    )


def collect_terminal_framework_overclaim_issues(
    root: Path,
    *,
    paths: Sequence[Path],
    membranes: Sequence[FrameworkRoleMembrane] | None = None,
) -> tuple[str, ...]:
    """Return active-doc lines that overclaim target frameworks as current support."""
    effective_membranes = tuple(membranes or terminal_role_membranes())
    target_frameworks = sorted(
        {
            row.framework.lower()
            for row in effective_membranes
            if row.support_status != SUPPORT_STATUS_CURRENT_LTS
        }
    )
    issues = []
    for path in paths:
        rel_path = _relative_path(root, path)
        if _should_skip_active_doc_path(rel_path):
            continue
        nonclaim_section = False
        for line_number, line in enumerate(read_lines(path, encoding='utf-8'), start=1):
            if _is_markdown_heading(line):
                nonclaim_section = _is_nonclaim_heading(line)
                continue
            if nonclaim_section:
                continue
            issues.extend(
                _line_overclaim_issues(
                    rel_path=rel_path,
                    line_number=line_number,
                    line=line,
                    target_frameworks=target_frameworks,
                )
            )
    return tuple(issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _duplicate_value_issues(values: Iterable[str], *, label: str) -> list[str]:
    seen = set()
    duplicates = []
    for value in values:
        if value in seen:
            duplicates.append(value)
        seen.add(value)
    return [f'duplicate {label}: {value}' for value in sorted(set(duplicates))]


def _validate_terminal_style_examples(
    examples: Sequence[ImplementationStyleExample],
) -> tuple[str, ...]:
    return validate_implementation_style_examples(
        examples,
        required_example_ids=REQUIRED_TERMINAL_STYLE_EXAMPLES,
        required_surface_kinds=REQUIRED_TERMINAL_STYLE_EXAMPLE_SURFACES,
        required_rails=REQUIRED_TERMINAL_STYLE_EXAMPLE_RAILS,
        missing_label='terminal implementation style examples',
    )


def _validate_terminal_style_gates(
    gates: Sequence[ImplementationStyleGate],
) -> tuple[str, ...]:
    return validate_implementation_style_gates(
        gates,
        required_gate_ids=REQUIRED_TERMINAL_STYLE_GATES,
        required_surface_kinds=REQUIRED_TERMINAL_STYLE_GATE_SURFACES,
        missing_label='terminal implementation style gates',
    )


def _validate_terminal_data_platform_roles(
    records: Sequence[DataPlatformRoleRecord],
) -> tuple[str, ...]:
    return validate_data_platform_role_records(
        records,
        required_role_ids=REQUIRED_TERMINAL_DATA_PLATFORM_ROLES,
        required_mechanisms=REQUIRED_TERMINAL_DATA_PLATFORM_MECHANISMS,
        missing_label='terminal data-platform roles',
    )


def _validate_terminal_subject_cards(
    cards: Sequence[SubjectCard],
) -> tuple[str, ...]:
    return validate_subject_cards(
        cards,
        required_subject_ids=REQUIRED_TERMINAL_SUBJECT_CARDS,
        required_subject_kinds=REQUIRED_TERMINAL_SUBJECT_CARD_KINDS,
        missing_label='terminal subject cards',
    )


def _relative_path(root: Path, path: Path) -> Path:
    try:
        return path.relative_to(root)
    except ValueError:
        return path


def _should_skip_active_doc_path(path: Path) -> bool:
    parts = set(path.parts)
    if parts & _ACTIVE_DOC_SKIP_PARTS:
        return True
    return path.suffix.lower() != '.md'


def _is_markdown_heading(line: str) -> bool:
    return line.lstrip().startswith('#')


def _is_nonclaim_heading(line: str) -> bool:
    normalized = line.strip().lower().replace('-', ' ')
    return normalized.startswith('#') and 'non claims' in normalized


def _line_overclaim_issues(
    *,
    rel_path: Path,
    line_number: int,
    line: str,
    target_frameworks: Sequence[str],
) -> list[str]:
    normalized = line.lower()
    if not any(marker in normalized for marker in _CURRENT_SUPPORT_MARKERS):
        return []
    if any(qualifier in normalized for qualifier in _TARGET_QUALIFIERS):
        return []
    matched = [framework for framework in target_frameworks if framework in normalized]
    return [
        f'{rel_path.as_posix()}:{line_number}: target framework `{framework}` is described '
        'with current-support language without a target-design qualifier'
        for framework in matched
    ]
