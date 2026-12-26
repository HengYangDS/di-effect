---
subject: di-effect:decision:dolphindb-cold-volume-gate
role: decision
state: canonical
decision_id: DR-0079
decision_status: accepted
date: 2026-12-26
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
---

# DR-0079: DolphinDB Cold Volume (Tiered Storage) Measured on 3.00.6

## Context

DR-0078 adopted tiered storage for the DolphinDB windows: setRetentionPolicy with
hoursToColdVolume keeps the last hoursToColdVolume in volumes, moves older partitions to the
configured coldVolumes in DolphinDB's own format, read-only after migration, and the
background check runs hourly with each database checked once a day. DR-0078 recorded the
migration and deletion bands, the coldVolumes formats, and that the cloud cold volume is
documented only for S3 while Alibaba Cloud OSS was not measured; the cold-volume read
latency was left with the other unproved items. On 2026-12-26 the owner asked to continue
advancing the DR-0060 gate measurements. The cold-volume mechanism is the remaining item
measurable on this host without a vendor licence, a second host or an object-storage account.

A probe ran on DolphinDB 3.00.6 (build 2026.07.07, LINUX_ABI ARM64, community/trial licence)
in a Docker container over loopback, with coldVolumes set to a local directory. It created a
TSDB database partitioned by trade date over five synthetic days of 1,000,000 tick rows each
(2026.11.11, 2026.11.21, 2026.12.11, 2026.12.21, 2026.12.25), set the policy with retention
960 hours and hoursToColdVolume 168 hours, and ran moveHotDataToColdVolume() to trigger the
migration instead of waiting for the hourly check.

## Decision

**The cold-volume mechanism works on DolphinDB 3.00.6 community edition over loopback, and
the probe leaves the HDD, S3, OSS and scheduled-check questions open.** The measured results:

- **Configuration.** coldVolumes accepts only the documented forms: a local directory written
  in the file scheme with an absolute path, or an S3 directory in the s3 scheme; a bare
  filesystem path crashed the server at startup. With the file scheme on the cold directory
  the server logged TieredStorageMgmt init successfully.
- **Policy.** setRetentionPolicy(db, 300, 0, 168) was refused with "RetentionHour must be
  7*24 hours more than hoursToColdVolume." setRetentionPolicy(db, 960, 0, 168) was accepted.
  setRetentionPolicy(db, 900, 0, 168) was also accepted, although the documentation says the
  interval must be divisible by the partition granularity and 900 and 168 are not multiples
  of 24; whether an indivisible policy is honoured was not followed.
- **Migration.** moveHotDataToColdVolume() logged a check range of 2026.12.09 to 2026.12.18
  and moved the 2026.12.11 partition, 15 days old, to the cold volume; hot storage fell from
  90,036,540 to 72,026,723 bytes and the cold directory held 18,010,467 bytes. No other date
  moved.
- **Read-only.** After migration the partition stayed readable (1,000,000 rows), and an
  append and a delete into it were refused with openChunks failed, the chunk not allowed to
  write.
- **Deletion.** The 45-day-old 2026.11.11 partition, inside the documented deletion band of
  [now − retentionHours − 10 days, now − retentionHours), was not deleted by
  moveHotDataToColdVolume(); its row count stayed 1,000,000. The hourly scheduled check that
  the documentation says performs deletion was not waited for.
- **Latency.** Median of seven runs after clearAllCache(): the one-symbol one-hour range query
  took 2.09 ms hot and 1.88 ms cold after migration (2.05 ms before migration, while the
  partition was still hot); the full-day scan grouped by symbol took 0.99 ms before and
  1.02 ms after. The cold volume was a local directory on the same disk as the hot volume and
  the OS page cache was warm, so the figure shows no penalty on this setup and does not
  measure an HDD or S3 cold volume.

DR-0078's strategy stays unchanged. Still unmeasured: cold-volume read latency on an HDD or
S3; the OSS cold volume; the scheduled deletion check; HA stream write rate (needs an
enterprise trial licence); paid-licence billing (vendor quote); a DolphinDB server on a
second host; a physical second host or wide-area network.

## Alternatives Rejected

- **Treating the loopback cold-directory latency as the cold-tier latency.** The cold volume
  was on the same SSD with a warm OS page cache; the figure does not represent an HDD or an
  object store.
- **Treating the accepted policy as a deletion proof.** moveHotDataToColdVolume() migrated
  the partition and did not delete the partition in the deletion band; the scheduled check
  was not observed.
- **Treating the accepted indivisible interval as documented behaviour.** The documentation
  requires the interval to be divisible by the partition granularity; the server accepted
  900 against 168 once, and no effect was verified.

## Consequences and Boundary

DR-0060 is updated in part: relations.updated_by lists DR-0079, and the passage DR-0079 adds
under Evidence and Revisit carries "(Added to by DR-0079.)" with its link; the rest of
DR-0060 stays in force. DR-0078's storage and query strategy is not changed by this record.
No requirement, package or behaviour changes.

## Evidence and Revisit

Measured on 2026-12-26 on one host against dolphindb/dolphindb:v3.00.6 (3.00.6, build
2026.07.07, LINUX_ABI ARM64) in Docker over loopback. The script and raw results are in the
ignored local evidence directory build/evidence/dolphindb-cold-volume: probe_cold.py,
probe_cold_results.json and the server log excerpt server-log-excerpt.txt. Documentation read:
the DolphinDB setRetentionPolicy and moveHotDataToColdVolume pages and the tiered storage page
bundled in the image.

Revisit when the cold volume sits on an HDD or object storage; when Alibaba Cloud OSS is
tested as a cold volume; when the hourly retention check is observed; when a DolphinDB 3.x
release changes tiered storage; or when another DR-0060 gate reports.
