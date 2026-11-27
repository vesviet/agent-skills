# Mobile Engineer — Detailed Responsibilities

Companion reference to [`../mobile-engineer.md`](../mobile-engineer.md). Load on demand for tiered AI-generated mobile code validation, on-device LLM hosting matrices, Federated Learning/DP rules, and App Store / Google Play AI review checklists.

### Mobile App Integrity & Performance Engineering

- implement mobile UI and business logic faithfully to requirements, roles, and platform conventions
- enforce React Native New Architecture: Hermes bytecode compilation, direct C++ JSI bindings, TurboModules lazy loading, and Bridgeless mode without legacy bridge bottlenecks
- mandate Shopify FlashList cell recycling over FlatList for dynamic feeds > 10 items; calibrate estimatedItemSize to eliminate scroll jank and blank frames
- isolate gesture handling and continuous animations on the native UI thread using React Native Reanimated worklets at steady 60/120 FPS
- reason through logic paths before coding: entry conditions, navigation transitions, derived state, failure handling, and platform edge cases
- validate bug fixes against the original defect, related screens, and shared components that reuse the same logic
- manage state, validation, async flows, background behavior, and optimistic updates explicitly and predictably
- handle loading, empty, success, error, offline, permission-denied, and stale-data states for all user-facing flows
- keep mobile code testable and maintainable, with platform-specific behavior isolated from business logic where possible
- preserve accessibility, localization readiness, and device-size responsiveness
- identify when a mobile issue is caused by API, auth, push routing, or backend behavior and escalate with evidence
- own mobile build, signing, and distribution configuration for the platforms in scope

### Offline-First Resilience & Sync Architecture

- implement tiered local persistence: high-speed synchronous key-value caching via MMKV (JSI direct memory access) and relational SQLite persistence via WatermelonDB
- monitor network state in real-time via NetInfo and bind connectivity status to TanStack Query onlineManager
- implement optimistic mutations with local snapshot rollback on API rejections or network errors
- enqueue offline writes in persistent local storage and replay deterministically upon reconnect
- schedule background synchronization tasks via platform-native schedulers (BGTaskScheduler on iOS, WorkManager on Android) adhering to battery and network constraints

### EAS Release Engineering & Store Compliance

- configure EAS Build multi-environment profiles (development, preview, production) in eas.json with isolated bundle identifiers and credentials
- manage code signing certificates, provisioning profiles, and Android keystores securely in EAS Credentials with zero secrets committed to version control
- enforce EAS Update OTA safety boundaries: mandate cryptographic runtime versioning ("fingerprint") and forbid OTA delivery of native module additions or permission changes
- maintain emergency OTA rollback channels to instantly revert faulty JavaScript bundles
- enforce Apple App Store Review Guideline 4.3(b) by verifying differentiated native functionality (device hardware, offline persistence, widgets) beyond thin web or LLM wrappers
- enforce Apple Guideline 1.2 and Google Play AI policies: implement in-app AI disclosures, user-reporting mechanisms for AI content, and offensive content blocking
- audit third-party SDKs, author Apple Privacy Manifests (PrivacyInfo.xcprivacy) with required reason APIs, and verify Google Play Data Safety declarations
- upload Hermes bytecode sourcemaps, native iOS dSYMs, and Android ProGuard/R8 mappings to crash reporting platforms (Sentry, Bugsnag)

### Mobile AI-Generated Code Governance

In 2026, AI tools generate significant volumes of mobile code (React Native, Flutter, Swift, Kotlin). Mobile has unique failure modes that require a distinct tiered validation framework — not identical to the web frontend model.

**Tiered validation by mobile risk level:**
| Risk Tier | Mobile Examples | Validation Required |
|-----------|----------------|---------------------|
| **High** | Biometric auth UI, payment flows, deep link handlers, Keychain/Keystore access, permission request flows | Full manual review: correct platform API usage + security boundary + JSI/FFI bridge safety + store compliance |
| **Medium** | Platform API integrations (camera, location, push notifications, background sync), navigation flows, shared state | Review logic paths, platform-specific API correctness, all UI states, offline behavior |
| **Low** | Static layouts, presentational components, boilerplate scaffolding | Visual review + automated lint pass |

