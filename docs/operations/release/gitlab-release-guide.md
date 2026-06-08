# GitLab Release Creation Guide

- **Status**: Active
- **Last Updated**: 2026-04-26

**Purpose**: Create one official GitLab Release for `di-effect v<semver>`. Keep release-specific
content in [CHANGELOG.md](../../../CHANGELOG.md) and
`docs/operations/release/release-notes-v<semver>.md`. Run `di-effect docs release prepare <semver>`
locally first; this guide stays generic.

## Prerequisites

- Tracked package versions, internal `di-effect-*` dependency floors, and package `requirements.txt`
  outputs are already aligned for `<semver>` (recommended:
  `di-effect docs release bump <version-or-part>` before release-doc editing).
- [CHANGELOG.md](../../../CHANGELOG.md) has a release section for `<semver>`.
- `di-effect docs release prepare <semver>` run.
- `docs/operations/release/release-notes-v<semver>.md` exists and is ready to finalize.
- `Package impact summary` blocks in changelog and release notes are aligned in package set and
  order.
- Canonical package artifacts built under `var/artifacts/packages/`.

---

## Step 0: Run Local Release Preparation

If the release train is not already aligned to `<semver>`, run the bump entrypoint first:

```bash
di-effect docs release bump <version-or-part>
```

This updates tracked package versions, internal `di-effect-*>=X.Y.Z` dependency floors, and any
affected `packages/*/requirements.txt` outputs before release-doc preparation.

```bash
di-effect docs release prepare <semver>
```

This scaffolds `release-notes-v<semver>.md` from [CHANGELOG.md](../../../CHANGELOG.md), builds
canonical package artifacts, reruns the deployment contract, and lints `CHANGELOG.md`,
[README.md](README.md), and the versioned release notes draft. Under the hood it runs
`di-effect repo package build` and rewrites `var/artifacts/packages/build_manifest.json`.

If you only need to reseed the draft release-notes file after changing package order in the
changelog, rerun the lower-level scaffold command instead:

```bash
di-effect docs release scaffold <semver>
```

---

## Step 1: Prepare Release Notes

1. Fill placeholders in `docs/operations/release/release-notes-v<semver>.md`.
1. Keep the `Package impact summary` table in the same package order as
   [CHANGELOG.md](../../../CHANGELOG.md).
1. Confirm [README.md](README.md) now points its current example to `release-notes-v<semver>.md`.
1. If you materially edit the release docs after `prepare`, rerun the contract and scoped lint:

```bash
di-effect repo package deployment-contract
di-effect docs check quality markdown-lint --cache \
  CHANGELOG.md \
  docs/operations/release/README.md \
  docs/operations/release/release-notes-v<semver>.md
```

---

## Step 2: Configure the GitLab Release

### Tag Selection

- **Tag name**: Select existing tag `v<semver>`.
- **Or create from**: your release branch, then push tag `v<semver>`.

### Release Title

```text
di-effect v<semver> - <release-title>
```

### Release Notes

Copy the full contents of `docs/operations/release/release-notes-v<semver>.md`.

If you need a minimal draft directly inside GitLab before pasting the full file, start from this:

```markdown
# Release Notes - di-effect v<semver>

- **Status**: Active
- **Last Updated**: <yyyy-mm-dd>

- **Release Date**: <yyyy-mm-dd>
- **Git Tag**: v<semver>
- **Merge Commit**: <merge-commit>

## Package impact summary

Copy the table from `docs/operations/release/release-notes-v<semver>.md` verbatim. Do not reorder
packages.
```

---

## Step 3: Upload Release Assets

Use `var/artifacts/packages/build_manifest.json` as the upload inventory. Each package artifact set
lives under `var/artifacts/packages/<package>/`.

### Example Artifact Paths

```text
var/artifacts/packages/di-effect-core/di_effect_core-<semver>-py3-none-any.whl
var/artifacts/packages/di-effect-core/di_effect_core-<semver>.tar.gz
var/artifacts/packages/di-effect-stdlib/di_effect_stdlib-<semver>-py3-none-any.whl
var/artifacts/packages/di-effect-stdlib/di_effect_stdlib-<semver>.tar.gz
```

