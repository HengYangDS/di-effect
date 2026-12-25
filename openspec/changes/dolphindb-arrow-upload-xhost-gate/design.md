# Design: DolphinDB Arrow Upload Beyond Loopback Measured Across a VM Bridge

## Context

DR-0065 measured the upload direction of the DolphinDB Arrow protocol only on loopback; DR-0072
measured the pull beyond loopback and listed the upload direction beyond loopback as still
unmeasured. `proposal.md` states why the record changes; DR-0073 records the results. This
design carries what the run measured and what stays open. No requirement, package or behaviour
changes.

The server was DolphinDB 3.00.6 (LINUX_ABI ARM64, build 2026.07.07) in a Docker container on the
host (OrbStack), its port published on 127.0.0.1:18848 and on the host's VM bridge address
10.211.55.2:18848 only, with the trial licence and the image's default admin account. The client
was dolphindb 3.0.6.4 (protocol "arrow") on Python 3.9.6 with pandas 2.3.3 and pyarrow 21.0.0,
the same script, client version and server at both positions: on the host over loopback and in
the Parallels macOS ARM64 guest (macOS 27.0.1, Apple M5 Max (Virtual), 6 vCPU, 12 GiB) at
10.211.55.12 across the shared vmnet bridge. Three fresh-process runs were taken at each
position. The script and raw results are in `build/evidence/dolphindb-arrow-upload-xhost/`:
`upload_probe.py`, `host_loopback_1.json` to `host_loopback_3.json` and `guest_bridge_1.json` to
`guest_bridge_3.json`.

## Goals / Non-Goals

**Goals.** Measure whether the upload refusals and exact conversions DR-0065 found on loopback
are the same across the bridge, and how long a bulk upload and a stream-table append take at
both positions.

**Non-Goals.** A physical or wide-area second host, the server on a second host, HA stream
write rate, paid-licence billing, row, column and purpose grants (O3), concurrency and any
requirement or package change.

## Measured results

The checks that refuse or convert are identical at both positions in all runs:

| Check                                | Host loopback                        | Guest across bridge              |
| ------------------------------------ | ------------------------------------ | -------------------------------- |
| pyarrow Table upload                 | refused: RuntimeError, socket closed | refused: same error              |
| pandas DECIMAL128 (38 digits) direct | refused: DECIMAL64 limit             | refused: same error              |
| pandas Decimal 32/64 digits upload   | exact, received as DECIMAL64         | exact, received as DECIMAL64     |
| pandas timezone-aware timestamp      | refused: datetime64[ns, UTC]         | refused: same error              |
| exchange-local naive timestamp       | exact nanoseconds, NANOTIMESTAMP     | exact nanoseconds, NANOTIMESTAMP |
| string to DECIMAL128 cast            | exact                                | exact                            |
| PKEY dedup and update                | 2 rows, updated price 99.5           | 2 rows, updated price 99.5       |

Timing, median of three runs with the runs in parentheses:

| Measurement                 | Host loopback                   | Guest across bridge             |
| --------------------------- | ------------------------------- | ------------------------------- |
| connect ms                  | 6.77 (5.21, 6.77, 7.11)         | 6.40 (5.76, 6.40, 6.72)         |
| 1,000,000-row upload s      | 0.0219 (0.0161, 0.0268, 0.0219) | 0.1137 (0.0876, 0.1137, 0.1378) |
| stream 100,000-row upload s | 0.0029 (0.0022, 0.0029, 0.0033) | 0.0050 (0.0049, 0.0050, 0.0243) |
| stream 100,000-row append s | 0.0008 (0.0004, 0.0008, 0.0009) | 0.0004 (0.0003, 0.0004, 0.0009) |

Every run saw the same server-side counts and sums: the 100,000-row stream table held count
100000 and sum 2499975000.0, and the 1,000,000-row upload held count 1000000 and sum
249999750000.0.

## Decisions

- **The upload refusals and exact conversions do not change beyond loopback.** The pyarrow
  table refusal, the DECIMAL64 limit of the pandas upload, the timezone-aware refusal, the
  exact string-to-DECIMAL128 cast, the exact exchange-local naive timestamp and the PKEY dedup
  and update behaved the same in the guest as on host loopback; they are client and protocol
  properties, not path properties.
- **A bulk upload pays the bridge; a stream append does not.** The 1,000,000-row upload took a
  median of 0.1137 s across the bridge against 0.0219 s on loopback, about 5.2 times; the
  100,000-row stream-table append stayed under a millisecond at both positions, and its upload
  rose from 0.0029 to 0.0050 s.
- **Connect time showed no bridge cost in this probe.** It was 6.77 ms on loopback and 6.40 ms
  in the guest, both dominated by session setup rather than the path.
- **DR-0060 stays accepted.** DR-0073 is added to `updated_by` and its mark is placed on the
  passage it adds; no requirement changes.

## Risks / Trade-offs

- The second host is a Parallels macOS guest on the same physical Mac over a shared vmnet
  bridge; the server stayed on the host and only the client crossed the bridge.
- Three fresh-process runs per position; the guest's 100,000-row stream upload had one outlier
  at 0.0243 s. Host load was high and uncontrolled from other sessions' work.
- The upload probe reconnected after each refusal that closed the socket; the refusal error
  text was recorded verbatim.

## Open questions

None for this record. Row, column and purpose grants stay O3, the owner's.
