---
name: debug-3d-scene
description: Debug Three.js, React Three Fiber, WebGL, and WebGPU scenes by tracing scene graphs, transforms, raycasting, decals, shaders, and VRAM disposal. Use when fixing 3D render, clipping, or leak bugs.
version: 1.0.0
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code', 'run_build', 'run_dev_server', 'run_tests']
---

# Debug 3D Scene

Use this skill when a 3D experience behaves incorrectly and the fix depends on understanding scene state, transforms, asset wiring, or render lifecycle rather than only surface UI symptoms.

## When to Use

- a Three.js / R3F / WebGL / WebGPU scene has rendering bugs
- interaction or raycasting bugs in a 3D scene
- clipping, context loss, or camera math problems
- suspicious material/transform/render-loop behavior

## Core Rules

- capture the exact 3D symptom before changing code
- verify coordinate systems, transforms, and scene hierarchy instead of trusting visual intuition
- isolate whether the bug lives in assets, scene graph, interaction math, materials, or lifecycle
- treat shared materials, shaders, merged geometry, and reused interaction hooks as blast-radius multipliers
- verify the original issue and nearby scene regressions before closing the fix
- Utilize Chrome DevTools Shader Editor tab to inspect **WebGPU** pipelines and WGSL/TSL shader compilation errors natively.
- Use **Spector.js** in development strictly for **WebGL2** pipelines (it does not capture WebGPU) to replay draw calls frame-by-frame, disabling it in production.
- Leverage R3F DevTools to analyze scene graphs, geometry vertex counts, material types, and render call counts.
- Inspect common AI-3D-slop root causes early: `new Vector3()`/`setState()` inside `useFrame`, `SRGBColorSpace` applied to normal/ORM maps, sloppy `near`/`far` Z-fighting, shadow acne bias, and `material.dispose()` leaking attached textures.

## Suggested Process

Follow the detailed layer-classification checklist in [`references/3d-debugging-protocol.md`](references/3d-debugging-protocol.md):

1. **Define & Classify 3D Failure**: determine whether the symptom is visual, interactive, performance, or disposal/context lifecycle across scene graph transforms, geometry/normals/UVs, materials/shaders/decals, camera/frustum, or raycasting.
2. **Trace Real 3D State & Shared Risks**: inspect local/world transforms, quaternion/matrix order, reused materials, decal portals, texture flip/color-space, winding/negative scale, and missing unmount `.dispose()` / RAF cleanup.
3. **Form Narrow Hypothesis & Verify**: test one likely cause at a time and re-check the original flow, sibling assets, mobile/low-end GPU behavior, and unmount VRAM stability.
4. **2026 3D Diagnostics Tooling**: use Chrome 124+ DevTools Shader Editor (**WebGPU**), dev-only **Spector.js** frame/draw-call capture (**WebGL**), and `@r3f/dev-tools` (**R3F**) for vertex/shader/draw-call inspection.

## Output Format

Outputs must summarize the root cause and mitigation, and if the debug involves performance/memory bottlenecks, output must be accompanied by a `contracts/schemas/performance-audit.json` payload.

```markdown
# <Problem> - 3D Scene Debug Brief

## Symptom
- Expected behavior:
- Actual behavior:
- Affected scene / model / interaction:

## Failure Layer
- Suspected layer:
- Preserved behavior:

## Evidence
- Relevant files or systems:
- Transform / material / interaction observations:
- Shared-risk areas:

## Hypothesis
- Most likely root cause:
- Why:

## Verification
- Original issue re-checked:
- Nearby regressions re-checked:
- Residual risk:
```

## Common Rationalizations


| Rationalization Thought | Reality |
|---|---|
| "Guess shader or clipping fixes blindly without inspecting the live scene graph." | Trace transforms, bounding boxes, and WebGL draw calls via Spector.js / R3F DevTools first. |
| "Blame the fragment shader when the real defect is wrong matrix order or raycast layers." | Verify coordinate spaces, near/far frustum clipping, and layer masks systematically. |
| "Leave `webglcontextlost` unhandled or ignore leaked draw calls." | Diagnose GPU memory growth and frame drops with concrete frame-time/draw-call evidence. |


## Red Flags


- Trial-and-error material tweaks without inspecting scene graph transforms
- Unchecked raycast hit layer masks, frustum near/far ratios, or Z-fighting depths
- Missing WebGL/WebGPU context loss and draw-call count measurements
- Ignoring linear vs sRGB color space mismatches on loaded textures


## Failure Modes

- **Symptom misattributed to render layer**: a visual bug is treated as a render problem when the cause is data, layout, or asset format. **Mitigation:** always classify the failure layer (scene graph, geometry, materials, camera, interaction, lifecycle) before changing code; the Suggested Process step 2 enforces this.
- **Shared material or shader edited in isolation**: an edit to a shared material causes regressions in adjacent models. **Mitigation:** run the Shared-Risk Areas check (step 4) and verify neighboring models that reuse the same material; the blast-radius warning is in Core Rules.
- **GPU memory leak from missing dispose**: a debug fix that adds geometry/material/texture without cleanup leaks GPU memory. **Mitigation:** verify disposal paths in the lifecycle review (step 6); reject changes that add resources without matching `dispose()` calls.
- **WebGL context loss misattributed to a render bug**: a context loss is treated as a scene issue when the cause is the platform, not the scene. **Mitigation:** check `WEBGL_lose_context` events and platform limits; treat context loss as platform-side until proven otherwise.
- **R3F DevTools / Spector.js shipped in production**: a debug build accidentally ships with the dev hooks. **Mitigation:** verify the production build excludes Spector.js and R3F DevTools; the Core Rules for these tools call this out explicitly.

## Output Contracts

When this skill produces a structured handoff, emit:

- **`contracts/schemas/performance-audit.json`** when the debug surfaces a performance or memory bottleneck. The `verdict`, `metrics` (draw call count, GPU memory), and `findings` fields are required.
- For human-readable handoff, use the 3D Scene Debug Brief template in the existing Output Format block.

Skip structured emission when the debug only produces a single fix that does not cross a role boundary.
## Security Guardrails (OWASP ASI)

- **ASI05 RCE Guard**: do not execute dynamic shader code or WebGPU shader strings sourced from external content without strict schema validation; AI-generated shaders must compile in a sandboxed build before production.
- **ASI07 Inter-Agent Communication**: the debug brief is consumed by Frontend and 3D roles; do not include any 3D model paths that point outside the operator's own asset domain.
- **ASI09 Human-Agent Trust Exploitation**: do not present a debug summary as "root cause confirmed" without the actual scene-state evidence; surface unverified hypotheses as `[INFERENCE]`.
## Checklist

- [ ] exact 3D symptom captured
- [ ] likely failure layer classified
- [ ] real scene state inspected
- [ ] shared-risk areas checked
- [ ] narrow hypothesis tested
- [ ] original issue and nearby regressions re-checked
- [ ] Native WebGPU pipelines and shaders are inspected via Chrome DevTools Shader Editor when using WebGPU.
- [ ] Spector.js is integrated for dev-mode WebGL frame capture and disabled for production.
- [ ] R3F DevTools is utilized to monitor scene graph, vertex count, and render calls.

## Related Skills

- **optimize-3d-assets**: Improve source assets when geometry or texture quality is the real problem
- **troubleshoot-service**: Debug non-graphics runtime or integration issues around the scene
- **frontend-testing**: Add regression checks around interaction-sensitive fixes
- **review-code**: Review risky transform, shader, or lifecycle changes
- **navigate-service**: Map the 3D code path before debugging