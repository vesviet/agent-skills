# Sparrow SAST Reference: MOIS 49 / KISA, Cross-Standard Mapping & CI Integration

This reference details the **49 MOIS/KISA secure coding items across 7 categories**, standard rule mappings (`OWASP Top 10`, `CWE`, `SEI CERT`, `MISRA-C/AUTOSAR`, `PCI-DSS`), false-positive waiver governance, and **Sparrow On-Demand** CI/CD integration patterns.

---

## 1. MOIS 49 / KISA 7-Category Audit Breakdown & High-Failure Patterns

| # | Category (MOIS / KISA) | Frequent Audit Triggers | Standardized Safe Pattern |
|---|---|---|---|
| **1** | **Input Data Validation & Representation** | SQLi (`+` concat, MyBatis `${}`), XSS (`<%= ... %>`, `innerHTML`, `v-html`), Command Injection (`Runtime.exec` with string), Path Traversal (`new File(dir + input)`), XXE, SSRF, Open Redirect, Integer Overflow, LDAP/XPath Injection | Parameterized `PreparedStatement` / MyBatis `#{}`; framework contextual HTML escaping; `Path.normalize()` + canonical prefix containment check; XML `FEATURE_SECURE_PROCESSING` + disable DTD; URL allowlist validation |
| **2** | **Security Features** | Broken Auth/Authz (missing ownership check on ID, missing `@PreAuthorize`), Hardcoded Passwords/Keys/Tokens, Weak Crypto (`MD5`, `SHA-1`, `DES`, `AES/ECB`), Predictable PRNG (`java.util.Random`, `Math.random`), Weak Password Policy, Cleartext Transmission, Insufficient Session Expiration | Centralized RBAC/ABAC checks per resource; load secrets via Vault/KMS env injection; `AES-GCM`/`ChaCha20-Poly1305` + `SHA-256`/`SHA-3`; `SecureRandom` / `crypto.randomBytes`; `Argon2id`/`bcrypt` cost >= 10; TLS 1.2/1.3 only |
| **3** | **Time & State** | TOCTOU Race Conditions (`exists()` then `open()`/`mkdir()`), Uncontrolled Recursion / Infinite Loops, Unsynchronized Shared Mutable State (`SimpleDateFormat`, static maps in controllers/servlets) | Atomic filesystem/DB ops (`Files.createFile`, SQL `UNIQUE` constraints / optimistic locking); bounded recursion depth / loop iteration guards; `java.time.DateTimeFormatter` (immutable) and `ConcurrentHashMap` / local scope |
| **4** | **Error Handling** | Information Exposure via Error Messages (`e.printStackTrace()`, returning raw exception text to HTTP client), Empty `catch` Blocks (swallowed exceptions), Overly Broad `catch (Exception e)` / `throws Throwable`, Improper Action on Failure (fail-open auth checks) | Structured logger without raw stack traces in HTTP responses; explicit recovery or rethrow of domain exceptions; catch narrow checked/runtime exceptions; fail-closed auth defaults |
| **5** | **Code Errors** | Null Pointer Dereference (`obj.method()` without null guard), Resource Leaks (`InputStream`, `Connection`, `Statement`, `ResultSet` unclosed in `finally`), Unchecked Return Values, Use-After-Free / Double-Free (C/C++) | Early null guards / `Objects.requireNonNull` / `Optional`; `try-with-resources` (`AutoCloseable`) or deterministic RAII smart pointers (`std::unique_ptr`) |
| **6** | **Encapsulation** | Returning Reference to Private Mutable Array/Collection (`return this.roles;` or `return STATIC_ARRAY`), Storing External Mutable Array Directly (`this.items = inputItems;`), `public static` non-`final` mutable fields, Leftover Debug `main()` / Dev Endpoints | `return this.items == null ? null : Arrays.copyOf(this.items, this.items.length);` or `List.copyOf(...)`; copy on assignment; enforce `private static final`; strip debug endpoints before build |
| **7** | **API Misuse** | Relying on DNS Lookup for Security Decisions (`InetAddress.getByName().getHostName()`), Vulnerable/Deprecated Crypto or Serialization APIs (`ObjectInputStream` untrusted data), Unsafe C Functions (`strcpy`, `sprintf`, `gets`, `scanf("%s")`) | Enforce mTLS/HMAC/signed tokens instead of reverse DNS; `ObjectInputFilter` or JSON schema deserialization; bounds-checked `strncpy_s` / `snprintf` / `std::string` |

