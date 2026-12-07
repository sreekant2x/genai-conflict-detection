# Where the saved responses come from

No LLM API key was available when this submission was prepared, so the six files in this folder were not produced by an API call.
They were written by Claude Opus 5.5 (Anthropic), working inside a Claude Code session, answering each rendered prompt in
`prompts/rendered/<strategy>/<pair_id>.txt` and using only the abstract text in that prompt.

Caveat: the same session had already read the full papers to write the gold labels, so these answers are not fully
independent of the gold labels. To get a clean run, set `ANTHROPIC_API_KEY` and run
`python conflict_detect.py run --backend anthropic`; this overwrites the files here and the JSON in `outputs/`.
