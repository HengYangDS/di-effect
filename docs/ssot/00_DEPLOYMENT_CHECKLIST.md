# Documentation Portal Deployment Checklist

- **Status**: Ready for Deployment
- **Last Updated**: 2026-02-21
- **Reference map**: [guides/data-platform/00_INTRO/02_OVERVIEW.md](guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)
- **Doc ID**: DOC-ROOT-013
- **Version**: 1.0

______________________________________________________________________

## Executive Summary

This checklist guides deployment of the di-effect documentation portal to ReadTheDocs,
following completion of Phase 9 (CI/CD Integration & Format Validation).

**Current State**: ✅ All infrastructure ready, build tested locally, ready to deploy

______________________________________________________________________

## Pre-Deployment Validation ✅

### Local Build Testing

- [x] HTML build successful (`python -m sphinx -b html docs var/artifacts/docs/html`)

  - Status: ✅ Completed 2026-02-20 15:03
  - Output: 412 source files processed
  - Location: `var/artifacts/docs/html/`

- [x] Linkcheck validation passed (`python -m sphinx -b linkcheck docs var/artifacts/docs/linkcheck`)

  - Status: ✅ Completed 2026-02-20 (Phase 9)
  - Results: No broken internal links
  - External issues: 2 dolphindb.com links (expected), redirects acceptable

### Configuration Files

- [x] `.readthedocs.yml` exists and configured

  - Sphinx 7.x specified
  - Python 3.11 specified
  - MyST parser in requirements
  - Mermaid support enabled

- [x] `docs/conf.py` configured

  - Project metadata set
  - MyST parser enabled
  - RTD theme configured
  - Extensions loaded

- [x] `docs/index.rst` exists

  - Entry point defined
  - TOC tree configured

### Documentation Quality

- [x] Link validation: 100% (2,739 links)
- [x] Size compliance: 81.5% (acceptable)
- [x] Metadata coverage: 100%
- [x] Format health: EXCELLENT
- [x] Fidelity/Clarity/Elegance score: 4.8/5

______________________________________________________________________

## ReadTheDocs Setup

### Account & Project Setup

- [ ] **Create ReadTheDocs account** (if not exists)

  - URL: https://readthedocs.org/
  - Login method: GitHub OAuth recommended

- [ ] **Import project to ReadTheDocs**

  - Navigate to: https://readthedocs.org/dashboard/import/
  - Select GitHub repository: `anthropics/di-effect` (or your fork)
  - Project name: `di-effect`
  - Repository URL: Auto-detected from GitHub

### Project Configuration

- [ ] **Configure project settings**

  - Admin → Settings → General
    - Default branch: `master`
    - Default version: `latest`
    - Privacy level: Public (or Private if needed)

- [ ] **Enable version control**

  - Admin → Versions
    - Activate `master` branch
    - Activate `dev` branch (optional)
    - Enable version tags (for releases)

- [ ] **Configure advanced settings**

  - Admin → Advanced Settings
    - Python interpreter: CPython 3.x
    - Requirements file: `.config/requirements/requirements-dev.txt` (optional)
    - Documentation type: Sphinx
    - Sphinx configuration file: `docs/conf.py`

### Build Configuration

- [ ] **Verify `.readthedocs.yml` detection**

  - Check Admin → Advanced Settings
  - Confirm "Using .readthedocs.yml" is displayed

- [ ] **Trigger initial build**

  - Builds → Build Version
  - Monitor build log for errors
  - Expected: Successful build with ~412 pages

### Domain Setup (Optional)

- [ ] **Configure custom domain** (if desired)
  - Admin → Domains
  - Add custom domain: `docs.di-effect.io` (example)
  - Follow DNS configuration instructions
  - Add CNAME record: `docs.di-effect.io` → `di-effect.readthedocs.io`

______________________________________________________________________

## Post-Deployment Validation

### Functional Testing

- [ ] **Verify homepage loads**

  - URL: `https://di-effect.readthedocs.io/`
  - Check: Project overview displays correctly

- [ ] **Test navigation**

  - Sidebar navigation works
  - TOC (table of contents) functional
  - Search bar operational

- [ ] **Verify key pages**

  - SSOT README: `https://di-effect.readthedocs.io/en/latest/ssot/README.html`
  - Quick Start: `https://di-effect.readthedocs.io/en/latest/ssot/core/00/01_QUICK_START.html`
  - ADR Index: `https://di-effect.readthedocs.io/en/latest/ssot/adr/README.html`

- [ ] **Test search functionality**

  - Search for "DI+Effect"
  - Search for "ADR-001"
  - Search for "Resource limits"
  - Verify results are relevant

- [ ] **Check Mermaid diagrams**

  - Verify diagrams render correctly
  - Test examples in ADRs and guides

### Performance Testing

- [ ] **Page load times**

  - Homepage: < 2 seconds
  - Documentation pages: < 1 second
  - Search results: < 1 second

- [ ] **Mobile responsiveness**

  - Test on mobile device or browser dev tools
  - Verify navigation menu works
  - Check readability on small screens

### Analytics Setup (Optional)

- [ ] **Enable ReadTheDocs analytics**

  - Admin → Analytics
  - Review traffic statistics

- [ ] **Configure Google Analytics** (if desired)

  - Admin → Integrations
  - Add Google Analytics tracking ID

______________________________________________________________________

## Integration with CI/CD

### GitHub Actions Integration

- [ ] **Verify webhook configured**

  - ReadTheDocs → Admin → Integrations
  - GitHub webhook should be auto-configured
  - Test: Push to dev branch, verify build triggers

