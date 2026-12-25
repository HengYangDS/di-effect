# Design: DolphinDB Arrow Pull Beyond Loopback Measured Across the VM Bridge

## Context

DR-0060 names Arrow pull speed and type fidelity among its gates and states its figure as a
loopback measurement (one million rows in 0.11 seconds, exact DECIMAL32, 64 and 128 and
timezone-naive timestamps). DR-0065, DR-0069, DR-0070 and DR-0071 left the pull beyond loopback
unmeasured. `proposal.md` states why the record changes; DR-0072 records the results. This
design carries what the run measured and what stays open. No requirement, package or behaviour
changes.

The server was DolphinDB 3.00.6 (`dolphindb/dolphindb:v3.00.6`) in a throwaway container on the
host, its port published on `127.0.0.1:18848` and on the host's VM bridge address
`10.211.55.2:18848` only, with the trial licence and the image's default `admin` account. The
client was `dolphindb` 3.0.6.4 on Python 3.9.6 with pandas 2.3.3 and pyarrow 21.0.0, the same
script, client version and server at both positions: on the host over loopback, and in the
Parallels macOS guest (macOS 27.0.1, Apple M5 Max (Virtual), 6 vCPU, 12 GiB) at 10.211.55.12
across the shared vmnet bridge. The guest has no Docker, so the server stayed on the host and
the pull path is what crosses the bridge. Host load was high and uncontrolled (load average 46
to 63 from other sessions' work); the guest's load average was 0.6.

Two databases of three trading-day partitions of 1,000,000 rows were seeded over loopback:
`ag` with DATE, SYMBOL, TIMESTAMP, DECIMAL64(4), LONG and DECIMAL128(12) columns, and `ag_plain`
with the DOUBLE and LONG columns of DR-0060's loopback figure (DATE, SYMBOL, TIMESTAMP, DOUBLE,
LONG, DOUBLE, DOUBLE, DOUBLE). A one-row shared table carried the boundary values
DECIMAL32(4) 1234.9012, DECIMAL64(10) 12345678.0123456789, DECIMAL128(12)
12345678901234567890123456.789012345678, TIMESTAMP 2026.12.18T09:30:00.123, NANOTIMESTAMP
2026.12.18T09:30:00.123456, DATE 2026.12.18 and STRING SH600000. Two samples were taken at each
position. The scripts and raw results are in `build/evidence/lake-arrow-beyond-loopback/`:
`seed.py`, `pull.py`, `host_loopback.json`, `host_loopback_2.json`, `guest_bridge.json` and
`guest_bridge_2.json`.

## Goals / Non-Goals

**Goals.** Measure one trading-day partition pull of 1,000,000 rows through the Arrow protocol
over loopback and across the VM bridge, for a DECIMAL table and a DOUBLE table, with the
connection time, a three-column projection, and the DECIMAL and timestamp values received.

**Non-Goals.** The server on a second host, a physical second host or wide-area network, the
upload direction, concurrency, and any requirement or package change.

## Measured results

| Part               | Result on this host                                                                                                                                                                                                                                                                                                                                                                                           | Evidence key                                                             |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| Connection         | 2.75 and 2.89 ms over loopback; 523.59 and 9.65 ms across the bridge (the first guest sample is an outlier, the second is the steady figure).                                                                                                                                                                                                                                                                 | `connect_ms`                                                             |
| DECIMAL table pull | 1,000,000 rows, 312,000,128 bytes in the frame. Cold 2.169 and 2.129 s over loopback, warm medians 2.167 and 2.130 s; across the bridge cold 2.028 and 2.228 s, warm medians 2.048 and 2.014 s. The path makes no measurable difference.                                                                                                                                                                      | `partition_pull.ag`                                                      |
| DOUBLE table pull  | 1,000,000 rows, 120,000,128 bytes in the frame. Cold 0.070 and 0.086 s over loopback, warm medians 0.046 and 0.057 s; across the bridge cold 0.355 and 0.286 s, warm medians 0.485 and 0.271 s. The bridge costs about 0.2 to 0.44 s more per partition, five to ten times the loopback time.                                                                                                                 | `partition_pull.ag_plain`                                                |
| Three-column pull  | `sym`, `ts` and the DECIMAL64 `price` of one partition: 0.704 and 0.700 s over loopback, 0.692 and 0.778 s across the bridge.                                                                                                                                                                                                                                                                                 | `three_column_pull`                                                      |
| Type fidelity      | At both positions the Arrow protocol returned a pandas DataFrame with the same dtypes and the same values: DECIMAL32 1234.9012, DECIMAL64 12345678.0123456789, DECIMAL128 12345678901234567890123456.789012345678 as Decimal objects, TIMESTAMP 2026-12-18 09:30:00.123000 and NANOTIMESTAMP 2026-12-18 09:30:00.123456 as naive datetime64[ns], DATE 2026-12-18.                                             | `fidelity`, `partition_pull.*.dtypes`                                    |
| Partition values   | The DECIMAL table's `price` arrived as 10.0000 to 19.9900 and its first `amount` as 12345678901234568244756480.000000000000, both equal to the server's own rendering; the pull's dtypes and byte counts are identical at the two positions. The seed built `amount` from a floating-point expression on the server, so the partition value differs from the literal boundary value the fidelity row carries. | `partition_pull.ag.price_min_max`, `amount_first`, `server_amount_first` |
| Memory             | Peak RSS 829.4 and 829.7 MB on the host, 815.4 and 815.5 MB in the guest.                                                                                                                                                                                                                                                                                                                                     | `peak_rss_mb`                                                            |

## Decisions

- **The Arrow pull's cost beyond loopback depends on the column types.** A DOUBLE partition
  that takes 0.046 to 0.057 s over loopback takes 0.27 to 0.49 s across the VM bridge, about
  five to ten times; a DECIMAL partition takes about 2.1 s at both positions, so its cost is in
  the values themselves and not in the path.
- **Type fidelity is the same beyond loopback.** DECIMAL32, DECIMAL64, DECIMAL128, millisecond
  and nanosecond timestamps and dates arrive with identical dtypes and values at both positions;
  the protocol returns a pandas DataFrame in both.
- **The bridge figure is a VM bridge, not a physical network.** The second host is a Parallels
  guest on the same Mac; the server stayed on the host and only the client crossed the bridge.
- **DR-0060 stays accepted.** DR-0072 is added to `updated_by` and its mark is placed on the
  passage it adds; no requirement changes.

## Risks / Trade-offs

- Host load was 46 to 63 during the runs, so the loopback figures are noisier than the guest's;
  two samples per position bound the spread but do not remove it.
- The guest's first connection took 523.59 ms; only the second sample (9.65 ms) is read as the
  steady connection time.
- The DECIMAL partition's 2.1 s was not broken down between server-side generation and
  client-side conversion; only its independence from the path is measured.
- The server was published on the host's loopback and VM bridge addresses with the image's
  default `admin` account and the trial licence, for the duration of the measurement only.

## Open questions

None for this record. The remaining DR-0060 gates are listed in DR-0072's Consequences and
Boundary.