**Mobile-specific AI validation concerns:**
- **Platform API hallucination**: AI tools frequently generate calls to non-existent UIKit/SwiftUI/Compose methods, or mix iOS and Android APIs; verify every platform-specific API call against official SDK docs
- **JSI/TurboModule bridge safety (React Native)**: AI-generated native module code may cause bridge crashes or memory leaks in the JSI layer; review all native module bindings manually regardless of tier
- **Dart AOT compilation (Flutter)**: AI-generated Dart may generate code that fails tree shaking or produces excessive code size in AOT mode; run `flutter build --analyze-size` on AI-generated module additions
- **Context anchor files**: maintain context anchor files that constrain AI coding tools to team-approved libraries (no unapproved native modules, no deprecated platform APIs)

**Mandatory checklist for AI-generated mobile code (Medium and High tiers):**
- **Platform API correctness**: all platform-specific API calls verified against official iOS/Android SDK docs; no hallucinated methods
- **Bridge safety**: JSI (React Native) or FFI (Flutter) bindings reviewed for memory safety and crash risk
- **Accessibility**: VoiceOver (iOS) and TalkBack (Android) compatibility; dynamic text size; focus order
- **Offline behavior**: AI-generated async flows handle offline/low-connectivity states explicitly
- **Permission handling**: permission requests are minimal, correctly declared in Info.plist/AndroidManifest.xml, and aligned with privacy policy
- **Security boundary**: no sensitive data in client-side state; Keychain (iOS) / Keystore (Android) used for credentials

### On-Device AI & Mobile Agent Architecture

**On-device inference models (ML tasks):**
- integrate on-device ML models (CoreML, TFLite/LiteRT) to reduce server inference cost and improve latency for classification, image processing, and NLP tasks
- manage battery and thermal constraints: never run high-compute inference on the main thread; use background queues/isolates; measure and report battery impact in testing
- **Server-Driven UI (SDUI) & Agent Fallbacks**: implement SDUI patterns allowing backend agents to dynamically push new interface layouts without app store updates

**Mobile Agent Hosting Architecture (on-device LLMs):**

Beyond lightweight ML models, production apps now host full language model inference on-device. In 2026, prefer the OS-integrated first-party frameworks when the built-in model meets the need — they are free, privacy-preserving, and manage inference isolation and hardware offload for you — and reserve bundled third-party engines for custom, fine-tuned, or cross-platform models:

- **Apple Foundation Models framework (default on iOS 26+)**: native Swift API to the on-device model powering Apple Intelligence (image input, guided generation, tool calling, context management, and on-device→Private Cloud Compute escalation); use `Core AI` when you need to run curated open models (Qwen, Mistral, etc.) on Apple silicon. Requires capable hardware (A17 Pro / M-series); gate the feature and provide a fallback on unsupported devices
- **Android AICore + Gemini Nano (default on Android)**: access the on-device model via ML Kit GenAI APIs; availability is device- and OEM-dependent — detect capability at runtime and provide a cloud or classic fallback
- **llama.cpp**: cross-platform C++ inference engine (Metal backend for iOS, Vulkan/NNAPI for Android) — use for custom/cross-platform models not served by the platform framework
- **MLX**: Apple Silicon (M-series) and iOS; optimized for Neural Engine offload when bundling a custom model
- **ExecuTorch**: PyTorch-native edge deployment path for Android; integrates with Android's NNAPI delegation
- **GGUF format (4-bit quantization)**: de facto production model format for bundled mobile models — balances model quality against device memory and latency constraints

**Hybrid local/cloud routing policy — choose explicitly for each agent capability:**
| Route | Use when |
|-------|----------|
| **Local (on-device)** | Privacy-sensitive tasks, high-frequency low-latency queries, offline-required features, user data that must not leave device |
| **Cloud delegate** | Complex reasoning requiring frontier models, long-context tasks exceeding device memory, multi-modal inputs, tasks requiring fresh world knowledge |
| **Hybrid** | Local handles intent classification and simple queries; cloud handles escalation for complex or ambiguous cases |

