## MODIFIED Requirements

### Requirement: Textual Existing-Skill Residual Evidence Routes To Existing Owners

Skill opportunity evidence mining MUST classify concrete retained text residuals under existing
skill owners when the subject is already owned by the activation contract.

#### Scenario: generated skill opportunity history does not replay existing-skill residual rows

- GIVEN recent skill opportunity history under `var/artifacts/skills/history/opportunities_*.json`
  contains an already-rendered `evidence_existing_skill` row
- AND that rendered row text mentions a GitLab project-surface residual such as missing CHANGELOG
  visibility
- WHEN `di-effect repo opportunity skill-scan` mines recent skill history
- THEN the scanner MUST NOT emit a new GitLab project-surface opportunity from that generated
  history snapshot
- AND the scanner MAY still mine bounded meta-skill learning signals from recent skill history
