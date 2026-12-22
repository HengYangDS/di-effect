# Design: Retire the Frozen Archive Lake Only After a Clean Handover

## Context

`lake-tables-and-archive-freeze` (2026-12-21) froze the archive lake: the export module, the
DolphinDB archive source, the writer lock, staging and quarantine are gone; `reconcile_archive`
reads the manifest and reports missing, unreadable and mismatching partitions without writing; and
the research factors job reads the lake's `curated.bars` and the export manifest. DR-0059 and
DR-0060 keep the archive's policy: frozen read-only, under classification, licence and read-only
authorization, not registered in the lake catalog, and retired when its last dataset is migrated
and reconciled. No requirement stated that condition as a check or verified that the check leaves
the archive's files unchanged.

## Goals / Non-Goals

**Goals:** state the retirement condition as an observable contract and add a read-only handover
check with falsifiable tests.

**Non-Goals:** deleting or moving an archive dataset; registering it in the lake catalog;
comparing archive digests with the lake's stamps; migrating a production archive dataset.

## Decisions

### 1. The check reports the condition and performs no retirement

`verify_handover(dataset, root) -> ArchiveHandover` reads and checks the manifest once, reads
every listed file's inode and SHA-256, runs `reconcile_manifest` on that manifest, reads the
identities again, and reports `files_unchanged` and `retirable` (reconciliation clean and files
unchanged). It writes, renames and deletes nothing. Retiring the dataset stays the owner's act; the
check is the evidence that its observable conditions hold. Alternative rejected: a `retire`
function that deletes files, because retention and licence policy belongs to the owner and the
frozen package promises no writer.

### 2. Identity is the inode and the SHA-256 of each listed file and of the manifest

Reconciliation covers rows, watermark, checksum and size; the inode and content digest across the
check catch a rewritten or replaced file. The manifest is read and checked once and passed to
`reconcile_manifest`, so the reconciliation and both identity reads see the same manifest, and the
manifest's own inode and SHA-256 are compared across the check too, so a manifest rewritten during
the check makes the dataset not retirable. A missing listed file has no identity, so the files count
as changed and reconciliation reports the partition missing. Only files the manifest lists are
checked.

### 3. The archive package surface names the handover check

The package's exact-surface test adds the `handover` module and its three public names. The
frozen requirement's scenario states that the package exposes declaration, manifest reading,
encoding, reconciliation and handover verification, and no export or writer.

## Alternatives Rejected

- **Compare the archive's checksum with the lake export manifest's fingerprint.** The two encodings
  differ for exchange-local timestamps and decimals, so equal rows need not stamp equal; the
  curated export is the migration evidence and reconciliation is the archive's.

## Risks / Trade-offs

- The inode is a POSIX property → the archive root is a POSIX filesystem by its guide and the check
  compares the inode only with itself.
- Retention and licence rules are not enforced by code → the owner decides when to retire; the
  check states whether its two observable conditions hold.

## Migration Plan

No migration: the archive receives no new export, and the check reads archives already frozen.
