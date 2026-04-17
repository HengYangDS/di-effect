# Design: Data Platform Stage 2

---

## Overview

This change implements the multi-source fusion and CDC/PIT primitives for the di-effect data platform.

---

## Architecture

The system uses an IR-first approach to data integration:

1. Extractors produce raw data.
1. Transformers translate raw data to canonical IR payloads.
1. The Fusion engine merges multiple IR payloads based on common keys.
1. The Chronicle records every change as an event.
1. The PIT recovery logic replays events to restore state at any timestamp.

---

## Implementation Details

- Multi-source fusion PoC in `examples/solutions/data_platform`.
- CDC/PIT recovery verified via automated tests.
