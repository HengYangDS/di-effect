# GitLab Release Creation Guide - v0.3.0

- **Status**: Active
- **Last Updated**: 2026-04-08

**Purpose**: Create official GitLab Release for di-effect v0.3.0. Replace the placeholder URLs
below with the Git host and package endpoints used in your environment. **GitLab URL**:
`YOUR_GITLAB_PROJECT_URL`

## Prerequisites

- ✅ Tag v0.3.0 pushed to origin
- ✅ [`docs/operations/release/release-notes-v030.md`](release-notes-v030.md) created
- ✅ [`docs/operations/release/CHANGELOG.md`](CHANGELOG.md) updated
- ✅ Canonical package artifacts built under `var/artifacts/packages/`

______________________________________________________________________

## Step 0: Build Canonical Package Artifacts

```bash
python -m scripts.run.run_package_build
```

This writes per-package wheel/sdist outputs under `var/artifacts/packages/<package>/` and a release
inventory at `var/artifacts/packages/build_manifest.json`.

______________________________________________________________________

## Step 1: Navigate to Release Page

1. Open GitLab: `YOUR_GITLAB_PROJECT_URL`
1. Click **"Deployments"** → **"Releases"** in left sidebar
1. Click **"New release"** button (top right)

______________________________________________________________________

## Step 2: Configure Release

### Tag Selection

- **Tag name**: Select existing tag `v0.3.0`
- **Or create from**: `master` branch (tag should already exist)

### Release Title

```text
di-effect v0.3.0 - Complete Ecosystem Architecture Refactor
```

### Release Notes

Copy content from [`docs/operations/release/release-notes-v030.md`](release-notes-v030.md) (full
content, all sections).

**Or use this summary**:

````markdown
# Release Notes - di-effect v0.3.0

- **Status**: Active
- **Last Updated**: 2026-04-08

- **Release Date**: 2026-02-20
- **Git Tag**: v0.3.0
- **Merge Commit**: caa78c5


## 🎉 Overview

This release represents a **complete architectural refactor** of the di-effect
ecosystem, establishing a production-ready dependency injection and effect
system with 30 packages across 5 tiers.

This is a **breaking release** requiring migration from previous versions.
See [Migration Guide](../../guides/usage/migration-guide.md) for details.


## 📦 Highlights

### Architecture
- **30 packages** across **5 tiers** (Tier 1-5)
- **Dao → Fa → Shu → Yong** layered architecture
- Core runtime as the only execution engine

### Quality
- ✅ **96.31% test coverage** (1436 tests passing)
- ✅ **Zero issues** (ruff/mypy/complexity)
- ✅ **27 policy gates** (all passing)

### Performance
- Singleton cache: **5.7 μs** (174K ops/s)
- Simple resolution: **39.6 μs** (25K ops/s)

### Documentation
- **157 SSOT markdown files**
- Complete migration guide
- Comprehensive installation guide


## 📥 Installation

**Method 1: Release Wheel (Recommended)**
```bash
python -m pip install di_effect_core-0.3.0-py3-none-any.whl
````

#### Method 2: Package Index

```bash
python -m pip install --index-url <your-package-index-url> "di-effect-core[all]==0.3.0"
```

Repo-local editable installs remain valid for local development, but they are not the release or
deployment surface.

______________________________________________________________________

## 📚 Documentation

- [Onboarding: Getting Started](../../onboarding/getting-started.md) - Installation and first-run guide
- [CHANGELOG.md](CHANGELOG.md) - Full changelog
- [release-notes-v030.md](release-notes-v030.md) - Detailed release notes
- [Onboarding: Getting Started](../../onboarding/getting-started.md) - Quick start guide
- [Docs Hub](../../README.md) - Documentation hub

______________________________________________________________________

## 🔥 Breaking Changes

- Complete architectural refactor
- All import paths updated to new package structure
- DI DSL binding now explicit: `di = di.use(injector)`
- `CircularDependencyError` removed; use `DependencyCycleError`

See [Migration Guide](../../guides/usage/migration-guide.md) for details.

______________________________________________________________________

## 🐍 Python Compatibility

- **Supported**: Python 3.6 - 3.13
- **Tested**: Full matrix (py36-py313)
- **Default Dev**: Python 3.12

______________________________________________________________________

## 🙏 Acknowledgments

Architecture Committee, Development Team, CFI Data Foundation

______________________________________________________________________

## Step 3: Upload Release Assets (Wheel Files)

### Option A: Upload All 30 Package Artifact Sets (Recommended)

Use `var/artifacts/packages/build_manifest.json` as the upload inventory. Each package artifact set
now lives under `var/artifacts/packages/<package>/`:

```text
var/artifacts/packages/di-effect-core/di_effect_core-0.3.0-py3-none-any.whl
var/artifacts/packages/di-effect-core/di_effect_core-0.3.0.tar.gz
var/artifacts/packages/di-effect-compat/di_effect_compat-0.3.0-py3-none-any.whl
var/artifacts/packages/di-effect-compat/di_effect_compat-0.3.0.tar.gz
... (repeat for all 30 packages)
```

### Option B: Upload Core Packages Only

Essential packages:

```text
di_effect_core-0.3.0-py3-none-any.whl
di_effect_compat-0.3.0-py3-none-any.whl
di_effect_stdlib-0.3.0-py3-none-any.whl
di_effect_data-0.3.0-py3-none-any.whl
```

### Asset Upload Process

In GitLab Release form:

1. Click **"Upload file"** button
1. Select wheel or sdist file(s) from `var/artifacts/packages/<package>/`
1. Repeat for all packages
1. Or drag-and-drop multiple files at once

______________________________________________________________________

## Step 4: Additional Configuration

### Release Type

- [x] **Tag**: v0.3.0 (existing)
- [ ] **Branch**: (leave empty if using tag)

### Milestone

- If project has milestones, link to "v0.3.0 milestone"
- Otherwise: leave empty

### Release Date

- **Released at**: 2026-02-20 (auto-filled from tag)

______________________________________________________________________

## Step 5: Publish Release

1. Review all information
1. Click **"Create release"** button

______________________________________________________________________

## Step 6: Verification

After release creation:

1. **Verify Release Page**

   - URL: `YOUR_RELEASE_URL`
   - Check release notes rendered correctly
   - Verify wheel files are downloadable

1. **Test Download**

```bash
# Download a wheel from GitLab
wget <your-release-download-url>/di_effect_core-0.3.0-py3-none-any.whl

