# Design: skill-ontology-contract

---

## Decisions

### Subject Ownership Is The Canonical Boundary

The portfolio contract uses `subject` as the MECE ownership key. Each active subject may have one
primary owner. This follows the Tao rule that one subject has one owner and avoids turning audit
planes into competing authorities.

The seven planes remain useful lenses for audit and analysis, but they are not the ownership
ontology. A skill can be audited through more than one plane while still owning exactly one subject.

### Skill Names Encode Subject Plus Operation

Renamed skills use the form `<domain-subject>-<operation>` where the operation is the agent-facing
role: `governance`, `implementation`, `diagnosis`, `projection`, `bootstrap`, `coordination`, or
OpenSpec action verbs. Retired names are denied on active surfaces rather than preserved as aliases.

### Composition Is An Explicit Contract

The activation contract owns the only active composition vocabulary:

- `may_coactivate`: permitted peer activation.
- `supports`: action or supporting relationship to a parent owner.
- `excludes`: intentional conflict.

Overlapping path coverage without one of those relations is a contract issue. This keeps flexibility
without allowing silent multi-owner ambiguity.

### Evaluation Closes The Feedback Loop

`skill-scan` and `skill-eval` both surface activation-contract issues. Eval cases now include
optional `composition_activation` and `conflict_resolution` kinds so routing behavior can be tested
for ordinary activation and multi-skill boundary cases.

### Destructive Rename, No Compatibility Shells

The change intentionally uses direct renames and global active-surface updates. No wrapper skills,
aliases, or forwarding layers are added, because repository policy treats canonical symbol names as
part of the contract.

---

## Validation Strategy

- Focused unit tests for subject contract fields, primary-owner conflicts, action support targets,
  unknown relation targets, declared overlap, retired-name residue, composition eval cases, and
  activation-contract opportunity projection.
- Live skill activation check over the working tree and full repository closure.
- Skill opportunity and skill eval artifact refresh with zero open opportunities and zero failing
  eval findings.
- OpenSpec validation before archive.
