# Test Log — AI-50 Ride-Hailing Trip Analyzer

## Test Cases (Minimum 10 Required)

| ID | Test Scenario | Input / Action | Expected Behavior | Actual Result | Status |
|---|---|---|---|---|---|
| T01 | Valid sample dataset (>=300 rows) | Upload `data/trips.csv` (320 rows) | Preview loads, outliers excluded, charts & KPIs render | | PASS / FAIL |
| T02 | Empty CSV file | Upload 0-byte or header-only CSV | Clear error message in UI; no crash | | PASS / FAIL |
| T03 | Missing required columns | Upload CSV missing `pickup_zone` and `fare` | Clear error listing missing columns | | PASS / FAIL |
| T04 | Zero-distance outlier | Row with `distance_km = 0`, `fare = 120` | Excluded before analysis; counted in outlier summary | | PASS / FAIL |
| T05 | High fare/km outlier (>3x median) | Row with `distance_km = 2.0`, `fare = 450` | Excluded before analysis; counted with reason | | PASS / FAIL |
| T06 | Edge case: Cancelled trip with a fare | Row with `cancelled = Yes`, `fare = 150` | Handled without error; counted in cancellation metrics and noted | | PASS / FAIL |
| T07 | Edge case: Midnight-crossing trip | Row with `start_time = 2026-11-03 23:52:00` | Parsed cleanly into hour `23`; included in heatmap | | PASS / FAIL |
| T08 | Operations brief generation & MD export | Click "Generate Operations Brief", then download `.md` | Brief cites only computed numbers; downloads valid `.md` | | PASS / FAIL |
| T09 | Table-grounded follow-up question | Ask about highest cancellation zone & out-of-scope rider ID | Answers zone rate accurately; refuses uncomputed rider info | | PASS / FAIL |
| T10 | Missing / invalid `GROQ_API_KEY` | Clear/invalidate key and trigger brief generation | Friendly UI error shown without exposing secrets or traceback | | PASS / FAIL |

---

## Prompt Change & Re-Test Report

- **Prompt Modified:** `prompts/operations_brief.txt`
- **Change Made:** Added explicit instruction requiring every driver allocation recommendation to pair a specific `pickup_zone` + `hour` window with its exact `trip_count` and `cancellation_rate_pct`.
- **Re-Test Input:** `data/trips.csv` (320 rows)
- **Honest Assessment:** *Record honestly after running—e.g., whether recommendations became more specific and verifiable against the hour × zone table, or if any formatting trade-offs occurred.*