# Install and test
python -m pip install di_effect_core-0.3.0-py3-none-any.whl
python -c "import sys; sys.stdout.write('ok\\n')"
```

### Verify Release Link

- Share with team: `YOUR_RELEASE_URL`

______________________________________________________________________

## Step 7: Team Notification

### Email Template

```yaml
Subject: di-effect v0.3.0 Released

Team,

di-effect v0.3.0 is now officially released! 🎉

📦 Release: <your-release-url>

Highlights:
- 30-package ecosystem complete
- 96.31% test coverage
- Zero lint/type errors
- Complete documentation

Installation:
python -m pip install --index-url <your-package-index-url> "di-effect-core==0.3.0"

Documentation:
- Getting Started: docs/onboarding/getting-started.md
- Quick Start: docs/architecture/framework-overview-quick-start-and-examples.md
- Release Notes: docs/operations/release/release-notes-v030.md

Questions? See your issue tracker or contact the team.

Best regards,
[Your Name]
```

Stable documentation targets for this template: [Getting Started](../../onboarding/getting-started.md), [Quick Start and Examples](../../architecture/framework-overview-quick-start-and-examples.md), and [Release Notes](release-notes-v030.md).

______________________________________________________________________

## Troubleshooting

### Cannot Create Release

**Problem**: "Tag does not exist" error **Solution**: Verify tag pushed to origin

```bash
git tag -l  # Check local tags
git push origin v0.3.0  # Push tag
```

### Upload Failed

**Problem**: File too large or network error **Solution**:

1. Upload smaller batches
1. Use GitLab API for bulk upload
1. Host wheels on shared network drive instead

### Release Notes Not Formatted

**Problem**: Markdown not rendering **Solution**: Ensure proper markdown syntax (no tabs, correct
headers)

______________________________________________________________________

## Alternative: CLI Release Creation

Using GitLab CLI (if installed):

```bash
# Install GitLab CLI

python -m pip install python-gitlab

# Create release via API

gitlab release create v0.3.0 \
  --tag-name v0.3.0 \
  --name "di-effect v0.3.0 - Complete Ecosystem Architecture Refactor" \
--description "$(cat docs/operations/release/release-notes-v030.md)" \
  --assets-links '[
    {"name": "di-effect-core wheel", "url": "..."}
  ]'
```

______________________________________________________________________

## Checklist

Before publishing:

- [ ] Tag v0.3.0 exists on origin
- [ ] [`docs/operations/release/release-notes-v030.md`](release-notes-v030.md) content prepared
- [ ] Wheel files accessible (30 packages)
- [ ] Release title and description ready
- [ ] Team notification email drafted

After publishing:

- [ ] Release page verified
- [ ] Wheel download tested
- [ ] Team notified
- [ ] Documentation links updated

______________________________________________________________________

## Next Steps

After release:

1. Monitor for installation issues
1. Update team documentation links
1. Prepare for the next release planning (v0.3.x or v0.4.0).

**Need Help?** Contact DevOps or see GitLab documentation.
