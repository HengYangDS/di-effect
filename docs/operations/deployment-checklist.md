# Documentation Portal Deployment Checklist

- **Status**: Ready for Deployment
- **Last Updated**: 2026-03-01
- **Reference map**: [SSOT Index](../README.md)
- **Doc ID**: DOC-ROOT-013
- **Version**: 1.1
- **Back**: [DI+Effect Framework - SSOT Design Documentation](../README.md)

## Summary

This checklist guides deployment of the di-effect documentation portal to ReadTheDocs after Phase 9
(CI/CD integration and format validation).

Current state: infrastructure ready, local build validated, deployment ready.

______________________________________________________________________

## Pre-Deployment Validation

### Local Build Testing

- [x] HTML build successful (`python -m sphinx -b html docs var/artifacts/docs/html`). Status:
  Completed 2026-02-20 15:03. Output: 412 source files processed. Location:
  `var/artifacts/docs/html/`.
- [x] Linkcheck validation passed
  (`python -m sphinx -b linkcheck docs var/artifacts/docs/linkcheck`). Status: Completed 2026-02-20.
  Result: no broken internal links. External issues: two dolphindb.com links (expected redirects).

### Configuration Files

- [x] [`.readthedocs.yml`](../../.readthedocs.yml) exists and configured (Sphinx 7.x, Python 3.12, MyST parser, Mermaid
  lexer).
- [x] [`docs/conf.py`](../conf.py) configured (metadata, MyST, RTD theme, extensions).
- [x] [`docs/index.rst`](../index.rst) exists (entry point + toctree).

### Documentation Quality

- [x] Link validation: 100% (2,739 links)
- [x] Size compliance: 81.5% (acceptable)
- [x] Metadata coverage: 100%
- [x] Format health: EXCELLENT
- [x] Fidelity/Clarity/Elegance score: 4.8/5

______________________________________________________________________

## ReadTheDocs Setup

### Account and Project Setup

