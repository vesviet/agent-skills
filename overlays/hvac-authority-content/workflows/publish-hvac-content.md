---
name: publish-hvac-content
description: End-to-end 6-step content production workflow enforcing HVAC engineering rigor, TCVN standards, and Silo link topology for HVAC authority portal.
version: 1.0.0
roles:
  - content-writer
  - seo-analyst
  - content-manager
---

# Publish HVAC Content Workflow

This workflow governs the end-to-end authoring, review, and publishing lifecycle for air conditioning articles and product pages on the HVAC authority portal.

## 7-Day Content Mix Guardrails

Before launching a weekly publishing cycle, the `Task Planner` and `SEO Analyst` must verify:
- **Category Balance**: Distribution across buying guides (`huong-dan`, `mua-sam`), technical explanations (`kien-thuc`), empirical reviews (`review`), and pricing (`gia-ca`).
- **Brand Diversity**: No more than 2 consecutive articles focused on the same manufacturer brand (Daikin, Panasonic, Casper, LG, Mitsubishi).
- **Commercial Cross-Linking**: Every published article must connect to at least one corresponding product landing page in `src/data/product/`.
- **Anti-Cannibalization**: Verify target keywords against existing posts to prevent SERP cannibalization within clusters.

---

## 6-Step Production Workflow

### Step 1: SEO Briefing (`seo-analyst`)
- Conduct keyword/intent analysis and competitor review when appropriate to the brief.
- Define primary/secondary queries, audience intent and evidence limitations.
- Specify technical data requirements only where claims require them (e.g., CSPF, noise level, room-sizing method).
- Emit structured brief using `contracts/schemas/seo-content-brief.json`.

### Step 2: Research & Source Review (`content-writer` / SME)
- Consult current OEM manuals, standards and test reports appropriate to each technical claim.
- Use measurement logs only when they exist and are authorized; record methodology and scope.
- Request qualified review for disputed, safety-sensitive or regulated claims; don't invent empirical proof.

### Step 3: Drafting (`content-writer`)
- Draft article in `.mdx` under the proper category folder in `src/data/post/<category>/`.
- Follow answer-first and structured-content requirements when required by the brief/site policy.
- Use comparison tables, FAQ and `<PostCallToAction />` only when useful and supported by the site's current component contract.

### Step 4: Internal Links & Metadata (`content-writer` / `seo-analyst`)
- Add relevant, verified internal links called for by the brief and site architecture.
- Check product, pricing or affiliate references for accuracy, disclosure and audience fit.
- Verify URL/link behavior against current site requirements; record findings and exceptions.

### Step 5: Applicable Reviews & Editorial Decision (`reviewer` / SME, then `content-manager`)
- Verify frontmatter against the active site schema and review technical claims against sources.
- Record style diagnostics contextually; do not use them as authorship detection or automatic approval.
- Route safety-sensitive/regulated claims to qualified reviewers and resolve media rights/consent if applicable.
- Content Manager records an editorial decision in `content-handoff.json`; this does not authorize release.

### Step 6: Release Handoff & Execution (`authorized publisher` / `user`)
- Run required local build/tests and record actual results; build success is not publication authorization.
- Present the exact artifact revision and target to the authorized user; obtain explicit production confirmation.
- Authorized publisher executes under repository policy and records target, identity, time, result and evidence.
- Do not commit, push or deploy unless the specific action is approved under repository policy.
- Update tracking logs only after the relevant approved action is completed.

---

## Failure Modes

- **Technical claim inaccuracies**: an article quotes an outdated CSPF formula or incorrect gas type. **Mitigation:** Step 2 requires manufacturer service manual cross-referencing.
- **Missing commercial conversion link**: an article does not link to any product model page. **Mitigation:** Step 4 enforces a mandatory product landing page link.
- **Unverified anti-slop gate**: an article is published without the gate sign-off. **Mitigation:** Step 5 blocks publishing until `anti_slop_gate.gate_passed` is verified.
- **Build failure on Cloudflare**: MDX syntax error breaks Astro build. **Mitigation:** Step 6 requires a clean exit code 0 from `npm run build` prior to deployment.

## Output Contracts

When completing this workflow, emit:
- **`contracts/schemas/seo-content-brief.json`** at the completion of Step 1.
- **`contracts/schemas/content-handoff.json`** at the completion of Step 5.

Last updated: 2026-09-10
