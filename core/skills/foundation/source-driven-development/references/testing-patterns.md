# Testing Patterns

Standardized test structure, naming, mocking strategies, and language-specific examples.

## Universal Principles

- **Test Pyramid**: 70% unit / 20% integration / 10% E2E
- **Naming**: `describe("<unit>", () => { it("should <behavior> when <condition>", () => { ... }) })`
- **AAA Pattern**: Arrange → Act → Assert (one assert per test ideal)
- **Determinism**: No random, no time-dependent, no network calls in unit tests
- **Isolation**: Each test runs independently; no shared mutable state

## Test File Organization

```
tests/
├── unit/           # Pure logic, fast, no I/O
├── integration/    # DB, HTTP, message queue — real dependencies
├── contract/       # Pact/Specmatic consumer-driven contracts
├── e2e/            # Full user journeys (Playwright/Cypress)
├── pressure/       # Behavioral pressure scenarios (run-pressure-evals.py)
└── mutation/       # Mutation testing configs (Stryker/mutmut)
```

## JavaScript / TypeScript (Vitest/Jest)

```typescript
// unit/auth.test.ts
import { describe, it, expect, vi, beforeEach } from "vitest";
import { hashPassword, verifyPassword } from "@/lib/auth";

describe("auth", () => {
  describe("hashPassword", () => {
    it("should return bcrypt hash when given plain text", async () => {
      const hash = await hashPassword("secret123");
      expect(hash).toMatch(/^\$2[aby]\$\d+\$/);
    });
  });

  describe("verifyPassword", () => {
    it("should return true when password matches hash", async () => {
      const hash = await hashPassword("secret123");
      const ok = await verifyPassword("secret123", hash);
      expect(ok).toBe(true);
    });

    it("should return false when password does not match", async () => {
      const hash = await hashPassword("secret123");
      const ok = await verifyPassword("wrong", hash);
      expect(ok).toBe(false);
    });
  });
});
```

## Mocking Strategy

- **Prefer fakes over mocks**: Use in-memory implementations (e.g., `Map` for repo, `MSW` for HTTP)
- **Mock at boundary**: Mock external services (Stripe, AWS, DB), not internal modules
- **Contract tests**: Use Pact for consumer-driven contracts; verify provider side in CI

```typescript
// integration/user-service.test.ts
import { setupServer } from "msw/node";
import { http, HttpResponse } from "msw";

const server = setupServer(
  http.post("/api/users", () => HttpResponse.json({ id: "1", name: "Test" }, { status: 201 }))
);

beforeAll(() => server.listen());
afterEach(() => server.resetHandlers());
afterAll(() => server.close());
```

## Go (testing + testify)

```go
// internal/auth/service_test.go
package auth

import (
    "testing"
    "github.com/stretchr/testify/require"
)

func TestHashPassword(t *testing.T) {
    t.Parallel()
    hash, err := HashPassword("secret123")
    require.NoError(t, err)
    require.Regexp(t, `^\$2[aby]\$\d+\$`, hash)
}

func TestVerifyPassword(t *testing.T) {
    t.Parallel()
    hash, _ := HashPassword("secret123")
    require.True(t, VerifyPassword("secret123", hash))
    require.False(t, VerifyPassword("wrong", hash))
}
```

## Python (pytest)

```python
# tests/test_auth.py
import pytest
from auth import hash_password, verify_password

class TestAuth:
    @pytest.mark.asyncio
    async def test_hash_password_returns_bcrypt(self):
        hash_val = await hash_password("secret123")
        assert hash_val.startswith("$2b$")

    @pytest.mark.asyncio
    async def test_verify_password_matches(self):
        hash_val = await hash_password("secret123")
        assert await verify_password("secret123", hash_val)

    @pytest.mark.asyncio
    async def test_verify_password_mismatch(self):
        hash_val = await hash_password("secret123")
        assert not await verify_password("wrong", hash_val)
```

## Coverage Targets

| Layer | Line | Branch | Mutation |
|-------|------|--------|----------|
| Unit | ≥90% | ≥85% | ≥75% |
| Integration | ≥80% | ≥75% | ≥75% |
| Contract | 100% schemas | N/A | N/A |
| E2E | Critical paths only | N/A | N/A |

## Pressure Scenarios

Behavioral evals in `tests/pressure-scenarios/` — run via:
```bash
python core/scripts/run-pressure-evals.py --mode validate
python core/scripts/run-pressure-evals.py --mode replay --responses results.jsonl
```

## Related
- `references/definition-of-done.md` — quality gates
- `core/scripts/run-pressure-evals.py` — behavioral eval harness
- `core/scripts/validate-golden-evals.py` — golden benchmark validation