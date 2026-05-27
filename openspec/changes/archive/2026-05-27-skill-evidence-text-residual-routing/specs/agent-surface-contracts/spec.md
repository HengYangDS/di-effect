# Delta for agent-surface-contracts

---

## ADDED Requirements

### Requirement: Textual Existing-Skill Residual Evidence Routes To Existing Owners

Skill opportunity evidence mining MUST classify concrete retained text residuals under existing
skill owners when the subject is already owned by the activation contract.

#### Scenario: Vale prose duplicate output routes to quality gate triage

- GIVEN retained text evidence mentions repeated Vale or prose-gate output
- AND the evidence names duplicate or repeated diagnostics rather than a hosted-only runtime drift
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST emit an `evidence_existing_skill` row for `di-effect-quality-gate-triage`
- AND the row MUST preserve compact source detail for the matched local output duplication signal
- AND the scanner MUST NOT create a new Vale, prose, or skill-portfolio owner from that evidence

#### Scenario: GitLab project surface gaps route to repo infrastructure governance

- GIVEN retained text evidence mentions GitLab project-facing surface gaps such as Wiki missing,
  unverified project status, or missing README, LICENSE, CI/CD, CHANGELOG, or CONTRIBUTING
  visibility
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST emit an `evidence_existing_skill` row for
  `di-effect-repo-infrastructure-governance`
- AND the row MUST preserve compact source detail for the matched GitLab project-surface signal
- AND the scanner MUST NOT create a new project-surface skill before the existing infrastructure
  owner evaluates the evidence

#### Scenario: Chronicle singular notes are mined as bounded text evidence

- GIVEN the local Chronicle fact stream contains a recent row with `note` text under the row or
  payload
- AND that text contains a concrete skill-opportunity or existing-skill residual signal
- WHEN `di-effect repo opportunity skill-scan` mines Chronicle evidence
- THEN the scanner MUST project the singular `note` field through the same bounded Chronicle text
  projection as `notes`
- AND the scanner MUST keep the Chronicle read row and byte bounded

### Requirement: MCP Smoke Event Streams Stay Bounded

Skill opportunity evidence storage audit MUST classify MCP smoke event streams as known bounded MCP
service evidence streams instead of waiting for size growth to create unclassified projection
candidates.

#### Scenario: nested MCP smoke event stream keeps bounded storage posture

- GIVEN a JSONL stream exists at `var/tools/mcp/<profile>/mcp_servers/events.jsonl`
- WHEN `di-effect repo opportunity skill-scan` audits evidence storage posture
- THEN the stream MUST be classified as a bounded MCP event fact stream
- AND the audit MUST use stable size-class posture rather than exact volatile byte counters
- AND routine growth of that known stream MUST NOT create an evidence-storage projection candidate
