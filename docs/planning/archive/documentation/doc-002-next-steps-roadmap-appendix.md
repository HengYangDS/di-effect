---
Status: stable
Date: 2026-06-06
---

# Next Steps Roadmap Appendix

- **Parent**: [Documentation System Next Steps Roadmap][ref-1]
- **Status**: Archived
- **Last Updated**: 2026-06-06
- **Snapshot Date**: 2026-03-01
- **Reference map**: [Planning Index](../../README.md)

## Archive Notice

This file is a historical appendix. Do not use the portal, versioning, search, API-doc, metrics, or
i18n items below as current commitments. Current documentation system direction lives in
[Documentation Operating Model](../../../guides/reference/documentation-operating-model.md) and
[DocOS Design](../../../operations/blueprint/bp-003-docos-design.md).

## Historical Medium-term Enhancements (Quarter 1 Snapshot)

### Documentation Portal

**Goal**: Create searchable documentation website

**Options**:

#### Option A: Sphinx + ReadTheDocs (snapshot default)

- Already configured in `.readthedocs.yml`
- Supports MyST (Markdown)
- Good for API docs
- Free hosting

#### Option B: MkDocs + Material Theme

- Pure Markdown
- Beautiful UI
- Fast search
- Straightforward to customize

#### Option C: Docusaurus

- React-based
- Versioning support
- Modern UI
- Good for multiple products

**Historical recommendation**: Continue with Sphinx (already set up)

**Tasks**:

1. Verify `.readthedocs.yml` configuration
1. Build and test locally
1. Deploy to ReadTheDocs
1. Configure custom domain

### Documentation Versioning

**Goal**: Version documentation with releases

**Approach**:

- Use Git tags for versions
- Maintain version branches for major releases
- Auto-generate changelogs
- Link docs version to code version

**Structure**:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  Docs["docs/"] --> Versions["versions/"]
  Versions --> V1["v1.0/"]
  Versions --> V2["v2.0/"]
  Versions --> Latest["latest/ dev"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Docs,Versions,V1,V2,Latest step
```

### Enhanced Search

**Goal**: Improve documentation searchability

**Options**:

1. **Algolia DocSearch** (recommended)

   - Free for open source
   - Excellent search UX
   - Straightforward integration

1. **Local search** (MkDocs/Docusaurus)

   - No external dependencies
   - Works offline
   - Slower indexing

1. **Elasticsearch**

   - Self-hosted
   - Powerful search
   - More complex setup

### API Documentation

**Goal**: Auto-generate API docs from docstrings

**Tools**:

- **sphinx-autodoc**: Generate from Python docstrings
- **sphinx-apidoc**: Auto-discover modules
- **sphinx-napoleon**: Support Google/NumPy style

**Tasks**:

1. Ensure all public APIs have docstrings
1. Configure autodoc in `conf.py`
1. Generate API reference pages
1. Link to usage guides

---

## Long-term Vision (Quarter 2-4)

### Interactive Documentation

**Features**:

- Live code examples (JupyterLite)
- Interactive diagrams (Mermaid Live)
- Embedded REPL for trying code
- Video tutorials

### Documentation Testing

**Goal**: Ensure code examples in docs are correct

**Tools**:

- **doctest**: Test Python examples
- **pytest-examples**: Extract and test examples
- **markdown-doctest**: Test markdown code blocks

**Implementation**:

```bash
# In CI
pytest --doctest-modules docs/
```

### Documentation Metrics Dashboard

**Goal**: Track documentation health over time

**Metrics**:

- Link health over time
- Size compliance trends
- Update frequency by section
- Search analytics
- User feedback scores

**Tools**:

- Grafana dashboard
- Prometheus metrics
- Google Analytics
- Custom metrics collection

### Community Contributions

**Goal**: Enable external contributions to docs

**Setup**:

1. CONTRIBUTING.md (root GitLab project surface)
1. Documentation templates
1. PR review checklist
1. Automated quality checks
1. Contributor recognition

---

## Optional Enhancements

### Internationalization (i18n)

**Languages to consider**:

- English (primary) ✅
- Chinese (Simplified)
- Japanese

**Tools**:

- Sphinx i18n
- Transifex for translation management
- Crowdin for community translations

### Documentation Analytics

**Track**:

- Most visited pages
- Search queries
- User journey
- Time on page
- Bounce rate

**Tools**:

- Google Analytics
- Plausible (privacy-friendly)
- Matomo (self-hosted)

### Automated Screenshots

**Goal**: Keep UI screenshots up-to-date

**Tools**:

- Playwright for browser automation
- Percy for visual testing
- Selenium for screenshots

### Documentation Chatbot

**Goal**: AI-powered documentation assistant

**Approach**:

- Index all documentation
- Use LLMs for Q&A
- Provide contextual help
- Learn from user questions

[ref-1]: doc-001-documentation-system-next-steps-roadmap.md
