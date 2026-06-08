# Delta for Document Lifecycle

---

## ADDED Requirements

### Requirement: Sphinx Mermaid Diagrams Publish As Static Site Artifacts

Sphinx documentation builds MUST render Mermaid diagrams into static site artifacts instead of
requiring browser-side Mermaid hydration for published HTML correctness.

#### Scenario: Mermaid diagrams render as SVG objects

- GIVEN a governed Markdown document contains a Mermaid diagram
- WHEN `di-effect docs build` materializes the Sphinx HTML site under `var/artifacts/docs/html/`
- THEN the generated HTML page MUST reference a generated `mermaid-*.svg` artifact
- AND the page MUST NOT require a CDN Mermaid script or raw `<pre class="mermaid">` block for the
  diagram to render

#### Scenario: Mermaid command selection stays repo-configured

- GIVEN Sphinx initializes the tracked docs configuration
- WHEN Mermaid rendering is configured
- THEN the command MUST prefer `DI_EFFECT_DOCS_MERMAID_CMD` when set
- AND it MUST otherwise use an available `mmdc` executable or the repository-defined `npx` Mermaid
  CLI fallback
- AND Mermaid config and Puppeteer config paths MUST resolve from tracked repository configuration

### Requirement: Planning Archive Uses Registered Series Filenames

Planning archive evidence MUST use flat registered-series filenames under `docs/planning/archive/`
so historical packets remain discoverable without preserving duplicate directory views.

#### Scenario: archived planning packet filenames encode series and ordinal

- GIVEN a retained historical planning document lives under `docs/planning/archive/`
- WHEN document naming and DocOS registry synchronization evaluate that file
- THEN the filename MUST use the `series-ordinal-slug.md` shape
- AND the series prefix MUST identify the historical planning packet family
- AND nested historical packet directories MUST NOT remain as parallel archive views

#### Scenario: historical planning archive renames preserve identity through redirects

- GIVEN a historical planning archive document path is renamed to the registered series shape
- WHEN DocOS registry and semantic-link normalization process the current docs tree
- THEN the old path MUST be represented through `docs/_meta/redirects.toml` when compatibility is
  required
- AND generated registry, catalog, fact ledger, toctree, and semantic links MUST point to the
  canonical renamed path
