# Prompt 04: Focused Python code review

## Weak prompt (before)

> Check this code and fix it.

## Improved prompt (after)

````text
Review the Python code below for one reproducible bug that directly prevents the stated behavior.

Context: [describe the expected behavior and how the code is run]
Code: [paste the smallest relevant code sample]

Return:
1. The specific bug and the evidence in the code.
2. The smallest safe patch.
3. A focused test that fails before the patch and passes after it.
4. Any assumptions or behavior you could not verify.

Do not claim tests were run unless you actually ran them. Do not rewrite unrelated code.
````

## Measured result

Not run as a separate prompt experiment. Evaluate against a known, non-sensitive code bug; record whether the diagnosis is reproducible and whether the proposed test distinguishes the bug. Add actual before/after scores to `score-sheet.md`.
