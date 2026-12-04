# Commit-Time Zero-Token Diff Auditor

`core/scripts/audit-git-diff.py` enforces deterministic, zero-token commit and branch diff hygiene before changes land in version control (`agent-skills` `5.12.0`).

## Purpose

Runtime hooks protect individual tool calls, while commit-time auditing verifies the consolidated staged index or commit range right before `git commit` or CI merge. It operates purely on local Git diffs, TaskContract JSON, trace span JSONL logs, and compiled regex signatures with zero LLM calls.

## Zero-Token Checks

1. **TaskContract Ownership & Forbidden Paths**: When `.agent/task-contract.json` (or `--contract` / `AGENT_TASK_CONTRACT_PATH`) is present, every changed file (including both old and new paths on renames/copies) is checked via `core/scripts/task-contract.py` (`forbidden_paths` overrides `owns`).
2. **Blind-Edit Detection**: When an active `trace_id` or trace span log exists (or `--strict` is set), every modified/renamed/copied file (`M`, `T`, `R`, `C`) must have a prior non-error read/view/search span (`read_file`, `view_file`, `grep`, etc.) with a matching normalized path (`src\app.py` and case variants normalize on Windows) occurring before any edit span on that file. Newly added (`A`) and deleted (`D`) files are exempt.
3. **Prompt-Injection Scan**: Scans added (`+`) lines inside diff hunks only (ignoring removed `-` lines and diff headers) for instruction-hijack markers (`<system>`, `<|im_start|>`, `[INST]`, `IGNORE PREVIOUS INSTRUCTIONS`, `SYSTEM PROMPT OVERRIDE`, role hijacks).
4. **Secret & Env-File Leak Scan**: Scans added (`+`) lines for credential patterns (`AKIA...`, `ghp_...`, `github_pat_...`, PEM private keys, provider API keys, Bearer tokens, hardcoded credential assignments) and blocks staged `.env`, `.env.*` (except `.env.example`), and `.dev.vars` files. Hex entropy checks are omitted on diffs so 32-hex `trace_id` values and commit SHAs do not trigger false positives.

## CLI Reference

```bash
python core/scripts/audit-git-diff.py [OPTIONS]
```

| Flag | Description |
|---|---|
| `--staged` | Audit staged index changes (`git diff --cached`). Default diff mode when `--diff-range` and `--verify-audit` are omitted. |
| `--diff-range <range>` | Audit a git revision range (e.g. `HEAD~1..HEAD`). Mutually exclusive with `--staged`. |
| `--repo-root <path>` | Target git repository root (defaults to current working directory). |
| `--contract <path>` | Explicit path to TaskContract JSON (overrides `AGENT_TASK_CONTRACT_PATH` and `.agent/task-contract.json`). |
| `--strict` | Fail closed (`exit 1`) if TaskContract or active trace spans are absent. |
| `--trace-id <hex>` | Active 32-hex trace ID (overrides `AGENT_TRACE_ID` and `contract.trace_id`). |
| `--spans-dir <dir>` | Override directory containing `<trace_id>.jsonl` span logs. |
| `--signing-key <key>` | UTF-8 HMAC-SHA256 key for OCSF 99001 audit logging and verification (overrides `AGENT_SIGNING_KEY`). |
| `--audit-log <path>` | Append an OCSF 99001 JSONL audit entry on both clean and blocked runs (overrides `AGENT_AUDIT_LOG_PATH`). |
| `--verify-audit <path>` | Verify the full `prev_hmac` -> `hmac` chain of an existing OCSF 99001 JSONL audit log. |
| `--format text\|json` | Output format (`text` default; `json` structured payload). |
| `--self-test` | Run hermetic end-to-end verification in a temporary directory. |

### Exit Codes

- `0`: Diff passed all checks, or `--verify-audit` confirmed an intact hash chain.
- `1`: One or more policy/diff violations detected, `--strict` missing contract or spans, or `--verify-audit` detected tampering/empty log.
- `2`: CLI usage error (e.g. both `--staged` and `--diff-range`), invalid git repository/range, malformed explicit TaskContract, or missing key/file on `--verify-audit`.

## Environment Variables

- `AGENT_SKILLS_ROOT`: Override pack root path when running hooks from an external repository.
- `AGENT_TASK_CONTRACT_PATH`: Override TaskContract file path.
- `AGENT_TRACE_ID`: Active trace ID used to locate `<trace_id>.jsonl`.
- `AGENT_SPANS_DIR` / `AGENT_TRACE_SPANS_DIR`: Override span directory.
- `AGENT_AUDIT_LOG_PATH`: Default JSONL path for OCSF 99001 audit events.
- `AGENT_SIGNING_KEY`: UTF-8 secret key for HMAC-SHA256 event signing and `--verify-audit`.

## OCSF 99001 HMAC-Chained Audit Logging

When `--audit-log` (or `AGENT_AUDIT_LOG_PATH`) is configured, `audit-git-diff.py` appends an OCSF `class_uid: 99001` record on both passing (`ALLOWED`) and blocked (`POLICY_DENIED`) runs, linking `prev_hmac` to the prior line's `hmac` (starting from `"0" * 64`) and embedding `trace: {"id": "<trace_id>"}` when a trace ID is active.

```bash
export AGENT_SIGNING_KEY="your-utf8-signing-secret"
python core/scripts/audit-git-diff.py --staged --audit-log .agent/audit/diff-audit.jsonl --format json
python core/scripts/audit-git-diff.py --verify-audit .agent/audit/diff-audit.jsonl --format json
```

## Manual Pre-Commit Hook Installation

`audit-git-diff.py` and its adapter template **never** write to or overwrite `.git/hooks/` automatically. Install the hook manually in any repository:

```sh
cp adapters/git/pre-commit.template .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
```

If using the hook from another repository, export `AGENT_SKILLS_ROOT=/path/to/agent-skills` in your shell environment.

## Self-Test

```bash
python core/scripts/audit-git-diff.py --self-test
```
