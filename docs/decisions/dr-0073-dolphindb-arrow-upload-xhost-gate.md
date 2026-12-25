---
subject: di-effect:decision:dolphindb-arrow-upload-xhost-gate
role: decision
state: canonical
decision_id: DR-0073
decision_status: accepted
date: 2026-12-25
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
---

# DR-0073: The DolphinDB Arrow Upload Beyond Loopback Measured Across a VM Bridge

## Context

DR-0060 lists Arrow pull speed and type fidelity among the gates that bound the accepted
direction. DR-0065 measured the upload direction of the DolphinDB Arrow protocol only on
loopback: a pyarrow table upload was refused, a pandas upload stopped at DECIMAL64 and refused
timezone-aware columns, the string-to-decimal128 cast and exchange-local naive timestamps
passed, PKEY dedup and update worked, and a stream-table append of 100,000 rows took about a
millisecond. DR-0072 measured the pull beyond loopback and listed the upload direction beyond
loopback as still unmeasured. On 2026-12-25 the owner asked to continue the DR-0060 gate
measurement. This record states what the upload refusals, exact conversions and upload times
are when the client runs in a second host across the Parallels VM bridge.

## Decision

**The upload refusals and exact conversions do not change beyond loopback: pyarrow table
upload, direct DECIMAL128 and timezone-aware timestamps were refused with the same errors at
both positions, and the string-to-DECIMAL128 cast, exchange-local naive timestamp and PKEY
dedup and update arrived exact at both. The path changes only the transfer time: a
1,000,000-row upload took a median of 0.1137 s across the bridge against 0.0219 s on host
loopback, about 5.2 times, while a stream-table append of 100,000 rows stayed under a
millisecond at both positions.**

- **Setup.** DolphinDB 3.00.6 (LINUX_ABI ARM64, build 2026.07.07) in a Docker container on the
  host (OrbStack), its port published on 127.0.0.1:18848 and on the host's VM bridge address
  10.211.55.2:18848 only, with the trial licence and the image's default admin account. The
  client was dolphindb 3.0.6.4 with protocol "arrow" on Python 3.9.6, pandas 2.3.3 and pyarrow
  21.0.0, the same script and versions at both positions: on the host over loopback and in the
  Parallels macOS ARM64 guest (macOS 27.0.1, Apple M5 Max (Virtual), 6 vCPU, 12 GiB) at
  10.211.55.12 across the shared vmnet bridge. Three fresh-process runs were taken at each
  position.
- **Upload refusals.** A pyarrow Table upload failed at both positions with the client error
  "RuntimeError: Failed to read response header from the socket" and a closed socket; a direct
  pandas Decimal column of 38 digits failed with "ConversionError: The value ... must be of
  DECIMAL64 type"; a pandas timezone-aware timestamp failed with "ConversionError: Cannot
  convert from pandas extension dtype datetime64[ns, UTC]".
- **Exact conversions.** A pandas Decimal upload of 1234.9012 and 12345678.0123456789 arrived
  exactly and was received as DECIMAL64 at both positions; the exchange-local naive timestamp
  2026-12-18 09:30:00.123456 (01:30 UTC converted to Asia/Shanghai, timezone removed) arrived
  with exact nanoseconds as NANOTIMESTAMP; the string-to-decimal128 cast produced
  `12345678901234567890123456.789012345678`, `-0.000000000001` and `42.000000000001` exactly; the
  keyed table deduplicated the duplicate id to price 11.5, updated id 2 to price 99.5 and held
  2 rows.
- **Upload times.** Median of three runs with ranges: the 1,000,000-row upload (INT, DOUBLE)
  took 0.0219 s (0.0161 to 0.0268) on host loopback and 0.1137 s (0.0876 to 0.1378) from the
  guest, about 5.2 times; the 100,000-row stream-table upload took 0.0029 s (0.0022 to 0.0033)
  and 0.0050 s (0.0049 to 0.0243); the 100,000-row stream-table append took 0.0008 s (0.0004 to
  0.0009) and 0.0004 s (0.0003 to 0.0009); connect took 6.77 ms (5.21 to 7.11) and 6.40 ms
  (5.76 to 6.72). Every run saw count 100000 and sum 2499975000.0 on the stream table and
  count 1000000 and sum 249999750000.0 after the 1,000,000-row upload.

**What follows for the accepted direction.** The upload refusals and the exact conversions
are properties of the client and the protocol, not of the path; beyond loopback only the
transfer time of a bulk upload grows, about five times for a million rows on this bridge,
while a stream-table append is not affected. The second host is a guest on the same Mac, so the
figure shows the shape of the path effect, not a production network forecast.

## Alternatives Rejected

- **Treating the loopback upload figures as the beyond-loopback case.** The 1,000,000-row upload
  took 0.1137 s across the bridge against 0.0219 s on loopback.
- **Expecting the refusals to differ beyond loopback.** The pyarrow table upload, the DECIMAL64
  limit and the timezone-aware refusal produced the same errors at both positions.
- **Reading the 100,000-row stream upload timing as stable.** One guest run took 0.0243 s
  against 0.0049 and 0.0050 s; the median and all three runs are recorded.
- **Comparing the upload with the pull figure from DR-0072 as one number.** The pull and the
  upload are different directions with different payload sizes; each is recorded on its own.

## Consequences and Boundary

DR-0060 is updated in part: `relations.updated_by` lists DR-0061, DR-0065, DR-0067, DR-0068,
DR-0069, DR-0070, DR-0071, DR-0072 and DR-0073, and the passage DR-0073 adds under Evidence and
Revisit carries "(Added to by DR-0073.)" with its link; the rest of DR-0060 stays in force. No
requirement, package or behaviour changes; the specifications keep DR-0060's direction.

Still unmeasured: row, column and purpose grants (O3); HA stream write rate; licence billing
for a paid edition; the server on a second host; and a physical second host or wide-area
network.

## Evidence and Revisit

The repository owner asked on 2026-12-25 to continue the DR-0060 gate measurement, and the
Change `dolphindb-arrow-upload-xhost-gate` ran and records the measurement. Measured on one
host and its Parallels macOS guest on 2026-12-25 with DolphinDB 3.00.6 (LINUX_ABI ARM64, build
2026.07.07), dolphindb 3.0.6.4 with protocol "arrow", Python 3.9.6, pandas 2.3.3 and pyarrow
21.0.0. The script and raw results are in the ignored local evidence directory
`build/evidence/dolphindb-arrow-upload-xhost/`: `upload_probe.py`, `host_loopback_1.json` to
`host_loopback_3.json` and `guest_bridge_1.json` to `guest_bridge_3.json`.

Revisit when a gate reports (row and column grants, HA stream write rate, paid licence
billing); when a real second host is available to measure; or when the owner answers O3.
