---
name: source-driven-development
description: "Use when selecting frameworks, implementing library integrations, or writing code against APIs. Ground framework decisions in official documentation: verify, cite sources, flag unverified claims. Prevents hallucinated APIs, deprecated patterns, and version skew."
version: "1.0.0"
allowed-tools: [read_file, write_file, edit_file, create_file, search_code, execute_command]
owners:
  primary: [technical-lead, backend-developer, frontend-developer]
  supporting: [technical-architect, reviewer, qa-engineer]
---

# Source-Driven Development

Use this skill whenever making framework, library, or platform decisions. Every claim about external behavior must be grounded in official documentation with verifiable citations.

## When to Use

- Selecting/upgrading frameworks (React, Next.js, Django, Spring, etc.)
- Implementing library integrations (Stripe, Auth0, AWS SDK, etc.)
- Writing code against APIs (REST, GraphQL, gRPC, MCP)
- Adopting new language features or tooling

## Core Rules

- **Official Sources Only**: Docs from the project's official site, not blogs/StackOverflow
- **Version Pinned**: Cite specific version (e.g., "React 18.2.0 docs")
- **Verify Before Use**: Fetch and confirm before writing code
- **Cite Inline**: Every external API call references its doc URL
- **Flag Unverified**: Mark assumptions with `// UNVERIFIED:` comment

## Suggested Process

### 1. Identify Decision Point

```
Decision: "Use Next.js 14 App Router with Server Actions for mutations"
Stakes: HIGH (architectural, affects all frontend work)
```

### 2. Fetch Official Sources

```bash
# Fetch and cache official docs
webfetch "https://nextjs.org/docs/app/building-your-application/data-fetching/server-actions" --format markdown > docs/nextjs-server-actions.md
webfetch "https://nextjs.org/docs/app/api-reference/next-config-js" --format markdown > docs/nextjs-config.md
```

### 3. Extract & Verify Claims

| Claim | Source | Version | Status |
|---|---|---|---|
| "Server Actions support progressive enhancement" | nextjs.org/docs/.../server-actions | 14.2.0 | VERIFIED |
| "Server Actions work without JS enabled" | nextjs.org/docs/.../server-actions | 14.2.0 | VERIFIED |
| "Server Actions support file uploads" | nextjs.org/docs/.../server-actions | 14.2.0 | UNVERIFIED |

### 4. Implement with Citations

```typescript
// src/actions/upload.ts
// Source: https://nextjs.org/docs/app/building-your-application/data-fetching/server-actions#file-uploads (Next.js 14.2.0)
// VERIFIED: Server Actions support multipart/form-data via FormData

"use server";

export async function uploadFile(formData: FormData) {
  const file = formData.get("file") as File;
  // Source: https://nextjs.org/docs/app/api-reference/functions/cookies (Next.js 14.2.0)
  // VERIFIED: cookies() available in Server Actions
  const session = cookies().get("session");
  // ...
}
```

### 5. Flag Unverified Assumptions

```typescript
// UNVERIFIED: Assuming Server Actions work with React 19 RC
// Source needed: https://github.com/vercel/next.js/discussions/XXXXX
// Tracking issue: #1234
```

### 6. Automate Verification

```yaml
# .github/workflows/source-verification.yml
- name: Check for UNVERIFIED markers
  run: |
    if grep -r "UNVERIFIED" src/ --include="*.ts" --include="*.tsx"; then
      echo "UNVERIFIED claims found - resolve before merge"
      exit 1
    fi

- name: Verify cited URLs accessible
  run: |
    grep -r "https://" src/ --include="*.ts" -o | sort -u | xargs -I {} curl -sf {} > /dev/null
```

## Checklist

- [ ] Decision point identified with stakes level
- [ ] Official documentation URLs collected and version-pinned
- [ ] Claims extracted and verified against sources
- [ ] Implementation cites sources inline with version
- [ ] Unverified assumptions flagged with `// UNVERIFIED:` and tracking issue
- [ ] Automated verification in CI (URL accessibility, no UNVERIFIED in main)

## Common Rationalizations

| Rationalization Thought | Reality |
|---|---|
| "I know this library well enough" | Memory is fallible; versions change; verify every time |
| "The blog post says it works" | Blogs are often outdated; only official docs are authoritative |
| "TypeScript types will catch errors" | Types don't capture runtime behavior, deprecations, or removals |
| "We'll fix it if it breaks" | Version skew causes subtle bugs; verify upfront |

## Red Flags

- No official source cited for external API usage
- `// UNVERIFIED:` markers in main branch
- Cited URLs return 404 or redirect to different version
- Implementation uses features not in cited version
- Dependencies upgraded without source verification

## Failure Modes

- **Version Skew**: Code written for v1, deployed with v2. Mitigation: Lockfile + source verification per upgrade.
- **Hallucinated API**: Agent invents method that doesn't exist. Mitigation: `// UNVERIFIED:` flag + CI check.
- **Deprecated Pattern**: Using removed/renamed API. Mitigation: Verify against current version docs.

## Security Guardrails (OWASP ASI)

- **ASI01 Goal Hijack**: Malicious docs injection. Mitigation: Only fetch from allow-listed official domains.
- **ASI04 Supply Chain**: Unverified dependencies. Mitigation: Source verification extends to dependency docs.
- **ASI06 Context Poisoning**: Stale cached docs. Mitigation: Cache with TTL; re-fetch on version change.

## Related Skills

- **doubt-driven-development**: Apply doubt to unverified claims
- **constraint-driven-development**: Constrain decisions to verified sources
- **incremental-implementation**: Verify sources per slice
- **plan-technical-delivery**: Include source verification in delivery plan
- **agent-quality-gate**: Validate source citations at phase exit

## Output Contracts

- **`contracts/schemas/research-report.json`** — Verified official documentation sources, pinned versions, and citations
- **`contracts/schemas/assumptions-ledger.json`** — Tracked claims and remaining `UNVERIFIED` flags with tracking owners

## References

- See `references/testing-patterns.md` for verification test patterns
- See `references/definition-of-done.md` for acceptance criteria
- See `core/scripts/validate-skill-security.py` for supply chain checks