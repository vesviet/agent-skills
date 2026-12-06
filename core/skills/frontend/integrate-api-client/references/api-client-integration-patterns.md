# Integrate API Client - Extended Patterns & Procedures

> Companion reference for `core/skills/frontend/integrate-api-client/SKILL.md`

## 2026 API Integration Standards (Extended)

### Orval OpenAPI Codegen Pipeline

- Configure Orval as the code generation pipeline to automatically convert OpenAPI specifications into TanStack Query v5 queries, MSW (Mock Service Worker) mocks, and TypeScript types.
- Leverage the queryOptions pattern to write reusable, type-safe query configurations across components.
- Ensure that MSW mocks are updated and run in test and development environments when schemas change.
- CI step running Orval; fail if generated code differs from committed.

### React 19 use() vs TanStack Query

- Use React 19's `use()` hook to read promises directly in Server-rendered components, facilitating React Server Component (RSC) streaming and lazy data resolution.
- Keep TanStack Query for interactive client-side operations that require cache invalidation, background refetching, or request deduplication.
- Avoid nesting client-side query hooks when RSC-based streaming can resolve initial page load data.
- Lint rule banning `useQuery` in `"use client"` components that are RSC children; use `use()` in RSC.

### React 19 useActionState for Mutations

- Utilize React 19's `useActionState` hook for handling straightforward form actions and state updates.
- Keep `useMutation` from TanStack Query for complex mutations that require advanced cache manipulation, pagination updates, or optimistic UI responses.
- Ensure validation errors returned from actions are correctly bound back to the UI inputs.
- Lint rule: `useActionState` only for forms; `useMutation` for cache manipulation.

### Streaming AI Responses

- Handle streaming responses using `ReadableStream` and `TextDecoderStream` to parse chunked responses.
- Implement token-by-token UI updates via a `useReducer` pattern to avoid unnecessary re-renders during rapid stream updates.
- Provide clear cancellation hooks to allow users to abort active stream requests.
- `useReducer` pattern; batch updates; `React.startTransition` for non-urgent.
- `AbortController` wired to cancel button; cleanup on unmount.

## Extended Suggested Process

### 1. Inspect Existing API Usage

Find how the repo currently handles:
- Request construction
- Auth headers or session context
- Caching or stale-data behavior
- Error normalization
- Optimistic updates or invalidation

### 2. Define The Data Contract

Clarify:
- Endpoint or operation used
- Request payload
- Response shape
- Error cases the UI must handle
- Whether the call is query, mutation, or streaming-like behavior

### 3. Add Or Update The Client Layer

Implement the narrowest useful integration:
- Client helper or hook
- Request serialization
- Response mapping
- Cache key or invalidation logic when the repo uses it

### 4. Connect The UI

Wire the integration into the right layer:
- Page-level loader
- Container or view-model layer
- Mutation handler
- Form submit or interaction callback

### 5. Check State And Failure Behavior

Verify:
- Loading states are visible
- Retries are appropriate
- Stale data is invalidated correctly
- Failure messages are useful but safe
- Auth expiration or permission failures are handled intentionally

### 6. Add Tests

Use skill: `frontend-testing`

Cover:
- Success path
- API failure path
- Loading state
- Mutation side effects or cache updates

## Related

- `core/skills/frontend/add-page-route/SKILL.md` — Place the data integration into route flow
- `core/skills/frontend/add-ui-component/SKILL.md` — Render the integrated state in reusable UI
- `core/skills/frontend/frontend-testing/SKILL.md` — Add coverage for network-driven states
- `core/skills/repo-ops/review-code/SKILL.md` — Review data flow, auth, and error handling risk
- `core/skills/repo-ops/commit-code/SKILL.md` — Prepare the integration for delivery
- `core/skills/mobile/develop-mobile-app/SKILL.md` — Connect mobile clients with offline-first persistence (MMKV, WatermelonDB) and NetInfo synchronization
- Companion reference: `references/orval-tanstack-query-and-streaming-specs.md`
- Companion example: `examples/orval-query-and-streaming-mutation.ts`