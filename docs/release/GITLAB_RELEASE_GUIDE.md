# GitLab Release Creation Guide - v0.3.0

**Purpose**: Create official GitLab Release for di-effect v0.3.0
**GitLab URL**: http://192.168.64.101:18086/cfi-data-foundation/di-effect

## Prerequisites

- ✅ Tag v0.3.0 pushed to origin
- ✅ docs/release/RELEASE_NOTES_v0.3.0.md created
- ✅ docs/release/CHANGELOG.md updated
- ✅ All wheel files built (30 packages)

______________________________________________________________________

## Step 1: Navigate to Release Page

1. Open GitLab: http://192.168.64.101:18086/cfi-data-foundation/di-effect
1. Click **"Deployments"** → **"Releases"** in left sidebar
1. Click **"New release"** button (top right)

______________________________________________________________________

## Step 2: Configure Release

### Tag Selection

- **Tag name**: Select existing tag `v0.3.0`
- **Or create from**: `master` branch (tag should already exist)

### Release Title

```
di-effect v0.3.0 - Complete Ecosystem Architecture Refactor
```

### Release Notes

Copy content from `docs/release/RELEASE_NOTES_v0.3.0.md` (full content, all sections).

**Or use this summary**:

````markdown
# Release Notes - di-effect v0.3.0

- **Release Date**: 2026-02-20
- **Git Tag**: v0.3.0
- **Merge Commit**: caa78c5

______________________________________________________________________

## 🎉 Overview

This release represents a **complete architectural refactor** of the di-effect
ecosystem, establishing a production-ready dependency injection and effect
system with 30 packages across 5 tiers.

This is a **breaking release** requiring migration from previous versions.
See [Migration Guide](../ssot/guides/usage/02_MIGRATION_GUIDE.md) for details.

______________________________________________________________________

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

______________________________________________________________________

## 📥 Installation

**Method 1: Git Reference (Recommended)**
```bash
pip install git+ssh://git@192.168.64.101:1122/cfi-data-foundation/di-effect.git@v0.3.0#subdirectory=packages/di-effect-core
````

**Method 2: Clone + Editable**

```bash
git clone ssh://git@192.168.64.101:1122/cfi-data-foundation/di-effect.git
cd di-effect
git checkout v0.3.0
pip install -e packages/di-effect-core
```

**Method 3: Download Wheels**
Download wheel files from this release and install:

```bash
pip install di_effect_core-0.3.0-py3-none-any.whl
```

______________________________________________________________________

## 📚 Documentation

- [docs/INSTALL.md](../INSTALL.md) - Installation guide
- [docs/release/CHANGELOG.md](CHANGELOG.md) - Full changelog
- [docs/release/RELEASE_NOTES_v0.3.0.md](RELEASE_NOTES_v0.3.0.md) - Detailed release notes
- [docs/QUICKSTART.md](../QUICKSTART.md) - Quick start guide
- [docs/ssot/README.md](../ssot/README.md) - SSOT documentation

______________________________________________________________________

## 🔥 Breaking Changes

- Complete architectural refactor
- All import paths updated to new package structure
- DI DSL binding now explicit: `di = di.use(injector)`
- `CircularDependencyError` removed; use `DependencyCycleError`

See [Migration Guide](../ssot/guides/usage/02_MIGRATION_GUIDE.md) for details.

______________________________________________________________________

## 🐍 Python Compatibility

- **Supported**: Python 3.6 - 3.13
- **Tested**: Full matrix (py36-py313)
- **Default Dev**: Python 3.12

______________________________________________________________________

## 🙏 Acknowledgments

Architecture Committee, Development Team, CFI Data Foundation

🤖 Generated with Claude Code
Co-Authored-By: Claude <noreply@anthropic.com>

````

______________________________________________________________________

## Step 3: Upload Release Assets (Wheel Files)

### Option A: Upload All 30 Wheels (Recommended)

Navigate to each package dist directory and upload wheels:

```bash
packages/di-effect-core/dist/di_effect_core-0.3.0-py3-none-any.whl
packages/di-effect-core/dist/di_effect_core-0.3.0.tar.gz
packages/di-effect-compat/dist/di_effect_compat-0.3.0-py3-none-any.whl
packages/di-effect-compat/dist/di_effect_compat-0.3.0.tar.gz
... (repeat for all 30 packages)
````

