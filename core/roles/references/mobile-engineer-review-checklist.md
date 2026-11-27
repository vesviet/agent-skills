## Review Checklist

This reference checklist provides detailed engineering, validation, and security criteria for mobile application engineering to meet 2027 Agentic SWE standards.

### New Architecture & Engine Invariants
- **Hermes Bytecode Ahead-Of-Time (AOT) Compilation**: Hermes engine is strictly enabled (`jsEngine: "hermes"`); JS source code is precompiled into Hermes bytecode (`.hbc`), ensuring cold-start Time-to-Interactive (TTI) < 1.5s on mid-tier Android devices.
- **Direct C++ JSI Pointer Invocations**: Native module calls execute directly via JavaScript Interface (JSI) memory bindings, eliminating the legacy asynchronous JSON bridge and serialization bottlenecks.
- **TurboModules Lazy Initialization**: Native dependencies export TurboModule specifications and load lazily on demand rather than eagerly during app initialization.
- **Bridgeless Mode Verification**: App runs with `newArchEnabled: true` and legacy bridge dependencies completely excised; all native event dispatching uses C++ event emitters.

### List Recycling & Virtualization Invariants
- **Mandatory FlashList Adoption**: All dynamic feeds and collections > 10 items use `@shopify/flash-list` instead of `FlatList` or unvirtualized `ScrollView`.
- **Calibrated `estimatedItemSize`**: Every `FlashList` instance declares an accurate `estimatedItemSize` based on median rendered row heights, preventing layout recalculation shifts.
- **Zero Blank Areas on Scroll Fling**: High-velocity scrolling flings maintain smooth 60/120 FPS frame rates with zero blank/white rectangular rendering lapses.
- **Stable Item Keys & Recycled Cell Safety**: Items use immutable entity IDs as keys (`keyExtractor`); items avoid local unmanaged state closures that corrupt state upon cell recycling.
- **`overrideItemLayout` Optimization**: Heterogeneous item rows with variable fixed heights implement `overrideItemLayout` to eliminate dynamic measurement overhead.

### Offline-First & State Invariants
- **Synchronous MMKV Key-Value Caching**: High-frequency preferences, session tokens, and feature flags use `react-native-mmkv` via direct JSI memory access; asynchronous `AsyncStorage` is eliminated.
- **Relational WatermelonDB SQLite Persistence**: Complex datasets (> 1,000 entities) are managed via WatermelonDB with observable RxJS queries, updating UI automatically on local record changes.
- **Network State Synchronization**: Connectivity listeners (`@react-native-community/netinfo`) are wired directly to TanStack Query's `onlineManager` to halt network polling when offline.
- **Optimistic Mutations with Atomic Rollbacks**: Offline user actions apply immediately to the local cache, persist in a durable mutation queue, and revert cleanly on unrecoverable 4xx API errors.
- **Background Sync Guardrails**: Background synchronization uses native schedulers (`BGTaskScheduler` on iOS, `WorkManager` on Android) with battery and metered network constraints.

### UI Thread Animation Invariants
- **Reanimated Worklet Thread Isolation**: Continuous gestures and layout animations execute on the native UI thread via React Native Reanimated worklets (`'worklet'`).
- **Zero JavaScript Thread Starvation**: JS thread utilization remains < 30% during gestures; frame render times stay within the 16.6ms (60 FPS) or 8.3ms (120 FPS) budget.
- **Shared Value Driven Animations**: Gesture handlers (`react-native-gesture-handler`) update `useSharedValue` pointers directly without roundtripping through JS state or React re-renders.
- **Physics-Based Transitions**: Layout changes use native springs (`withSpring`) or timing curves (`withTiming`) rather than manual setInterval or requestAnimationFrame loops.

### EAS Build & Signing Invariants
- **Environment Isolation in `eas.json`**: Build profiles (`development`, `preview`, `production`) maintain distinct native bundle identifiers (`com.company.app.dev` vs `com.company.app`) and isolated environment variables.
- **Zero Secrets in Version Control**: iOS Distribution Certificates, Provisioning Profiles, and Android Keystores are stored exclusively in EAS Credentials or encrypted vaults; `.keystore`, `.p12`, and `.jks` are in `.gitignore`.
- **Clean Reproducible Builds**: Cloud and local builds execute with deterministic lockfiles (`package-lock.json` or `yarn.lock`) and explicit Node/JDK toolchain pins.

### OTA Update Boundaries & Rollbacks
- **Cryptographic Fingerprint Runtime Versioning**: `runtimeVersion` policy is configured to `"fingerprint"`, preventing incompatible JS bundles from deploying to mismatched native binaries.
- **Strict Binary Barrier Enforcement**: OTA updates via EAS Update NEVER contain native module additions, permission changes, or native configuration updates; all native changes mandate full binary store builds.
- **Emergency Rollback Channel**: A documented rollback procedure exists to instantly republish a known-healthy update group or revert to embedded native code without store review delays.

