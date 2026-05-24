# Delta for agent-surface-contracts

---

## ADDED Requirements

### Requirement: Skill References Share External Adoption Trust Boundary

Skill opportunity discovery MUST apply the same external skill adoption trust-boundary requirement
to bundled skill references that it applies to `SKILL.md`.

#### Scenario: bundled reference mentions external skill source without trust boundary

- GIVEN a tracked skill bundles `references/*.md`
- AND one bundled reference mentions external or third-party skill sources, skill marketplaces,
  installable skills, GitHub repo paths, or `$CODEX_HOME/skills`
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST require that reference file to name provenance, trusted-source review,
  pinned revision, approval, checksum, or allowlist boundaries
- AND missing trust-boundary guidance MUST emit an `external_skill_without_trust_boundary` row
  naming the reference file

#### Scenario: bundled reference carries explicit trust boundary

- GIVEN a tracked skill bundles `references/*.md`
- AND one bundled reference mentions external skill adoption together with provenance,
  trusted-source review, pinned revision, approval, checksum, or allowlist guidance
- WHEN `di-effect repo opportunity skill-scan` builds its report
- THEN the scanner MUST NOT emit `external_skill_without_trust_boundary` for that reference file
