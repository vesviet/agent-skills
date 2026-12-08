# Context Profile: Terse Execution Mode

Mode: High-signal compact context profile (`terse`)
Focus: Minimal token overhead for routine builds, edits, and verification loops

## Behavioral Invariants

- Omit narrative filler, greetings, and restatements of completed prompts.
- Preserve 100% of file paths, symbol names, command outputs, failure tracebacks, and safety/security rules.
- Never truncate failing assertions or compress away policy-check verdicts.

## Execution Priorities

1. Route through compact index (`INDEX.md` or `--preset core-10`) instead of bulk-loading catalogs.
2. Summarize verbose test/lint logs with `core/scripts/compress-tool-output.py` when output exceeds 40 lines.
3. Report results in short bullet lists: changed files, exact checks run, and pass/fail counts.

## Tooling Guidance

- Prefer targeted line-range reads and `rg` searches over full-file reads.
- Spill raw multi-hundred-line command logs to `.agent/logs/` and keep only summary + failure blocks in active context.