- [ ] **Configure build notifications**

  - Admin → Notifications
  - Add email notifications for failed builds
  - Add Slack/Discord webhook (optional)

### Pre-commit Hooks

- [x] **Pre-commit hooks active** (already configured)
  - `check-doc-links` runs before commit
  - `check-doc-size` runs before commit
  - Catches issues before push

### GitHub Actions Workflow

- [x] **Documentation quality workflow active** (already deployed)
  - `.github/workflows/documentation-quality.yml`
  - Runs on push to dev/master
  - Validates links, size, metrics

______________________________________________________________________

## Maintenance Procedures

### Regular Maintenance

**Weekly**:

- [ ] Review ReadTheDocs build logs
- [ ] Check for broken external links
- [ ] Monitor search analytics

**Monthly**:

- [ ] Update documentation dependencies
- [ ] Review and address Sphinx warnings
- [ ] Audit documentation metrics

**Quarterly**:

- [ ] Review documentation structure
- [ ] Update style guide if needed
- [ ] Refactor oversized documents

### Incident Response

**Build Failures**:

1. Check ReadTheDocs build log
1. Run local Sphinx build: `python -m sphinx -b html docs var/artifacts/docs/html`
1. Fix identified issues
1. Push fix and verify rebuild succeeds

**Broken Links**:

1. Run linkcheck: `python scripts/lint/check_doc_links.py`
1. Fix or update broken links
1. Re-run validation
1. Commit and push

**Search Issues**:

1. Rebuild documentation (triggers search index update)
1. Clear browser cache
1. Contact ReadTheDocs support if persistent

______________________________________________________________________

## Rollback Procedure

### If Build Fails

**Option 1: Revert to previous version**

```bash

# Revert last commit
git revert HEAD
git push origin master

# ReadTheDocs will auto-rebuild from previous commit
```

**Option 2: Pin to specific version**

- Admin → Versions
- Activate previous stable version
- Deactivate broken version
- Fix issue offline, then re-activate

### If Content Issues Found

**Emergency fix**:

```bash

# Fix content locally
vim docs/ssot/problematic_file.md

# Quick commit and push
git add docs/ssot/problematic_file.md
git commit -m "hotfix: Fix critical documentation issue"
git push origin master

# ReadTheDocs will rebuild within 1-2 minutes
```

______________________________________________________________________

## Success Criteria

### Must-Have (Blocking)

- [ ] ✅ Documentation builds without errors
- [ ] ✅ All internal links work correctly
- [ ] ✅ Navigation is functional
- [ ] ✅ Search returns relevant results
- [ ] ✅ Mobile view is usable

### Nice-to-Have (Non-blocking)

- [ ] Custom domain configured
- [ ] Analytics tracking enabled
- [ ] Version switcher works
- [ ] PDF download available
- [ ] Mermaid diagrams render

______________________________________________________________________

## Contact & Support

### ReadTheDocs Support

- Documentation: https://docs.readthedocs.io/
- Community: https://community.readthedocs.org/
- Status: https://status.readthedocs.io/

### Project Contacts

- Documentation Owner: [Your Name/Team]
- Technical Contact: [DevOps/SRE Team]
- Emergency Contact: [On-call rotation]

______________________________________________________________________

## Deployment Timeline

### Estimated Timeline

| Phase                 | Duration        | Notes                  |
| --------------------- | --------------- | ---------------------- |
| Account setup         | 15 minutes      | One-time setup         |
| Project configuration | 30 minutes      | First deployment       |
| Initial build         | 5-10 minutes    | ReadTheDocs build time |
| Testing & validation  | 30 minutes      | Functional testing     |
| **Total**             | **~90 minutes** | First deployment       |

### Subsequent Deployments

Automatic on every push to master:

- Build trigger: < 1 minute
- Build time: 5-10 minutes
- **Total: ~10 minutes** (automated)

______________________________________________________________________

## Appendix A: Commands Reference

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
python scripts/lint/check_doc_links.py

# Size monitoring
python scripts/checks/check_doc_size.py

# Format validation
python scripts/checks/check_doc_format.py

# Metrics generation
python scripts/checks/check_doc_metrics.py
```

### Maintenance

```bash

# Automatic format fixes
python scripts/maintenance/fix_doc_format.py

# Add missing dates
python scripts/maintenance/add_doc_dates.py

# Full policy gate (all SSOT checks)
python -m scripts.run.run_policy_gate
```

______________________________________________________________________

## Appendix B: Troubleshooting

### Common Issues

**Issue**: Sphinx build fails with "Unknown directive: mermaid"
**Solution**: Ensure `sphinxcontrib-mermaid` in .config/requirements/requirements-dev.txt

**Issue**: Links broken after deployment
**Solution**: Check if using relative paths correctly (should be `../` not `/`)

**Issue**: Search returns no results
**Solution**: Rebuild documentation to regenerate search index

**Issue**: Version switcher not working
**Solution**: Activate versions in ReadTheDocs admin panel

**Issue**: PDF build fails
**Solution**: Check if all images/diagrams are compatible with LaTeX

______________________________________________________________________

## Version History

| Version | Date       | Changes                              |
| ------- | ---------- | ------------------------------------ |
| 1.0     | 2026-02-20 | Initial deployment checklist created |

______________________________________________________________________

## Checklist Metadata

- **Prepared by**: Documentation Optimization Team
- **Status**: Ready for Deployment
- **Next**: Execute ReadTheDocs setup (Section: "ReadTheDocs Setup")
