---
subject: di-effect:decision:lake-arrow-beyond-loopback-gate
role: decision
state: canonical
decision_id: DR-0072
decision_status: accepted
date: 2026-12-25
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
---

# DR-0072: DolphinDB Arrow Pull Beyond Loopback Measured Across the VM Bridge

## Context

DR-0060 lists Arrow pull speed and type fidelity among the gates that bound the accepted
direction and records its figure as a loopback measurement: one million rows pulled by Arrow in
0.11 seconds with exact DECIMAL32, 64 and 128 and timezone-naive timestamps. DR-0065, DR-0069,
DR-0070 and DR-0071 each left the pull beyond that loopback figure unmeasured. On 2026-12-25 the
owner asked to continue the DR-0060 gate measurement. This record states what the Arrow pull
does when the client crosses the Parallels VM bridge to a second host, with the server on the
first host.

## Decision

**Across a VM bridge the Arrow pull's cost depends on the column types: a DOUBLE partition of
one million rows takes 0.27 to 0.49 seconds against 0.046 to 0.057 seconds over loopback, a
DECIMAL partition takes about 2.1 seconds at both positions, and the DECIMAL and timestamp
values received are identical at both positions.**

- **Setup.** DolphinDB 3.00.6 in a throwaway container on the host, its port published on the
  host's loopback and VM bridge addresses only, with the trial licence; client `dolphindb`
  3.0.6.4 on Python 3.9.6 with pandas 2.3.3 and pyarrow 21.0.0, the same script and the same
  server on the host and in the Parallels macOS guest (macOS 27.0.1, Apple M5 Max (Virtual), 6
  vCPU, 12 GiB) at 10.211.55.12. The guest has no Docker, so the server stayed on the host and
  only the client crossed the bridge. Host load was 46 to 63 and uncontrolled; the guest's load
  average was 0.6. Two samples were taken at each position.
- **Connection.** Connecting took 2.75 and 2.89 ms over loopback and 523.59 and 9.65 ms across
  the bridge; the first guest sample is an outlier and the second is the steady figure.
- **DECIMAL table pull.** One trading-day partition of 1,000,000 rows (DATE, SYMBOL, TIMESTAMP,
  DECIMAL64(4), LONG, DECIMAL128(12); 312,000,128 bytes in the frame) took 2.169 and 2.129 s
  cold with warm medians of 2.167 and 2.130 s over loopback, and 2.028 and 2.228 s cold with
  warm medians of 2.048 and 2.014 s across the bridge. The path makes no measurable difference.
- **DOUBLE table pull.** The same partition shape with the DOUBLE and LONG columns of DR-0060's
  loopback figure (120,000,128 bytes in the frame) took 0.070 and 0.086 s cold with warm medians
  of 0.046 and 0.057 s over loopback, and 0.355 and 0.286 s cold with warm medians of 0.485 and
  0.271 s across the bridge: about 0.2 to 0.44 s more per partition, five to ten times the
  loopback time.
- **Three-column pull.** A projection of the symbol, the timestamp and the DECIMAL64 price of
  one partition took 0.704 and 0.700 s over loopback and 0.692 and 0.778 s across the bridge.
- **Type fidelity.** At both positions the Arrow protocol returned a pandas DataFrame with the
  same dtypes and values: DECIMAL32 1234.9012, DECIMAL64 12345678.0123456789 and DECIMAL128
  12345678901234567890123456.789012345678 as Decimal objects, a millisecond timestamp
  2026-12-18 09:30:00.123000 and a nanosecond timestamp 2026-12-18 09:30:00.123456 as naive
  datetime64[ns], and DATE 2026-12-18.
- **Partition values.** The DECIMAL table's price arrived as 10.0000 to 19.9900 and its first
  amount as 12345678901234568244756480.000000000000, both equal to the server's own rendering,
  and the pull's dtypes and byte counts are identical at the two positions. The seed built the
  amount column from a floating-point expression on the server, so the partition value differs
  from the literal boundary value the fidelity row carries.
- **Memory.** Peak resident memory was 829.4 and 829.7 MB on the host and 815.4 and 815.5 MB in
  the guest.

**What follows for the accepted direction.** The lake-side exporter's Arrow pull keeps its type
fidelity on a path whose round trip is several milliseconds, and its cost beyond loopback is
set by the values it carries: a DOUBLE partition costs about a quarter to half a second more
across the VM bridge, while a DECIMAL partition's about two seconds are in the values and not
in the path. DR-0060's ruling stays in force and no requirement changes.

## Alternatives Rejected

- **Reading the loopback figure as the cross-host figure.** DR-0060's 0.11 s for one million
  rows was measured on loopback with a DOUBLE schema; over the VM bridge the same schema took
  0.27 to 0.49 s and a DECIMAL schema about 2.1 s at both positions.
- **Running the server on the second host.** The Parallels macOS guest has no container runtime;
  the server stayed on the host and only the client crossed the bridge, so the measurement
  bounds the pull path and not a server-to-server network.
- **Reading the bridge as a physical network.** The second host is a Parallels guest on the
  same Mac over a shared vmnet bridge; the figures show the shape of the effect, not a
  wide-area forecast.
- **Treating one guest sample as the figure.** The first guest connection took 523.59 ms and
  its DOUBLE pulls were slower than the second sample's; both samples are recorded.

## Consequences and Boundary

DR-0060 is updated in part: `relations.updated_by` lists DR-0061, DR-0065, DR-0067, DR-0068,
DR-0069, DR-0070, DR-0071 and DR-0072, and the passage DR-0072 adds under Evidence and Revisit
carries "(Added to by DR-0072.)" with its link; the rest of DR-0060 stays in force. No
requirement, package or behaviour changes; the specifications keep DR-0060's direction.

Still unmeasured: row, column and purpose grants (O3); HA stream write rate; licence billing for
a paid edition; the server on a second host; a physical second host or wide-area network; and
the upload direction beyond loopback.

## Evidence and Revisit

The repository owner asked on 2026-12-25 to continue the DR-0060 gate measurement, and the
Change `lake-arrow-beyond-loopback-gate` ran and records the measurement. Measured on one host
and its Parallels macOS guest on 2026-12-25 with DolphinDB 3.00.6
(`dolphindb/dolphindb:v3.00.6`, trial licence), client `dolphindb` 3.0.6.4, pandas 2.3.3,
pyarrow 21.0.0 and Python 3.9.6 at both positions. The scripts and raw results are in the ignored
local evidence directory `build/evidence/lake-arrow-beyond-loopback/`: `seed.py`, `pull.py`,
`host_loopback.json`, `host_loopback_2.json`, `guest_bridge.json` and `guest_bridge_2.json`.

Revisit when a gate reports (row and column grants, HA stream write rate, paid licence billing);
when a real second host or a DolphinDB server on another host is available to measure; or when
the owner answers O3.
