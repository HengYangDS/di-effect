# Delta for Document Lifecycle

______________________________________________________________________

## ADDED Requirements

### Requirement: Governed Names Must Encode Stable Object Identity

Governed Markdown filenames and active OpenSpec change folder slugs MUST describe the stable
subject they identify instead of editorial posture, temporary state, or promissory quality claims.

#### Scenario: governed Markdown filename uses unstable status wording

- GIVEN a governed Markdown file under the tracked semantic naming roots
- WHEN its filename introduces unstable status tokens such as `current`, `latest`, or `final`
- THEN the semantic naming gate MUST fail that path
- AND the required lifecycle signal MUST move to metadata, registry state, redirects, or governed
  lifecycle containers instead of the filename

#### Scenario: active change slug uses rhetorical or phase-shell wording

- GIVEN an active change under `openspec/changes/`
- WHEN the change folder name uses rhetorical or phase-shell shells such as `full-picture`,
  `perfect-design`, `planning02`, or `p5-p6`
- THEN the semantic naming gate MUST reject the slug
- AND the change name MUST be rewritten to the stable problem or contract it changes

### Requirement: Series Prefix Families Require Registration And Scoped Meaning

Series-prefix filenames MUST use a tracked registry that defines the meaning and allowed roots for
each family.

#### Scenario: unregistered series prefix appears in governed Markdown

- GIVEN a governed Markdown filename matches the tracked series-prefix shape
- WHEN its prefix is not registered in the semantic naming policy
- THEN the semantic naming gate MUST fail the file
- AND no new series family MAY become a repo convention without SSOT approval and policy
  registration

#### Scenario: registered prefix appears outside its canonical roots

- GIVEN a series prefix is registered with one or more canonical roots
- WHEN a governed Markdown file reuses that prefix outside those roots
- THEN the semantic naming gate MUST fail the file
- AND the prefix MAY remain valid only inside its declared roots

### Requirement: Historical Naming Debt Must Be Explicit And Non-Precedential

Historical naming debt that cannot yet be renamed MUST be tracked as an explicit exception with an
exact path and rationale, and those exceptions MUST not widen the default naming rule.

#### Scenario: frozen historical filename remains in place

- GIVEN a historical file keeps a non-faithful filename for compatibility or audit preservation
- WHEN the repository keeps that path live
- THEN the exact path, allowed tokens or patterns, and reason MUST be registered in
  machine-readable policy
- AND the exception MUST remain limited to that path rather than acting as a general allowlist

#### Scenario: new file tries to reuse a historical exception pattern

- GIVEN the semantic naming policy already records a historical exception
- WHEN a new path introduces the same unstable token or rhetorical shell without its own approved
  exception entry
- THEN the semantic naming gate MUST fail the new path
- AND compatibility MUST be handled through redirects or stable-path contracts instead of copied
  debt
