# Delta for proof-baseline

---

## MODIFIED Requirements

### Requirement: Var Layout Repair Matches Var Layout Detection

The var-layout normalization command MUST remediate the local residue classes reported by the
var-layout policy gate without requiring a second ad hoc cleanup path.

#### Scenario: unregistered report buckets are quarantined

- GIVEN `var/reports/` contains an unregistered report bucket such as `tool-selection`
- WHEN `di-effect repo normalize layout-state-var --apply` runs
- THEN the unregistered bucket MUST be moved under `var/tmp/noncanonical/reports_root/`
- AND registered report buckets MUST remain in place

#### Scenario: artifact and evidence root residue is quarantined

- GIVEN `var/artifacts/` or `var/evidence/` contains root entries rejected by the var-layout policy
  gate
- WHEN `di-effect repo normalize layout-state-var --apply` runs
- THEN those entries MUST be moved under the matching `var/tmp/noncanonical/` quarantine bucket
- AND allowed singleton evidence files MUST remain in place