---

## 2. Cross-Standard Compliance Profile Matrix

Lock the exact contracted subset before scanning to avoid enabling incompatible packs across all 2,300+ Sparrow rules:

| Compliance Target | Typical Scope | Primary Standards Mapped in Sparrow | Key Audit Deliverables |
|---|---|---|---|
| **Korean Public / Enterprise SI** | Web/API/Legacy (Java, Spring, MyBatis, JSP, Nexacro) | **MOIS 49 / KISA** + OWASP Top 10 + CWE | Zero Critical/High/Medium (per contract) on MOIS 49 report + clean re-scan PDF/SARIF |
| **Global Web & SaaS AppSec** | Backend + Frontend (Java, Go, Node, Python, TS) | **OWASP Top 10** + **CWE Top 25** + **PCI-DSS** | Clean SARIF 2.1.0 + reachable CVE triage + secret-free git history |
| **Automotive / Embedded Safety** | Firmware / ECU / Industrial (C / C++) | **MISRA-C:2012/2023**, **AUTOSAR C++14**, **SEI CERT C/C++** | Build-captured AST analysis (`compile_commands.json`) + ISO 26262 / ISO/SAE 21434 deviation log |
| **Mobile AppSec (MAST)** | Android (Kotlin/Java) / iOS (Swift/Obj-C) | **OWASP MASVS / Mobile Top 10** + CWE | Cleartext storage, insecure WebView/IPC, TLS pinning & key-storage checks |

---

## 3. Auditor-Ready False-Positive Waiver Specification

Every suppressed or waived finding must follow a strict schema so auditors and `scripts/sparrow_sarif_checklist.py` accept it without pushback:

```json
{
  "waivers": [
    {
      "rule_id": "MOIS-ENCAP-01",
      "cwe_id": "CWE-495",
      "location": "src/main/java/com/example/AuthConfig.java:42",
      "reason_type": "false_positive",
      "justification": "Getter returns List.copyOf(allowedScopes) immutable wrapper; Sparrow rule triggers on legacy field naming heuristic.",
      "taint_or_guard_proof": "Verified java.util.ImmutableCollections$ListN via unit test AuthConfigTest.immutableCopyPreventsMutation.",
      "approver": "sec-lead@example.com",
      "approved_on": "2026-12-10",
      "expires_on": "2027-06-10"
    }
  ]
}
```

**Hard Rejection Criteria for Waivers:**
- Missing `approver` or `expires_on` date (indefinite suppressions are invalid)
- Expired `expires_on` date relative to audit execution date
- Blanket rule exclusions covering whole modules or wildcards without file:line + taint/sanitizer proof
- Waiving P0 Injection, Hardcoded Secrets, or Auth Bypass when reachable from external input

---

## 4. Two-Tier CI/CD & Sparrow On-Demand Integration Architecture

To keep developer PR velocity fast while guaranteeing audit parity:

1. **Tier 1 — Fast PR Gate (< 60s)**:
   - Run lightweight rules-as-code checks (e.g., Semgrep / local linter / Sparrow incremental IDE plugin) for immediate dev feedback on SQLi, XSS, hardcoded secrets, and `try-with-resources`.
2. **Tier 2 — Release / Nightly Compliance Gate (Sparrow On-Demand)**:
   - Execute full build capture (`mvn -B compile` / `gradle assemble` / `bear -- make` for `compile_commands.json`).
   - Submit package + build artifacts asynchronously to Sparrow On-Demand API (`POST` analysis -> poll analysis ID or await `callbackUrl`).
   - Download **SARIF 2.1.0** + **SBOM** (`SPDX` / `CycloneDX`) reports.
   - Pass SARIF through deterministic filtering (`scripts/sparrow_sarif_checklist.py --sarif report.sarif --waivers waivers.json --fail-on high`) before uploading summary alerts to GitHub Security / GitLab CI.
   - **Never** forward raw untrusted code snippets or full SARIF JSON directly into unguarded LLM prompts (`ASI01`).
