# Prompt 05: Accurate portfolio review summary

## Weak prompt (before)

> Summarize this review and tell me what to do.

## Improved prompt (after)

```text
Summarize the portfolio review below for the student.

Separate confirmed findings from recommendations. Preserve the reviewer's distinction between a missing deliverable and an item the reviewer could not test. Do not add facts, claim deployment or testing is complete, or infer personal details.

Return:
- A short status summary
- A prioritized checklist of next actions
- Any limitations explicitly noted by the reviewer

Review:
{review_text}
```

## Measured result

Not run as a scored before/after experiment. Verify every statement against the source review, especially status versus recommendation; add actual scores to `score-sheet.md` after testing.