- [ ] Create ReadTheDocs account (if needed). URL:
  [app.readthedocs.org](https://app.readthedocs.org/accounts/login/). Login via GitHub OAuth.
- [ ] Import project. URL:
  [app.readthedocs.org/dashboard/import](https://app.readthedocs.org/accounts/login/?next=/dashboard/import/).
  Select the repository mirror or your fork, project name `di-effect`.

### Project Configuration

- [ ] Configure general settings (Admin -> Settings -> General):

  - Default branch: `master`
  - Default version: `latest`
  - Privacy level: Public (or Private if required)

- [ ] Enable versions (Admin -> Versions):

  - Activate `master`
  - Activate `dev` (optional)
  - Enable tags for releases

- [ ] Configure advanced settings (Admin -> Advanced Settings):

  - Python interpreter: CPython 3.x
  - Requirements file:
    [`.config/requirements/requirements-dev.txt`](../../.config/requirements/requirements-dev.txt)
    (optional)
  - Documentation type: Sphinx
  - Sphinx configuration file: [`docs/conf.py`](../conf.py)

### Build Configuration

- [ ] Verify `.readthedocs.yml` detection (Admin -> Advanced Settings should show "Using
  .readthedocs.yml").
- [ ] Trigger initial build (Builds -> Build Version). Expect ~412 pages.

### Domain Setup (Optional)

- [ ] Configure custom domain (Admin -> Domains). Example domain: `docs.di-effect.io`.

  - DNS: add CNAME `docs.di-effect.io` -> `di-effect.readthedocs.io`.

______________________________________________________________________

## Post-Deployment Validation

### Functional Testing

- [ ] Verify homepage loads: `https://di-effect.readthedocs.io/`.

- [ ] Confirm navigation: sidebar, toctree, search bar.

- [ ] Verify key pages:

  - Docs README: `https://di-effect.readthedocs.io/en/latest/README.html`
  - Quick Start: `https://di-effect.readthedocs.io/en/latest/architecture/01_QUICK_START.html`
  - ADR Index: `https://di-effect.readthedocs.io/en/latest/adr/README.html`

- [ ] Test search queries: "DI+Effect", "ADR-001", "Resource limits".

- [ ] Verify Mermaid diagram rendering in ADRs and guides.

### Performance Testing

- [ ] Page load times: homepage < 2s, content pages < 1s, search < 1s.
- [ ] Mobile responsiveness: navigation, layout, readability.

### Analytics (Optional)

- [ ] Enable ReadTheDocs analytics (Admin -> Analytics).
- [ ] Configure Google Analytics (Admin -> Integrations).

______________________________________________________________________

## Integration with CI/CD

### GitHub Actions Integration

- [ ] Verify webhook configured. Expected: auto-configured by ReadTheDocs.
- [ ] Test build trigger on push to `dev`.

### Build Notifications

- [ ] Add email notifications for failed builds (Admin -> Notifications).
- [ ] Add Slack/Discord webhook (optional).

### Pre-commit Hooks

- [x] Documentation pre-commit hooks active:

  - `check-doc-links`
  - `check-doc-size`

### CI Documentation Checks

- [x] Documentation quality checks enforced in CI:

  - RUN-01 (policy gate) covers SSOT/doc checks
  - RUN-74A (doc-checks-fast) for change-only validation
  - RUN-74 (docs build) before release

______________________________________________________________________

## Maintenance Procedures

### Regular Maintenance

Weekly:

- [ ] Review ReadTheDocs build logs
- [ ] Check external links
- [ ] Review search analytics

Monthly:

- [ ] Update documentation dependencies
- [ ] Review and resolve Sphinx warnings
- [ ] Audit documentation metrics

Quarterly:

- [ ] Review documentation structure
- [ ] Update the style guide if needed
- [ ] Refactor oversized documents

### Incident Response

Build failures:

1. Check ReadTheDocs build log.
1. Run local Sphinx build: `python -m sphinx -b html docs var/artifacts/docs/html`.
1. Fix identified issues.
1. Push fix and verify rebuild succeeds.

Broken links:

1. Run linkcheck: `python -m scripts.lint.check_doc_links`.
1. Fix or update broken links.
1. Re-run validation.
1. Commit and push.

Search issues:

1. Rebuild documentation (refreshes search index).
1. Clear browser cache.
1. Contact ReadTheDocs support if persistent.

______________________________________________________________________

## Rollback Procedure

### Build Failures

Option 1: revert to previous version:

```bash
# Revert last commit
git revert HEAD
git push origin master

# ReadTheDocs will auto-rebuild from previous commit
```

Option 2: pin to a stable version:

- Admin -> Versions
- Activate previous stable version
- Deactivate broken version
- Fix offline, then re-activate

### Content Issues

Emergency fix:

```bash
# Fix content locally
vim docs/guides/problematic_file.md

# Quick commit and push
git add docs/guides/problematic_file.md
git commit -m "hotfix: Fix critical documentation issue"
git push origin master

# ReadTheDocs will rebuild within 1-2 minutes
```

______________________________________________________________________

## Success Criteria

Must-have (blocking):

- [ ] Documentation builds without errors
- [ ] All internal links work correctly
- [ ] Navigation is functional
- [ ] Search returns relevant results
- [ ] Mobile view is usable

Nice-to-have (non-blocking):

- [ ] Custom domain configured
- [ ] Analytics tracking enabled
- [ ] Version switcher works
- [ ] PDF download available
- [ ] Mermaid diagrams render

______________________________________________________________________

## Contact and Support

ReadTheDocs support:

- Documentation: [docs.readthedocs.com](https://docs.readthedocs.com/platform/stable/)
- Support: [ReadTheDocs support](https://docs.readthedocs.com/platform/latest/support.html)
- Status: [status.readthedocs.io](https://status.readthedocs.io/en/latest/)

Project contacts:

- Documentation owner: [Your Name/Team]
- Technical contact: [DevOps/SRE Team]
- Emergency contact: [On-call rotation]

______________________________________________________________________

## Deployment Timeline

### Estimated Timeline

| Phase                  | Duration     | Notes                  |
| ---------------------- | ------------ | ---------------------- |
| Account setup          | 15 minutes   | One-time setup         |
| Project configuration  | 30 minutes   | First deployment       |
| Initial build          | 5-10 minutes | ReadTheDocs build time |
| Testing and validation | 30 minutes   | Functional testing     |
| Total                  | ~90 minutes  | First deployment       |

### Subsequent Deployments

Automatic on every push to `master`:

- Build trigger: < 1 minute
- Build time: 5-10 minutes
- Total: ~10 minutes (automated)

______________________________________________________________________

## Commands Reference

### Local Testing

```bash
# HTML build
python -m sphinx -b html docs var/artifacts/docs/html

# Link checking
python -m sphinx -b linkcheck docs var/artifacts/docs/linkcheck

# Clean build (removes cache)
rm -rf var/artifacts/docs/html var/artifacts/docs/.doctrees
python -m sphinx -b html docs var/artifacts/docs/html
```

### Quality Checks

```bash
# Link validation (internal)
python -m scripts.lint.check_doc_links

# Size monitoring
python -m scripts.checks.check_doc_size

# Format validation
python -m scripts.checks.check_doc_format

# Metrics generation
python -m scripts.checks.check_doc_metrics
```

### Maintenance

```bash
# Canonical markdown formatting (single writer)
python -m scripts.run.run_markdown_format --include-ssot

# Add missing dates
python -m scripts.maintenance.add_doc_dates

# Full policy gate (all SSOT checks)
python -m scripts.run.run_policy
```

______________________________________________________________________

## Troubleshooting

Common issues and fixes:

- Sphinx build fails with "Unknown directive: mermaid". Use fenced Mermaid blocks
  (```` ```mermaid ````) or add `sphinxcontrib-mermaid` to `di-effect-core[docs]` and
  [`docs/conf.py`](../conf.py) if directive rendering is required.
- Links broken after deployment. Check relative paths (use `../` not `/`).
- Search returns no results. Rebuild documentation to regenerate the search index.
- Version switcher not working. Activate versions in ReadTheDocs admin panel.
- PDF build fails. Validate images and diagrams for LaTeX compatibility.

______________________________________________________________________

## Version History

| Version | Date       | Changes                                   |
| ------- | ---------- | ----------------------------------------- |
| 1.1     | 2026-02-21 | Align RTD Python version and Mermaid note |
| 1.0     | 2026-02-20 | Initial deployment checklist created      |

______________________________________________________________________

## Checklist Metadata

- **Prepared by**: Documentation Optimization Team
- **Status**: Ready for Deployment
- **Next**: Execute ReadTheDocs setup (see "ReadTheDocs Setup")
