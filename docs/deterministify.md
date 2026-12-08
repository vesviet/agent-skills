# Deterministify Playbook

Convert recurring markdown rules, review corrections, and repository conventions into deterministic, zero-token checks using `core/scripts/deterministify.py`.

## Purpose

Prose rules in documentation are expensive to keep in active context and easy to violate under long sessions. **Deterministify** extracts verifiable invariants from markdown files and structured rule specs, classifies them into deterministic check primitives, and generates standalone `unittest`/`pytest` test suites or validator CLI scripts so violations fail closed in local tests and CI.

## Rule Classification Model

`deterministify.py` classifies extracted statements into four deterministic check classes plus one explicit manual triage bucket:

| Class | Deterministic Check | Example Input / Pattern |
|---|---|---|
| `regex_ban` | Forbidden or required regex across matched files | ``NEVER use `mock_impl` in `src/*.py` `` |
| `file_invariant` | Path existence, non-existence, exact/max/min file counts, max line count, forbidden extensions | `` `docs/*.md` MUST be <= 200 lines `` |
| `structured_field` | JSON/YAML key-path checks (`exists`, `equals`, `in`, `matches_file`, `matches_regex`) | `` `package.json` key `version` MUST match `VERSION` `` |
| `markdown_invariant` | Required headings, YAML frontmatter delimiters, required callouts, forbidden text, regex | `` `docs/*.md` MUST have heading `## Verification` `` |
| `advisory_manual` | Normative prose lacking a concrete target path/glob or verifiable predicate | ``ALWAYS prefer clear module boundaries`` |

Rules classified as `advisory_manual` are never turned into guessed or hallucinated checks. Author a structured YAML/JSON rule block when a prose rule should become deterministic:

```yaml deterministify
rules:
  - kind: file_invariant
    statement: "VERSION file must exist"
    spec:
      path: VERSION
      check: exists
```

## CLI Workflow

### 1. Scan & Deduplicate (`scan`)

Ingest one or more markdown documents, directories, or `.json`/`.yaml` rule files:

```bash
python core/scripts/deterministify.py scan \
  --input core/rules/code.md \
  --input AGENTS.md \
  --out rules-manifest.json \
  --json
```

Duplicate rules with identical `(kind, spec)` are deduplicated under a deterministic ID (`<kind>-<sha256[:8]>`) with merged `sources` (`path:line`).

### 2. Generate Tests & Validators (`generate`)

Emit AST-verified (`ast.parse`-checked, zero `eval`/`exec`/`compile`/`shell=True`), pure-stdlib Python tests or standalone validators:

```bash
python core/scripts/deterministify.py generate \
  --manifest rules-manifest.json \
  --out-test tests/test_conventions_generated.py \
  --out-script scripts/check_conventions.py \
  --overwrite
```

- `--out-test`: generates a `unittest` / `pytest`-compatible test file (`TestDeterministifiedRules`).
- `--out-script`: generates a standalone CLI validator supporting `--repo-root`, `--json`, and `--self-test`.
- `--out-manifest`: writes the normalized JSON rule manifest.

### 3. Verify Compliance (`verify`)

Evaluate a manifest or raw `--input` files against a repository root:

```bash
python core/scripts/deterministify.py verify --manifest rules-manifest.json --repo-root . --json
```

- Exits `0` when all deterministic rules pass; exits `1` on any violation.
- Pass `--strict` to also fail closed (`exit 1`) if any `advisory_manual` rule remains unmechanized.

### 4. Self-Test (`--self-test`)

Run the built-in hermetic end-to-end pipeline (`scan` -> `generate` -> `verify` across all four deterministic classes in an isolated temporary directory):

```bash
python core/scripts/deterministify.py --self-test
```

## CI & Test Integration

1. Generate a test module into `tests/` with `--out-test` so `python -m pytest tests/ -q` enforces your deterministified rules automatically.
2. Or run a generated standalone validator script (`--out-script`) or `deterministify.py verify --manifest ...` as an independent CI step.

## Repository Pin Constraints

When using Deterministify inside `agent-skills` (version `6.3.0`), preserve the repository's pinned structural invariants:

- **29 Workflows**: Do **not** add new workflow files to `core/workflows/` without updating catalog pins. Playbooks for helper tooling live under `docs/` (such as `docs/deterministify.md`).
- **23 Registered Validators**: Do **not** append new entries to `VALIDATORS` in `core/scripts/validate-all.py`. Run `deterministify.py` standalone via `--self-test` and pytest suites.
- **63 Contract Schemas**: Do **not** add extra files under `core/contracts/schemas/`.
