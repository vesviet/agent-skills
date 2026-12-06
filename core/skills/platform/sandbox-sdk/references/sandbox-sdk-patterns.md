# Sandbox SDK - Extended Patterns & Procedures

> Companion reference for `core/skills/platform/sandbox-sdk/SKILL.md`

## Quick Reference

| Task | Method |
|------|--------|
| Get sandbox | `getSandbox(env.Sandbox, 'user-123')` |
| Run command | `await sandbox.exec('python script.py')` |
| Run code (interpreter) | `await sandbox.runCode(code, { language: 'python' })` |
| Write file | `await sandbox.writeFile('/workspace/app.py', content)` |
| Read file | `await sandbox.readFile('/workspace/app.py')` |
| Create directory | `await sandbox.mkdir('/workspace/src', { recursive: true })` |
| List files | `await sandbox.listFiles('/workspace')` |
| Expose port | `await sandbox.exposePort(8080)` |
| Destroy | `await sandbox.destroy()` |

## Core Patterns (Extended)

### Execute Commands

```typescript
const sandbox = getSandbox(env.Sandbox, 'user-123');
const result = await sandbox.exec('python --version');
// result: { stdout, stderr, exitCode, success }
```

### Code Interpreter (Recommended for AI)

Use `runCode()` for executing LLM-generated code with rich outputs:

```typescript
const ctx = await sandbox.createCodeContext({ language: 'python' });

await sandbox.runCode('import pandas as pd; data = [1,2,3]', { context: ctx });
const result = await sandbox.runCode('sum(data)', { context: ctx });
// result.results[0].text = "6"
```

**Languages**: `python`, `javascript`, `typescript`

State persists within context. Create explicit contexts for production.

### File Operations

```typescript
await sandbox.mkdir('/workspace/project', { recursive: true });
await sandbox.writeFile('/workspace/project/main.py', code);
const file = await sandbox.readFile('/workspace/project/main.py');
const files = await sandbox.listFiles('/workspace/project');
```

## 2026: Resource Constraints and Network Routing (Extended)

### Resource Limit Configuration

Secure your sandbox environments by setting strict limits on sandbox execution. Configure `timeout_ms` (capped at a maximum of `30000` ms), `memory_mb`, and `cpu_ms` during execution. Never execute untrusted code without these bounds.

```typescript
const result = await sandbox.runCode(code, {
  language: 'python',
  limits: {
    timeout_ms: 15000,
    memory_mb: 256,
    cpu_ms: 5000
  }
});
```

### Network Isolation and Callbacks

Cloudflare Sandbox features full network isolation by default, blocking direct internet access. When external requests are necessary (e.g. API access), configure and route them through the allowed host callback pattern via `env.SANDBOX`.

```typescript
const sandbox = getSandbox(env.Sandbox, 'isolated-network-env', {
  callbacks: {
    fetch: async (request) => {
      const url = new URL(request.url);
      if (allowedDomains.has(url.hostname)) {
        return await fetch(request);
      }
      return new Response('Blocked by network isolation policy', { status: 403 });
    }
  }
});
```

## Retrieval Sources

Your knowledge of the Sandbox SDK may be outdated. **Prefer retrieval over pre-training** for any Sandbox SDK task.

| Resource | URL |
|----------|-----|
| Docs | https://developers.cloudflare.com/sandbox/ |
| API Reference | https://developers.cloudflare.com/sandbox/api/ |
| Examples | https://github.com/cloudflare/sandbox-sdk/tree/main/examples |
| Get Started | https://developers.cloudflare.com/sandbox/get-started/ |

When implementing features, fetch the relevant doc page or example first.

## Required Configuration Reference

**wrangler.jsonc** (exact - do not modify structure):

```jsonc
{
  "containers": [{
    "class_name": "Sandbox",
    "image": "./Dockerfile",
    "instance_type": "lite",
    "max_instances": 1
  }],
  "durable_objects": {
    "bindings": [{ "class_name": "Sandbox", "name": "Sandbox" }]
  },
  "migrations": [{ "new_sqlite_classes": ["Sandbox"], "tag": "v1" }]
}
```

**Worker entry** - must re-export Sandbox class:

```typescript
import { getSandbox } from '@cloudflare/sandbox';
export { Sandbox } from '@cloudflare/sandbox';  // Required export
```

## Related

- `core/skills/platform/wrangler/SKILL.md` — Deploy containers bindings and monitor edge variables.
- `core/skills/platform/debug-workers-edge/SKILL.md` — Diagnose runtime execution issues on Cloudflare.
- `core/policies/execution-sandbox.md` — Tier 4 Managed Cloud Sandbox policy for universal resource quotas and containment standards.