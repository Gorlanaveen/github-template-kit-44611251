# AI-assisted coding evidence

## Issue found and fixed

The app loaded prompt files relative to the current working directory and looked under `prompts/`, but the repository stores them in `4-mini-project/prompt/`. This could prevent the operations brief and follow-up AI actions from loading their templates, especially when Streamlit is launched from a different directory.

I updated `load_prompt_template` in `4-mini-project/app.py` to resolve the prompt directory relative to the app file and to use the repository's actual `prompt/` directory.

## Model update

The portfolio review reported that `llama-3.1-8b-instant` was no longer available for free Groq API keys. I changed the default to `openai/gpt-oss-120b`. The existing `GROQ_MODEL` environment override remains available.

## How the issue was identified

I compared the `load_prompt_template` path in the source with the checked-in folder and prompt filenames. The mismatch is visible in the repository. No live Groq request has been run to verify credentials or model availability; record that separately after testing.

## Verification

- Static path comparison: fixed in source.
- Local helper checks passed for CSV validation and prompt loading. Interactive UI and Groq API verification remain pending; see [mini-project test log](../4-mini-project/test-log.md).
