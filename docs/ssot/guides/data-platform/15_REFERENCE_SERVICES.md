# Reference Services (Calendar, Symbology, Universe)

- **Doc ID**: DOC-DATA-047
- **Status**: Active
- **Owner**: Architecture Committee
- **Last Updated**: 2026-02-08
- **Reference map**: [00_INTRO/02_OVERVIEW.md](00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

> **Section Goal**: Define canonical reference services for multi-market, multi-asset quant workflows.

This document defines the reference-service layer that all pipelines rely on for
calendar alignment, symbology resolution, and universe membership under PIT rules.

## 1. Scope

> **Section Goal**: Identify what belongs to reference services (MECE boundary).

**In scope**:

- Trading calendars and sessions (day + night).
- Symbology and identifier mapping (vendor -> internal).
- Universe membership and membership events.
- Derivatives chains and roll rules (futures/options).
- FX and crypto market profiles (24x5 vs 24x7).

**Out of scope**:

- Vendor-specific data fields (adapters own that).
- Feature computation and factor logic (business layer).

______________________________________________________________________

## 2. Market Registry Service

> **Section Goal**: Normalize market, venue, and currency metadata.

| Capability         | Inputs          | Output | Notes                               |
| ------------------ | --------------- | ------ | ----------------------------------- |
| `market_profile`   | `market_id`     | dict   | Time zone, regime                   |
| `venue_profile`    | `venue_id`      | dict   | Exchange metadata                   |
| `currency_profile` | `currency_code` | dict   | ISO + settlement                    |
| `market_pack`      | `market_id`     | dict   | Default calendar/symbology/universe |

Rules:

- FX markets are modeled as 24x5 sessions.
- Crypto markets are modeled as 24x7 sessions.
- Packs are explicit; they do not auto-fill missing RunContext fields.

______________________________________________________________________

## 3. Calendar Service

> **Section Goal**: Standardize trading-day and session semantics.

| Capability         | Inputs                                         | Output       | Notes           |
| ------------------ | ---------------------------------------------- | ------------ | --------------- |
| `is_trading_day`   | `calendar_id`, `date`                          | bool         | Market-level    |
| `next_trading_day` | `calendar_id`, `date`                          | date         | Skips holidays  |
| `session_windows`  | `calendar_id`, `session_id`, `date`            | list[window] | Day + night     |
| `align_bar`        | `calendar_id`, `session_id`, `ts`, `frequency` | ts           | Enforces breaks |

Rules:

- Session windows are required to align minute bars.
- Calendars are time-zone aware and market-specific.

______________________________________________________________________

## 4. Symbology Service

> **Section Goal**: Provide deterministic symbol resolution with PIT.

| Capability       | Inputs                                   | Output          | Notes      |
| ---------------- | ---------------------------------------- | --------------- | ---------- |
| `resolve_symbol` | `symbology_id`, `symbol`, `as_of`        | `instrument_id` | PIT-bound  |
| `reverse_lookup` | `symbology_id`, `instrument_id`, `as_of` | `symbol`        | PIT-bound  |
| `list_mappings`  | `symbology_id`, `as_of`                  | list            | For audits |

Rules:

- Mappings are **time-bounded**; `as_of` is mandatory.
- No overlapping validity windows for the same symbol.
- FX pairs and crypto symbols are resolved by `venue_id` when required.

______________________________________________________________________

## 5. Universe Service

> **Section Goal**: Model membership events and PIT membership.

| Capability         | Inputs                      | Output              | Notes             |
| ------------------ | --------------------------- | ------------------- | ----------------- |
| `membership_as_of` | `universe_id`, `as_of`      | list[instrument_id] | PIT               |
| `membership_range` | `universe_id`, `from`, `to` | events              | Add/remove stream |
| `membership_diff`  | `universe_id`, `t1`, `t2`   | delta               | For rebalance     |

Rules:

- Universe is **event-based**, never a static list.
- Membership events are stored with effective_time.

______________________________________________________________________

## 6. Derivatives Chains

> **Section Goal**: Support futures rolls and option chains.

| Capability      | Inputs                             | Output       | Notes          |
| --------------- | ---------------------------------- | ------------ | -------------- |
| `future_chain`  | `underlying_id`, `as_of`           | list[future] | Expiry ordered |
| `roll_schedule` | `underlying_id`, `rule_id`         | events       | Roll windows   |
| `option_chain`  | `underlying_id`, `expiry`, `as_of` | list[option] | Strike ladder  |

Rules:

- Roll rules are explicit and versioned.
- Option chains are PIT-bound and instrument-type aware.

______________________________________________________________________

## 7. RunContext Integration

> **Section Goal**: Bind services to execution context.

RunContext fields required for reference services:

- `calendar_id`
- `session_id`
- `symbology_id`
- `universe_id`
- `as_of`
- `market`
- `asset_class`

Adapters and runners must fail early if any required reference id is missing.

______________________________________________________________________

## 8. Validation and Automation

> **Section Goal**: Ensure strong correctness guarantees with high automation.

Hard validation rules:

- Calendar sessions must cover all trading minutes for the given market.
- Symbology validity windows cannot overlap for the same symbol.
- Universe events must be strictly ordered by `effective_time`.
- Derivatives chains must resolve a contiguous set of expiries.

Automation targets:

- Pre-build daily session windows for fast alignment.
- Cache PIT snapshots per `as_of` to avoid recomputation.
- Auto-reconcile symbology changes with instrument master updates.

______________________________________________________________________

## 9. Version History

| Version | Date       | Notes                                     |
| ------- | ---------- | ----------------------------------------- |
| 0.2     | 2026-02-05 | Add market registry and FX/crypto regimes |
| 0.1     | 2026-02-05 | Initial reference services baseline       |
