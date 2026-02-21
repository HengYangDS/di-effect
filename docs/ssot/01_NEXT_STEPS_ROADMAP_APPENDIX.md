# 01 - Next Steps Roadmap Appendix

- **Parent**: [00_NEXT_STEPS_ROADMAP.md](00_NEXT_STEPS_ROADMAP.md)
- **Status**: Planning
- **Last Updated**: 2026-02-21
- **Reference map**: [data platform SSOT](guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## Medium-term Enhancements (Quarter 1)

### 1. Documentation Portal

**Goal**: Create searchable documentation website

**Options**:

#### Option A: Sphinx + ReadTheDocs (CURRENT)

- Already configured in `.readthedocs.yml`
- Supports MyST (Markdown)
- Good for API docs
- Free hosting

#### Option B: MkDocs + Material Theme

- Pure Markdown
- Beautiful UI
- Fast search
- Easy to customize

#### Option C: Docusaurus

- React-based
- Versioning support
- Modern UI
- Good for multiple products

**Recommendation**: Continue with Sphinx (already set up)

**Tasks**:

1. Verify `.readthedocs.yml` configuration
1. Build and test locally
1. Deploy to ReadTheDocs
1. Configure custom domain

### 2. Documentation Versioning

**Goal**: Version documentation with releases

**Approach**:

- Use Git tags for versions
- Maintain version branches for major releases
- Auto-generate changelogs
- Link docs version to code version

**Structure**:

```
docs/
  versions/
    v1.0/
    v2.0/
    latest/ -> current dev
```

### 3. Enhanced Search

**Goal**: Improve documentation searchability

**Options**:

1. **Algolia DocSearch** (recommended)

- Free for open source
- Excellent search UX
- Easy integration

2. **Local search** (MkDocs/Docusaurus)

- No external dependencies
- Works offline
- Slower indexing

3. **Elasticsearch**

- Self-hosted
- Powerful search
- More complex setup

### 4. API Documentation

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

______________________________________________________________________

## Long-term Vision (Quarter 2-4)

### 1. Interactive Documentation

**Features**:

- Live code examples (JupyterLite)
- Interactive diagrams (Mermaid Live)
- Embedded REPL for trying code
- Video tutorials

### 2. Documentation Testing

**Goal**: Ensure code examples in docs are correct

**Tools**:

- **doctest**: Test Python examples
- **pytest-examples**: Extract and test examples
- **markdown-doctest**: Test markdown code blocks

**Implementation**:

```python
# In CI
pytest --doctest-modules docs/
```

### 3. Documentation Metrics Dashboard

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

### 4. Community Contributions

**Goal**: Enable external contributions to docs

**Setup**:

1. CONTRIBUTING.md (✅ already exists)
1. Documentation templates
1. PR review checklist
1. Automated quality checks
1. Contributor recognition

______________________________________________________________________

## Optional Enhancements

### 1. Internationalization (i18n)

**Languages to consider**:

- English (primary) ✅
- Chinese (Simplified)
- Japanese

**Tools**:

- Sphinx i18n
- Transifex for translation management
- Crowdin for community translations

### 2. Documentation Analytics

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

### 3. Automated Screenshots

**Goal**: Keep UI screenshots up-to-date

**Tools**:

- Playwright for browser automation
- Percy for visual testing
- Selenium for screenshots

### 4. Documentation Chatbot

**Goal**: AI-powered documentation assistant

**Approach**:

- Index all documentation
- Use LLM (GPT/Claude) for Q&A
- Provide contextual help
- Learn from user questions