### Asset Upload Process

1. Click **Upload file** in the GitLab release form.
1. Select wheel or sdist files from `var/artifacts/packages/<package>/`.
1. Repeat for all packages, or upload in batches.

---

## Step 4: Publish Release

Before clicking **Create release**, verify:

- **Tag**: `v<semver>`
- **Name**: `di-effect v<semver> - <release-title>`
- **Description**: pasted from `docs/operations/release/release-notes-v<semver>.md`
- **Released at**: `<release-date>`
- **Assets**: package artifacts from `var/artifacts/packages/`

---

## Step 5: Verify the Published Release

1. Open `YOUR_RELEASE_URL`.
1. Confirm release notes rendered correctly.
1. Confirm asset links download successfully.

### Smoke Test One Wheel

```bash
wget <your-release-download-url>/di_effect_core-<semver>-py3-none-any.whl
python -m pip install di_effect_core-<semver>-py3-none-any.whl
python -c "import sys; sys.stdout.write('ok\n')"
```

---

## Step 6: Notify the Team

### Email Template

```text
Subject: di-effect v<semver> Released

Team,

di-effect v<semver> is now officially released.

Release:
<your-release-url>

Highlights:
- <highlight-1>
- <highlight-2>
- <highlight-3>

Installation:
python -m pip install --index-url <your-package-index-url> "di-effect-core==<semver>"

Documentation:
- Getting Started: docs/guides/onboarding/getting-started.md
- Quick Start: docs/architecture/framework-overview.md#quick-start-guide
- Release Hub: docs/operations/release/README.md
- Release Notes: docs/operations/release/release-notes-v<semver>.md

Questions? See your issue tracker or contact the team.
```

Stable documentation targets for this template:
[Getting Started](../../guides/onboarding/getting-started.md),
[Quick Start and Examples][guide-framework-overview-quick-start-guide], and
[Release Hub](README.md).

---

## Troubleshooting

### Cannot Create Release

**Problem**: tag does not exist on origin.

**Solution**:

```bash
git tag -l
git push origin v<semver>
```

### Upload Failed

**Problem**: file too large or network error.

**Solution**:

1. Upload smaller batches.
1. Use GitLab API or CLI for bulk upload.
1. Host wheels on an internal artifact mirror if GitLab is not the delivery surface.

### Release Notes Not Formatted

**Problem**: Markdown did not render correctly.

**Solution**: paste the exact contents of `docs/operations/release/release-notes-v<semver>.md`
instead of reformatting the summary manually.

---

## Alternative: CLI Release Creation

If GitLab CLI or API tooling is available:

```bash
python -m pip install python-gitlab

gitlab release create v<semver> \
  --tag-name v<semver> \
  --name "di-effect v<semver> - <release-title>" \
  --description "$(cat docs/operations/release/release-notes-v<semver>.md)" \
  --assets-links '[
    {"name": "di-effect-core wheel", "url": "..."}
  ]'
```

---

## Checklist

Before publishing:

- [ ] Tag `v<semver>` exists on origin.
- [ ] `di-effect docs release prepare <semver>` run successfully.
- [ ] `docs/operations/release/release-notes-v<semver>.md` content prepared.
- [ ] [README.md](README.md) current example points to `release-notes-v<semver>.md`.
- [ ] `Package impact summary` block matches [CHANGELOG.md](../../../CHANGELOG.md) in package set
  and order.
- [ ] Wheel files accessible from `var/artifacts/packages/`.
- [ ] Release title and description ready.
- [ ] Team notification drafted.

After publishing:

- [ ] Release page verified.
- [ ] One wheel download tested.
- [ ] Team notified.
- [ ] Follow-up release planning started.

[guide-framework-overview-quick-start-guide]: ../../architecture/framework-overview.md#quick-start-guide
