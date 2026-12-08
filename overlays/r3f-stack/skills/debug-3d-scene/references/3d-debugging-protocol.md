# Debug 3D Scene — Layer Classification & Diagnostics

Extended reference for [`../SKILL.md`](../SKILL.md).

## Systematic 6-Step 3D Triage

1. **Define Failure**: clarify visual vs interaction vs perf vs WebGL lifecycle issue and affected camera/scene/device profile.
2. **Classify Layer**: scene graph transforms, geometry/normals/UVs, materials/textures/shaders/decals, camera/frustum, raycasting/controls, or disposal/context lifecycle.
3. **Trace 3D State**: inspect local/world transforms, quaternion/matrix order, material sharing, `useFrame` subscriptions, and OBJ vs GLB differences.
4. **Check Shared-Risk Areas**: cloned vs shared materials, decal portals, texture flipY/color-space, negative scale winding, RAF/listener leaks.
5. **Test Narrow Hypothesis & Verify**: validate original path, sibling models, mobile/low-end GPU behavior, and unmount disposal stability.

## Tooling Notes

- **WebGPU**: Chrome 124+ DevTools Shader Editor for pipeline, binding group, and WGSL errors.
- **WebGL (Spector.js)**: development-only frame capture for draw calls and GL state inspection.
- **R3F DevTools**: live scene graph vertex, material, shader, and render-call counts.
