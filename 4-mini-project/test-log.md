# Test Log — AI-50 Ride-Hailing Trip Analyzer

## Test Cases (Minimum 10 Required)

| ID | Test Scenario | Input / Action | Expected Behavior | Actual Result | Status |
|---|---|---|---|---|---|
| T01 | Valid sample dataset (>=300 rows) | Load `data/trips.csv` (320 rows) | Input validates, outliers excluded, analytics calculated; UI charts render | 320 rows loaded; 316 valid, 4 excluded, KPIs calculated. UI/charts not tested. | PARTIAL |
| T02 | Empty CSV file | Upload 0-byte or header-only CSV | Clear error message in UI; no crash | Empty and header-only inputs returned validation errors. UI display not tested. | PARTIAL |
| T03 | Missing required columns | Upload CSV missing `pickup_zone` and `fare` | Clear error listing missing columns | Validation returned missing-columns error. UI display not tested. | PARTIAL |
| T04 | Zero-distance outlier | Sample includes `TRP-1001`, `distance_km = 0`, `fare = 120` | Excluded before analysis; counted in outlier summary | Two zero/invalid-distance rows counted; zero-distance outliers excluded. | PASS |
| T05 | High fare/km outlier (>3x median) | Sample includes planted high-fare-per-km rows | Excluded before analysis; counted with reason | Two high fare/km rows counted and excluded. | PASS |
| T06 | Edge case: Cancelled trip with a fare | Sample includes `cancelled = Yes`, `fare = 150` | Handled without error; counted in cancellation metrics and noted | `cancelled_with_fare_count` was 1. | PASS |
| T07 | Midnight-crossing trip | Sample includes `start_time = 2026-11-03 23:52:00` | Parsed cleanly into hour `23`; included in heatmap | Hour `23` was present in the computed clean-trip data. UI heatmap not tested. | PARTIAL |
| T08 | Operations brief generation & MD export | Click "Generate Operations Brief", then download `.md` | Brief cites only computed numbers; downloads valid `.md` | Not run | PENDING |
| T09 | Table-grounded follow-up question | Ask about highest cancellation zone & an uncomputed rider ID | Answers zone rate accurately; refuses uncomputed rider info | Not run | PENDING |
| T10 | Missing / invalid `GROQ_API_KEY` | Call AI helper with a missing key | Clear configuration error without exposing secrets | Helper returned the expected missing-key message. UI display not tested. | PARTIAL |

---

## Prompt Change & Re-Test Report

- **Prompt Modified:** `prompt/operations_brief.txt`
- **Change Made:** Required each recommendation to cite the available `trip_count` and `cancellation_rate_pct` for its pickup-zone/hour window, and prohibited inferring missing values.
- **Re-Test Input:** `data/trips.csv` (320 rows)
- **Initial result:** No AI output captured.
- **Re-test result:** Not run; no Groq API key available. Whether the change improves generated recommendations remains unverified.

Local helper checks were run with the project's declared dependencies installed. Interactive Streamlit UI checks and Groq API calls were not performed.