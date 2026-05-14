# Spec

---

## MODIFIED Requirements

### Requirement: Governed Names Must Encode Stable Object Identity

Governed Markdown filenames and active OpenSpec change folder slugs MUST describe the stable subject
they identify instead of editorial posture, temporary state, or promissory quality claims.

#### Scenario: governed Markdown filename uses unstable status wording

- GIVEN a governed Markdown file under the tracked semantic naming roots
- WHEN its filename introduces unstable status tokens such as `current`, `latest`, or `final`
- THEN the semantic naming gate MUST fail that path
- AND the required lifecycle signal MUST move to metadata, registry state, redirects, or governed
  lifecycle containers instead of the filename

#### Scenario: active change slug uses rhetorical or phase-shell wording

- GIVEN an active change under [`openspec/changes/`](../../changes/README.md)
- WHEN the change folder name uses rhetorical or phase-shell shells such as `full-picture`,
  `perfect-design`, `planning02`, or `p5-p6`
- THEN the semantic naming gate MUST reject the slug
- AND the change name MUST be rewritten to the stable problem or contract it changes

#### Scenario: architecture planning boundary avoids roadmap identity

- GIVEN a governed architecture document only routes planning and roadmap authority to OpenSpec,
  ADR, DEC, planning, release, and package-owner surfaces
- WHEN maintainers name or link that architecture document
- THEN the document filename and displayed title MUST identify it as a planning boundary
- AND they MUST NOT preserve roadmap wording that invites delivery plans back into architecture