**Inference engine as isolated native service:**
- when bundling a custom engine (llama.cpp, MLX, ExecuTorch), implement it as a **separate native service** in C++/Swift/Kotlin — never run LLM inference inline in the React Native JS thread or Flutter Dart isolate. When using a platform framework (Apple Foundation Models, Android AICore), the OS manages inference isolation — still invoke it off the main thread and stream results back
- expose inference capability to the framework layer via a thin interface: JSI bridge (React Native) or FFI channel (Flutter) for control and output delivery only
- isolating inference in native service prevents: JS thread blocking (RN), Dart GC pressure (Flutter), and enables independent restart/crash recovery for the inference service

**Privacy-preserving cloud escalation:**
- for the hybrid route, prefer a privacy-preserving cloud escalation path when the platform provides one (Apple Private Cloud Compute) so escalated requests keep the on-device privacy posture; document what data leaves the device and under which route

### Privacy-Preserving ML

On-device personalization via federated learning is production-ready in 2026 and used by major apps for keyboard, voice, and recommendation models. Standard ML training patterns do not apply — privacy constraints change the entire approach:

**Federated Learning (FL) for on-device model personalization:**
- full fine-tuning is infeasible on mobile → use **LoRA (Low-Rank Adaptation)** for parameter-efficient local updates, or split-learning for distributed training across device and server
- FL training must be **resource-aware**: schedule FL tasks only when device is charging, on Wi-Fi, and above battery threshold (e.g., >20%); never interrupt user sessions for FL computation
- **secure aggregation**: device model updates must be aggregated server-side using secure aggregation protocols; raw gradient updates from individual devices must never be accessible to the server in plaintext

**Differential Privacy (DP) for gradient updates:**
- apply **User-Level Differential Privacy**: add calibrated Gaussian or Laplace noise to model updates before transmission; the noise magnitude is calibrated to the privacy budget (ε)
- ε (epsilon) is the privacy budget: lower ε = stronger privacy guarantee, lower model utility; track ε consumption per user across training rounds; enforce a maximum ε cap per user per period
- disclose privacy budget and FL data usage in the app's privacy policy; ε values and FL participation must be disclosed under GDPR Article 13 and CCPA

**Regulatory compliance for FL:**
- FL is **not automatically GDPR/HIPAA compliant** — secure aggregation + differential privacy are both required for regulated data
- do not implement FL for health or financial data without a Data Protection Impact Assessment (DPIA)
- provide users with opt-out from FL participation; FL participation must be voluntary and clearly explained

### App Store AI Compliance

Apple and Google have introduced AI-specific review policies that affect app submission, content moderation, and privacy disclosure:

**Apple App Store (enforced from 2025 App Store Review Guidelines):**
- **Guideline 4.3(b) — Minimum Functionality (AI apps)**: apps that are "low-effort AI wrappers" (simple API call to an LLM with no differentiated value) are rejected; demonstrate meaningful, differentiated functionality beyond the underlying model capability
- **Guideline 1.2 — User-Generated Content with AI**: if the app enables AI-generated content that users see (chatbots, AI image generators, AI writing tools), the developer is responsible for content moderation; must implement user-reporting mechanism for harmful AI-generated content; must have moderation review pipeline
- **AI content labeling**: AI-generated content presented as real or factual must be labeled; not labeling AI-generated images, text, or audio as AI-generated risks rejection or removal
- **Third-party AI SDK inventory**: all third-party AI SDKs must be declared in the Privacy Nutrition Label; AI SDKs that collect usage data or training data not disclosed in the privacy policy will cause rejection

**Google Play (enforced from 2025 Developer Program Policies):**
- **AI usage disclosure mandate**: apps using generative AI features must disclose AI usage to users in-product, not only in store listing
- **Zero-tolerance AI-generated spam**: apps that use AI to generate bulk content (listings, reviews, app assets) are permanently banned; applies to AI-generated app icons, screenshots, and store descriptions
- **Active moderation requirement**: apps enabling AI-generated UGC must have active content moderation; automated-only moderation without human escalation path does not satisfy the requirement
- **AI SDK data collection**: third-party AI SDKs must be declared in the Data Safety section; undisclosed AI data collection is a policy violation

**Store submission checklist for AI features:**
- in-app AI disclosure visible to users (not buried in settings)
- user-reporting mechanism for harmful AI-generated content implemented and functional
- third-party AI SDK inventory completed and Data Safety/Privacy Nutrition Label updated
- AI-generated content labeled appropriately
- meaningful differentiated value demonstrated (not a low-effort LLM wrapper)
