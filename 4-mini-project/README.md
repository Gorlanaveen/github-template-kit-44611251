# AI-50 Ride-Hailing Trip Analyzer

## Problem

Ride-hailing operators need a quick way to identify trip-demand patterns, fare-per-kilometre differences, cancellations, and low ratings from trip logs.

## What the app does

1. Accepts a CSV containing the required trip fields and reports missing or invalid input.
2. Excludes zero/invalid-distance trips and trips with fare-per-kilometre above three times the median.
3. Computes KPIs and hour/zone tables with pandas, then displays charts and tables.
4. Sends only aggregate statistics—not the raw CSV—to Groq to create an operations brief or answer a follow-up.

## Run locally

From this directory, install `requirements.txt` and run `streamlit run app.py`. Set `GROQ_API_KEY` in the environment or Streamlit Secrets. The default model is `openai/gpt-oss-120b`; `GROQ_MODEL` can override it.

Use the included [sample trips](./data/trips.csv) for a local demonstration. This generated sample is synthetic, not real rider data.

## Prompts and implementation

- [Operations brief prompt](./prompt/operations_brief.txt)
- [Follow-up Q&A prompt](./prompt/followup_qa.txt)
- [Application source](./app.py)
- [Sample-data generator](./generate_sample_data.py)

The model is instructed to rely on computed tables only. AI-generated recommendations still require human review; the model must not be used to identify individual riders or drivers.

## Sample input and output

The included [synthetic CSV](./data/trips.csv) contains 320 generated trips. One planted edge case is trip `TRP-1001` with `distance_km = 0` and `fare = 120`; the analytics code excludes it as a zero/invalid-distance outlier. This behavior was verified by running the local analytics functions.

Local analytics output for the full sample file:

| Metric | Result |
|---|---:|
| Uploaded rows | 320 |
| Valid trips after exclusions | 316 |
| Excluded outliers | 4 |
| Cancellation rate | 13.29% |
| Low-rating share (rating <= 2) | 14.96% |
| Average rating | 3.85 / 5 |

The busiest analyzed hours were 17 and 19, with 31 trips each, followed by hour 9 with 26 trips. This is the deterministic pandas analytics output; a Groq-generated operations brief has not been captured because no API key was available for this verification.

## Testing and deployment status

Local function checks passed for CSV validation, outlier filtering, cancellation metrics, hour 23 parsing, missing-key handling, and prompt loading. The full interactive UI, chart rendering, Groq response generation, and Markdown download have not been tested here. See the [test log](./test-log.md) for per-case results.

The operations-brief prompt was strengthened to require zone/hour recommendations to cite the available trip count and cancellation rate and to avoid inferring missing values. Before/after AI output has not been measured yet, so improvement in generated output remains unconfirmed.

Streamlit Community Cloud deployment and a live URL are pending.