### Option B: Upload Core Packages Only

Essential packages:

```
di_effect_core-0.3.0-py3-none-any.whl
di_effect_compat-0.3.0-py3-none-any.whl
di_effect_stdlib-0.3.0-py3-none-any.whl
di_effect_data-0.3.0-py3-none-any.whl
```

### Asset Upload Process

In GitLab Release form:

1. Click **"Upload file"** button
1. Select wheel file(s) from `packages/*/dist/`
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

   - URL: http://192.168.64.101:18086/cfi-data-foundation/di-effect/-/releases/v0.3.0
   - Check release notes rendered correctly
   - Verify wheel files are downloadable

1. **Test Download**

   ```bash
   # Download a wheel from GitLab
   wget http://192.168.64.101:18086/cfi-data-foundation/di-effect/-/releases/v0.3.0/downloads/di_effect_core-0.3.0-py3-none-any.whl

   # Install and test
   pip install di_effect_core-0.3.0-py3-none-any.whl
   python -c "from di_effect_core import Injector; print('✅ Works!')"
   ```

1. **Verify Release Link**

   - Share with team: http://192.168.64.101:18086/cfi-data-foundation/di-effect/-/releases/v0.3.0

______________________________________________________________________

## Step 7: Team Notification

### Email Template

```
Subject: di-effect v0.3.0 Released

Team,

di-effect v0.3.0 is now officially released! 🎉

📦 Release: http://192.168.64.101:18086/cfi-data-foundation/di-effect/-/releases/v0.3.0

Highlights:
- 30-package ecosystem complete
- 96.31% test coverage
- Zero lint/type errors
- Complete documentation

Installation:
pip install git+ssh://git@192.168.64.101:1122/cfi-data-foundation/di-effect.git@v0.3.0#subdirectory=packages/di-effect-core

Documentation:
- Installation Guide: docs/INSTALL.md
- Quick Start: docs/QUICKSTART.md
- Release Notes: docs/release/RELEASE_NOTES_v0.3.0.md

Questions? See GitLab issues or contact the team.

Best regards,
[Your Name]
```

______________________________________________________________________

## Troubleshooting

### Cannot Create Release

**Problem**: "Tag does not exist" error
**Solution**: Verify tag pushed to origin

```bash
git tag -l  # Check local tags
git push origin v0.3.0  # Push tag
```

### Upload Failed

**Problem**: File too large or network error
**Solution**:

1. Upload smaller batches
1. Use GitLab API for bulk upload
1. Host wheels on shared network drive instead

### Release Notes Not Formatted

**Problem**: Markdown not rendering
**Solution**: Ensure proper markdown syntax (no tabs, correct headers)

______________________________________________________________________

## Alternative: CLI Release Creation

Using GitLab CLI (if installed):

```bash
# Install GitLab CLI
pip install python-gitlab

# Create release via API
gitlab release create v0.3.0 \
  --tag-name v0.3.0 \
  --name "di-effect v0.3.0 - Complete Ecosystem Architecture Refactor" \
  --description "$(cat docs/release/RELEASE_NOTES_v0.3.0.md)" \
  --assets-links '[
    {"name": "di-effect-core wheel", "url": "..."}
  ]'
```

______________________________________________________________________

## Checklist

Before publishing:

- [ ] Tag v0.3.0 exists on origin
- [ ] docs/release/RELEASE_NOTES_v0.3.0.md content prepared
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
1. Update internal documentation links
1. Prepare for v0.3.1 or v0.4.0 planning

**Need Help?** Contact DevOps or see GitLab documentation.
