# Delta for Document Lifecycle

---

## ADDED Requirements

### Requirement: Exploratory Studies Research Kernel

The documentation lifecycle MUST treat `docs/studies` as a non-normative research kernel whose live
content is compact, evidence-shaped, and explicitly separated from accepted SSOT, ADR, and OpenSpec
truth.

#### Scenario: studies content is compacted into judged research surfaces

- GIVEN exploratory study material under `docs/studies`
- WHEN maintainers restructure that surface
- THEN live study content MUST be organized into root, lifecycle, dossier, archive, and template
  roles
- AND retired bulk study trees MUST NOT remain as forwarding shells or compatibility aliases

#### Scenario: study conclusions require explicit promotion before becoming normative

- GIVEN a study dossier contains a conclusion that could affect architecture, policy, or runtime
  behavior
- WHEN maintainers want that conclusion to become accepted project truth
- THEN the conclusion MUST be promoted through the relevant governed SSOT, ADR, or OpenSpec surface
- AND the study dossier MUST remain non-normative evidence until that promotion completes

#### Scenario: studies build through the governed documentation proof lane

- GIVEN `docs/studies` changes affect the published documentation surface
- WHEN maintainers refresh DocOS artifacts and run the documentation proof lane
- THEN registry, catalog, toctree, Markdown, link, and Sphinx build checks MUST pass without relying
  on study-specific exception shells
