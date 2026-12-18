# AI-made slide outline

## Ride-Hailing Trip Analyzer — demo presentation

1. **Problem** — Operators need a fast, consistent view of demand, fares, cancellations, and ratings from trip logs.
2. **Solution** — Streamlit interface for CSV upload, analytics, visualizations, and an AI-generated operations brief.
3. **Workflow** — Validate required columns; detect and exclude defined outliers; compute KPIs and zone/hour summaries; send aggregate statistics to Groq.
4. **Demonstration** — Load `data/trips.csv`, review the metrics and outlier summary, then generate the brief and ask a table-grounded follow-up.
5. **Responsible AI** — The model receives aggregate statistics rather than raw trip rows; review generated recommendations and do not use them to profile individuals.
6. **Testing and next steps** — Report actual test outcomes, failures, and the prompt-improvement retest; show the deployed app only after deployment.

## Verification note

The feature description was checked against `4-mini-project/app.py` and its prompt files. Demo results and test outcomes are deliberately not asserted; update this outline after completing the test log.
