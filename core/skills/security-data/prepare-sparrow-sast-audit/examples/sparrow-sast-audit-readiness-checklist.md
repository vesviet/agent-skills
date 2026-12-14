# Worked Example: Sparrow SAST Audit Readiness Checklist (Java / Spring Boot + MyBatis)

- **Target System**: `billing-core-api` (Java 21, Spring Boot 3.4, MyBatis 3.5, JSP admin legacy module)
- **Contracted Ruleset**: MOIS 49 / KISA + OWASP Top 10 (`Block = Critical + High`; `Zero blanket waivers`)
- **Scan Channel**: Build-captured CI release gate via Sparrow On-Demand (`SARIF 2.1.0` + `CycloneDX SBOM`)

---

## Phase 1: Scope & Build Capture Readiness

- [x] **Policy Baseline Locked**: `MOIS_49_JAVA` + `OWASP_TOP_10_2025` (148 active security rules; legacy Nexacro/MISRA packs disabled)
- [x] **Include Paths Verified**: `src/main/java/**`, `src/main/resources/mapper/**/*.xml`, `src/main/webapp/**/*.jsp`
- [x] **Exclusions Documented**: `target/**`, `src/test/**`, generated OpenAPI DTOs (`build/generated/**` — reviewed by auditor)
- [x] **Build Capture Clean**: `mvn -B -DskipTests clean compile` exits `0` with deterministic JDK 21 toolchain

---

## Phase 2: Pre-Audit Gap & Finding Triage Summary

Initial baseline scan (`sparrow-baseline-20261201.sarif`): **10 findings** (`3 P0 Critical`, `4 P1 High`, `2 P2 Medium`, `1 False Positive`).

| ID | Rule / CWE | MOIS Category | Location | Disposition | Action / Proof |
|---|---|---|---|---|---|
| F-01 | `MOIS-INP-01` / `CWE-89` | 1. Input Validation | `mapper/InvoiceMapper.xml:38` (`ORDER BY ${sortCol}`) | **Fixed (P0)** | Replaced `${sortCol}` with strict allowlist map in service + `#{...}` bind params; regression SQLi test added |
| F-02 | `MOIS-INP-04` / `CWE-22` | 1. Input Validation | `ReportDownloadController.java:91` | **Fixed (P0)** | Canonicalized with `baseDir.resolve(name).normalize()` + `.startsWith(baseDir)` containment guard |
| F-03 | `MOIS-SEC-05` / `CWE-798` | 2. Security Features | `LegacyGatewayClient.java:19` (`testSecret` constant) | **Fixed (P0)** | Removed test credential constant; wired KMS-backed `ENV_GATEWAY_KEY` + rotated credential |
| F-04 | `MOIS-SEC-03` / `CWE-327` | 2. Security Features | `TokenSigner.java:44` (`SHA-1` digest) | **Fixed (P1)** | Upgraded to `HMAC-SHA256` with key-version header |
| F-05 | `MOIS-TIM-01` / `CWE-362` | 3. Time & State | `ReceiptFileWriter.java:63` (`exists()` + `createNewFile()`) | **Fixed (P1)** | Replaced with atomic `Files.createFile()` catching `FileAlreadyExistsException` |
| F-06 | `MOIS-ERR-01` / `CWE-209` | 4. Error Handling | `GlobalExceptionHandler.java:52` (`e.getMessage()` in JSON) | **Fixed (P1)** | Mapped to opaque trace ID + generic message; stack trace logged server-side only |
| F-07 | `MOIS-COD-02` / `CWE-404` | 5. Code Errors | `CsvExportService.java:108` (unclosed `BufferedWriter`) | **Fixed (P1)** | Wrapped writer in `try (BufferedWriter bw = ...)` |
| F-08 | `MOIS-ENC-01` / `CWE-495` | 6. Encapsulation | `TaxBracketConfig.java:29` (`return this.rates;`) | **Fixed (P2)** | Changed getter to `return Arrays.copyOf(this.rates, this.rates.length);` |
| F-09 | `MOIS-API-01` / `CWE-247` | 7. API Misuse | `PartnerIpFilter.java:33` (`getCanonicalHostName()`) | **Fixed (P2)** | Removed reverse-DNS check; enforced mTLS client certificate CN + CIDR allowlist |
| F-10 | `MOIS-INP-02` / `CWE-79` | 1. Input Validation | `SafeHtmlRenderer.java:18` (custom OWASP encoder) | **Waived (FP)** | Custom sanitizer `HtmlUtils.htmlEscape()` registered in Sparrow policy; waiver `W-2026-01` signed by Security Lead, expires `2027-06-30` |

---

## Phase 3: Deterministic Gate Verification & Exit Evidence

Run pure-stdlib SARIF triage after remediation (`fail-on medium` for strict MOIS compliance):

```bash
python core/skills/security-data/prepare-sparrow-sast-audit/scripts/sparrow_sarif_checklist.py \
  --sarif artifacts/sparrow-rescan-20261214.sarif \
  --waivers security/sparrow-waivers.json \
  --fail-on medium \
  --format markdown
```

**Observed Exit Check**:
- Clean re-scan SARIF (`sparrow-rescan-20261214.sarif`): **0 unwaived Critical/High/Medium findings**, **1 valid waiver (`W-2026-01`, non-expired)**, **CycloneDX 1.6 SBOM attached**, exit code `0`.
- Evidence packet archived (`security-audit.json` + SARIF + SBOM + signed waiver register) for external auditor sign-off.