### Apple App Store Guidelines Invariants
- **Guideline 4.3(b) Anti-Wrapper Differentiated Value**: App delivers tangible native platform functionality (device sensors, camera, biometrics, offline storage, widgets) beyond a basic web wrapper or raw LLM chat interface.
- **Guideline 1.2 AI User-Generated Content Moderation**: Apps generating AI content include an active in-app reporting button for every generated message, a blocking mechanism, a terms of service EULA, and a 24-hour review SLA.
- **Apple Privacy Manifest (`PrivacyInfo.xcprivacy`)**: Manifest accurately declares all accessed APIs (`NSPrivacyAccessedAPITypes` for UserDefaults, file timestamps) and tracking domains.

### Google Play Compliance Invariants
- **Generative AI Policy Disclosure**: Generative AI features are declared in the Google Play Console declaration form and accompanied by clear in-app user notifications.
- **Data Safety SDK Inventory**: All bundled third-party SDKs are audited for network transmission, user tracking, and data encryption practices matching the Google Play Data Safety form.
- **Zero AI-Generated Spam**: Store listings, app screenshots, icons, and descriptions are human-verified and free from deceptive AI-generated bulk artifacts.

### Crash & Symbolication Invariants
- **Hermes Bytecode De-obfuscation**: Hermes bytecode sourcemaps are uploaded to Sentry or Bugsnag during release builds to translate hexadecimal memory offsets into accurate TypeScript line numbers.
- **Native dSYM & ProGuard Mapping Upload**: iOS dSYM bundles and Android ProGuard/R8 `mapping.txt` files are archived and uploaded automatically during EAS post-build workflows.
- **Production Telemetry & Crash Alerting**: Crash reporting is initialized before the first UI render; breadcrumbs capture offline transition events and network status without logging PII.


### Mobile AI-Generated Code Validation (When AI Tools Contributed)
- **Risk Tier Classification**: Classify edits into `High` (Keychain/Keystore, biometrics, IAP/payment, deep links), `Medium` (camera/push/navigation/offline sync), or `Low` (presentational UI), matching manual verification depth to tier.
- **Platform SDK & Native API Verification**: Verify every SwiftUI/UIKit/Jetpack Compose/JSI API symbol against installed Xcode/Android SDK headers — zero hallucinated platform calls or mixed iOS/Android conditionals.
- **JSI / FFI Bridge Memory Safety**: Audit all React Native TurboModule C++ bindings and Flutter FFI structs for retain cycles, null pointer dereferences, and main-thread blocking.
- **Flutter AOT Binary Size Check**: Run `flutter build --analyze-size` on Flutter modules when AI-generated packages are added to confirm tree shaking succeeds without native bloat.
- **Accessibility & Dynamic Type Parity**: Test VoiceOver (iOS) and TalkBack (Android) focus order, minimum `44×44pt` / `48×48dp` touch targets, and Dynamic Type / font scaling up to `200%`.

### On-Device AI & Agent Hosting Architecture
- **OS Framework Default**: Prefer first-party on-device engines (`Apple Foundation Models` on iOS 26+ with A17 Pro / M-series gating, `Android AICore + Gemini Nano` via ML Kit GenAI) before bundling third-party weights (`llama.cpp`, `MLX`, `ExecuTorch` 4-bit GGUF).
- **Off-Main-Thread Inference Isolation**: Execute custom native LLM inference inside a dedicated C++/Swift/Kotlin background service; invoke JS/Dart only over a lightweight control/streaming bridge.
- **Hybrid Routing Policy & Cloud Escalation**: Route offline/low-latency/PII tasks locally and escalate complex multi-modal reasoning via privacy-preserving endpoints (e.g., Apple Private Cloud Compute); document explicit fallback on unsupported hardware.
- **SDUI Agent Layout Verification**: Verify Server-Driven UI (SDUI) schema validation, unknown component fallback rendering, and thermal/battery overhead caps (`< 5%` active session drain overhead per benchmark).

### Privacy-Preserving ML (Federated Learning & Differential Privacy)
- **Resource-Aware FL Scheduling**: Trigger local LoRA / split-learning rounds exclusively when charging, on unmetered Wi-Fi, and battery $> 20\%$.
- **Secure Aggregation & Differential Privacy Calibration**: Protect client gradient updates with cryptographic secure aggregation and calibrated Gaussian/Laplace noise enforcing per-user privacy budget tracking ($\sum \varepsilon_i \le \varepsilon_{\max}$).
- **Mandatory Regulatory Compliance & Opt-Out**: Complete DPIA prior to FL on financial/health signals, expose clear user opt-out switches, and disclose $\varepsilon$ parameters per GDPR Art. 13 and CCPA.

