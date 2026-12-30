---
name: configure-physics-collision
description: Configure fixed-timestep simulation, Continuous Collision Detection (CCD), collision layers, and substeps. Use when fixing physics tunneling or jitter.
allowed-tools: ['read_file', 'write_file', 'edit_file', 'create_file', 'search_code', 'run_build', 'run_tests', 'run_linter', 'execute_command']
version: 1.0.0
---

# Configure Physics Collision

Configure and optimize 2D and 3D physics simulation pipelines, collision matrices, Continuous Collision Detection (CCD), and spatial query routines for deterministic, jitter-free gameplay.

## When to Use

- Defining 2D/3D collision layer/mask matrices across actors, triggers, sensors, and debris
- Preventing high-velocity projectile tunneling via CCD or swept raycasts
- Optimizing broadphase cost with simplified colliders and zero-allocation spatial queries

## Core Rules

- **Fixed Timestep & Substepping Discipline**: Lock physics solver ticks to a deterministic interval ($60\text{Hz}$ or $120\text{Hz}$) with bounded kinematic substepping. Render frames must interpolate visual transforms between previous and current physics ticks rather than advancing physics on variable delta times.
- **Sparse Collision Matrix Layering**: Explicitly assign bitmask layers (e.g. `Player`, `Enemy`, `WorldStatic`, `Projectile`, `Trigger`, `Hitbox`) and disable non-interacting layer pairs in the broadphase matrix to minimize sweep-and-prune overhead.
- **CCD for High-Velocity Bodies**: Enable swept-sphere or speculative Continuous Collision Detection (CCD) on projectiles and high-speed actors whose per-tick displacement exceeds half their collider radius.
- **Contract Adherence**: Emit `contracts/schemas/implementation-result.json` upon completing physics and collision configurations.

## Suggested Process

### 1. Timestep, Solver Iterations & Substepping Setup
Configure the physics world tick rate ($\Delta t_{\text{fixed}} = 16.66\text{ms}$ or $8.33\text{ms}$), velocity/position solver iteration counts, and maximum allowed substeps per frame to prevent spiral-of-death freezes during CPU spikes.

### 2. Broadphase Collision Matrix & Collider Topology
Define named collision layers and masks in version-controlled project settings. Replace complex concave triangle meshes on dynamic bodies with compound primitive colliders (capsules, boxes, spheres, or convex hulls) to guarantee stable manifold generation.

### 3. Raycasting, ShapeCasts & Contact Normal Stabilization
Use pre-allocated, non-allocating spatial queries (`RaycastNonAlloc`, `PhysicsDirectSpaceState`) filtered by explicit layer masks:
- Filter contact normals by floor angle threshold ($\theta \le \theta_{\text{max\_slope}}$) to distinguish walkable ground from steep walls.
- Apply snap-to-ground rays and depenetration skin widths to eliminate seam catching on tiled or modular geometry.

### 4. CCD & Headless Tunneling Verification
Configure speculative or swept CCD on fast-moving bodies. Execute automated headless physics tests firing high-velocity colliders against thin geometry barriers to verify zero tunneling and consistent contact impulse resolution.

## Output Contracts

When completing physics and collision configuration, emit:
- `contracts/schemas/implementation-result.json`

## Checklist

- [ ] Physics tick rate and solver substep limits are locked to deterministic fixed intervals
- [ ] Broadphase collision matrix explicitly disables unneeded layer-pair evaluations
- [ ] High-velocity projectiles and actors use Continuous Collision Detection (CCD) without tunneling
- [ ] Raycasts and shape casts use zero-allocation buffers and explicit bitmask filters
- [ ] Kinematic contact normals stabilize slope walking, step-up snapping, and internal mesh seams
- [ ] Headless test suite validates collision responses and zero-tunneling invariants

## Common Rationalizations

| Rationalization Thought | Reality |
|---|---|
| "Enable mesh-vs-mesh convex collision on every visual prop." | High-poly dynamic colliders crush physics step time; use simplified primitives or compound hulls. |
| "Leave default matrix so every layer collides with every other layer." | Unfiltered broadphase pairs waste CPU and fire unwanted trigger spam across VFX/UI/debris. |
| "Use discrete detection for fast bullets and projectiles." | High-velocity thin objects tunnel right through walls without CCD or swept raycasts. |

## Red Flags

- Complex visual triangle meshes used directly as dynamic physics colliders
- Collision layer/mask matrix omits explicit isolation for triggers, debris, and sensors
- Fast projectiles/dashing actors lack CCD or swept segment collision checks
- Spatial raycasts/overlaps allocate temporary result arrays every physics tick

## Failure Modes

- **Fast-mover tunneling**: a projectile's per-tick displacement exceeds half its collider radius and passes through thin walls. Mitigation: enable swept-sphere or speculative CCD on high-velocity bodies and verify with headless tunneling tests against thin barriers.
- **Spiral of death**: a CPU spike makes the fixed-step accumulator demand more substeps than allowed, freezing or slowing the whole game. Mitigation: cap maximum substeps per frame and clamp the accumulated delta time.
- **Variable-delta physics**: solver ticks advance on render delta times, producing nondeterministic contact results and divergent replays/netcode. Mitigation: lock ticks to a fixed interval and interpolate visual transforms between physics ticks.
- **Seam catching**: the character controller snags on internal mesh seams and tiled modular geometry junctions. Mitigation: apply snap-to-ground rays and depenetration skin widths to smooth contact transitions.
- **Full broadphase matrix**: every layer pair stays enabled, flooding sweep-and-prune with useless candidate checks. Mitigation: explicitly disable non-interacting layer pairs in the broadphase matrix.
- **Unstable concave manifolds**: dynamic bodies use concave triangle-mesh colliders, generating jittery, unstable contact manifolds. Mitigation: replace with compound primitives (capsules, boxes, spheres, convex hulls).
- **Allocating raycasts**: per-query allocations in hot loops (`Raycast`, `PhysicsDirectSpaceState`) cause GC spikes. Mitigation: use pre-allocated, non-allocating query buffers with explicit layer-mask filters.

## Security Guardrails (OWASP ASI)

- **ASI04 Supply Chain**: physics engine versions (PhysX, Jolt, Box2D, engine built-ins) change solver behavior between releases, breaking determinism guarantees. Mitigation: pin exact engine/plugin versions and re-run headless determinism tests on any bump.
- **ASI06 Context & Memory Poisoning**: rigidbody velocities and transforms deserialized from saves or network snapshots can carry NaN/Inf or out-of-bounds values that explode the whole solver. Mitigation: validate deserialized physics state (finite values, sane magnitudes) before stepping the world.
- **ASI08 Cascading Failures**: a solver or substep failure mid-tick must not propagate corrupted transforms to rendering and gameplay. Mitigation: abort the tick, restore the last consistent state, and declare the failure to the coordinator before downstream systems run.
- **ASI07 Inter-Agent Communication**: physics configuration is consumed by gameplay, ECS, and performance roles. Mitigation: emit the schema-valid `implementation-result.json` contract so peers validate layer masks and tick settings before integrating.
- **ASI09 Human-Agent Trust Exploitation**: do not claim "zero tunneling verified" without evidence. Mitigation: report the headless high-velocity collision test results explicitly, including any unresolved edge cases.

## Related Skills

- **develop-gameplay-systems**: kinematic character controllers and fixed-tick movement loops
- **architect-ecs-systems**: batching spatial queries across contiguous component buffers
- **profile-game-performance**: profiling physics broadphase and solver frame budgets
- Companion reference: `references/continuous-collision-detection-and-substepping.md`
- Companion example: `examples/kinematic-physics-substepping.cpp`