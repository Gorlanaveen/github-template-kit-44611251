# Prompt 02: Data-grounded operations brief

## Weak prompt (before)

> Analyze this ride data and recommend what we should do.

## Improved prompt (after)

```text
You are an operations analyst for a ride-hailing service. Write a concise Markdown brief using only the computed statistics provided below.

Include demand peaks, fare-per-kilometre patterns, cancellations and ratings, and driver-allocation recommendations. For every recommendation, cite the matching pickup zone, hour, trip count, and cancellation rate when those values exist in the tables.

Do not invent or recalculate figures. Do not mention or profile individual riders or drivers. If a requested detail is missing, say it is unavailable in the supplied statistics.

Computed statistics:
{stats_payload}
```

## Measured result

Not run yet. Compare the output against the computed tables; record unsupported claims, whether recommendations cite matching table rows, and before/after scores in `score-sheet.md`.