### Quantitative Thresholds & Verification Oracles
- **Startup & Rendering Budgets**: Cold-start TTI $< 1.5\text{s}$ ($\text{TTI} = t_{\text{interactive}} - t_{\text{launch}}$), JS thread utilization $< 30\%$ during fling gestures, frame budget $\le 16.6\text{ms}$ ($60\text{ FPS}$) or $\le 8.3\text{ms}$ ($120\text{ FPS}$), zero dropped UI frames on FlashList flings ($N > 10$).
- **Cache & Telemetry Verification Commands**: Verify Hermes `.hbc` bundle emission, verify `runtimeVersion.policy == "fingerprint"` in `app.json`, and run Detox/Maestro offline-reconnect + optimistic-rollback suite with Playwright/API mock harness.
- **App Store Rejection Pre-Flight**: Verify in-app AI disclosure screen placement, UGC report button + moderation queue SLA ($< 24\text{h}$), `PrivacyInfo.xcprivacy` required-reason APIs, and Google Play Data Safety SDK parity before TestFlight/Play Internal upload.

Last updated: 2026-11-27

### Physical Device & Platform Matrix Verification
- **iOS Hardware Verification Targets**: Verify gesture navigation, SafeArea insets (Dynamic Island / Home Indicator), Keychain biometric prompts, and `PrivacyInfo.xcprivacy` required-reason API behavior on at least one physical iPhone running current iOS.
- **Android Fragmentation & Edge Targets**: Verify Edge-to-Edge WindowInsets, TalkBack focus order, `WorkManager` battery-saver deferred sync, and Keystore hardware-backed attestation across low/mid-tier Android hardware.
- **Thermal & Memory Ceiling Check**: Measure sustained CPU/GPU frame time and peak RSS memory during 5-minute scroll + navigation stress tests (`peak_rss <= device_tier_budget`), ensuring zero OS Jetsam/LMK terminations.

### Offline Replay & Conflict Resolution Gates
- **Deterministic Offline Queue Ordering**: Assert queued mutations preserve monotonic client timestamps and idempotency keys across app cold restarts.
- **Server-Wins / CRDT Conflict Path**: Test stale offline updates against modified server entities; verify predictable conflict resolution UI and local store reconciliation without silent data loss.
- **Auth Expiration While Offline**: Simulate expired refresh token while mutation queue drains on reconnect; confirm queue pauses cleanly for re-authentication rather than purging unsynced user edits.

### EAS Release & Store Promotion Pre-Flight Checklist
- [ ] **Expo Prebuild / Native Diff Check**: `npx expo prebuild --clean` (when applicable) matches committed native config cleanly with zero unreviewed native permission additions.
- [ ] **OTA Fingerprint Audit**: Confirm EAS Update target runtime fingerprint equals the store binary before publishing channel updates.
- [ ] **Symbolication Dry-Run**: Trigger a synthetic handled test exception on preview build and confirm legible TypeScript stack frames appear in Sentry/Bugsnag via uploaded Hermes `.hbc.map`, dSYM, and ProGuard files.
- [ ] **Accessibility Contrast & Dynamic Font Audit**: Verify layout integrity at 200% system font scale and WCAG 2.2 AA touch targets (`>= 44×44pt`) on key commerce/auth forms.
- [ ] **Store Compliance Sign-Off Evidence**: Archive screenshots of in-app AI disclosure, UGC report modal, Data Safety inventory, and `4.3(b)` native capability proof with `implementation-result.json`.

Last updated: 2026-11-27

### Cross-Platform Telemetry & Regression Sign-Off Matrix
| Check Area | Verification Artifact / Tool | Hard Release Threshold | Owner |
| :--- | :--- | :--- | :--- |
| Cold-Start Startup TTI | Hermes bytecode `.hbc` + perf trace | $< 1.5\text{s}$ on mid-tier Android | Mobile Engineer |
| Scroll Fling Render Budget | Reanimated profiler + FlashList | $\le 16.6\text{ms}$ ($60\text{FPS}$), $0$ blank cells | Mobile Engineer |
| Offline Queue Recovery | Airplane-mode harness + NetInfo mock | $100\%$ ordered replay, rollback on 4xx | Mobile Engineer |
| Store & AI Compliance | PrivacyInfo + Play Data Safety + UGC report | $0$ missing SDK disclosures, `< 24h` moderation SLA | Mobile Engineer + Security |
| Differential Privacy (FL) | Aggregate gradient logger + $\varepsilon$ tracker | $\sum \varepsilon_i \le \varepsilon_{\max}$, Wi-Fi + charging only | Mobile Engineer |

### Pre-Handoff Confirmation
- Confirm `contracts/schemas/implementation-result.json` passes `validate-contracts.py` exit code `0`.
- Confirm skipped physical device OS versions or hardware tiers are recorded under `residual_risks`.
- Confirm zero staging secrets, keystore passwords, or signing certificates appear in build logs.
- Confirm VoiceOver (iOS) and TalkBack (Android) navigation smoke checks pass without skipped controls.
- Confirm EAS Update channel targets match runtime fingerprint compatibility matrix cleanly.

Last updated: 2026-11-27
