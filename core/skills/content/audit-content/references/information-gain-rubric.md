# Information Gain Rubric (100-Point SERP Differential Assessment)

Use this canonical rubric when a brief requires competitive differentiation. It assesses reader-relevant value beyond sampled search results; it is not a universal requirement, factuality test, or prediction of ranking/citation outcomes.


## 1. Five-Vector Information Gain Scoring Matrix

The Information Gain Score evaluates an article across five empirical vectors, awarding up to **100 points**:

| Vector | Description | Point Weight | Scoring Criteria |
| :--- | :--- | :---: | :--- |
| **1. Novel Empirical Data & Benchmarks** | Proprietary performance benchmarks, throughput curves, latency percentiles, power/acoustic measurements, or cost analyses not found on the SERP. | **0 – 35 pts** | 30–35: Original multi-variable benchmarks with reproducible scripts and disclosed testbed specs.<br>15–29: Targeted performance metrics or load testing results.<br>0–14: Re-cited public benchmarks or generic statistics. |
| **2. Production Telemetry, Postmortems & Case Evidence** | Firsthand logs, incident timelines, architecture post-mortems, real-world failure modes, or migration retrospectives. | **0 – 25 pts** | 20–25: Full incident timeline, stack trace, named-SME attribution, and post-mortem telemetry.<br>10–19: Firsthand production deployment notes with specific metrics.<br>0–9: Hypothetical examples or sanitized generic stories. |
| **3. Proprietary Architecture & Frameworks** | Novel system topologies, decision trees, bespoke state machines, production configs, or original code patterns. | **0 – 20 pts** | 16–20: Original architectural decision tree, production config, or custom algorithmic pattern.<br>8–15: Customized adaptation of an industry pattern with trade-off analysis.<br>0–7: Standard boilerplate architecture diagram. |
| **4. Contrarian / Nuanced Trade-Offs** | Direct challenge to conventional wisdom, documenting hidden failure modes, edge cases, and architectural caveats. | **0 – 10 pts** | 8–10: Validated contrarian analysis with empirical counter-evidence.<br>4–7: Detailed edge case breakdown with known operational limits.<br>0–3: Conventional consensus echoing without caveat analysis. |
| **5. Interactive Assets & Tools** | Calculators, interactive widgets, sizing simulators, config generators, or reproduction repositories embedded in the asset. | **0 – 10 pts** | 8–10: Working interactive tool solving a quantitative problem on the page.<br>4–7: Downloadable reproduction assets or config generators.<br>0–3: Static descriptive prose only. |

---

## 2. Information Gain Rating Tiers & Thresholds

```
Total Information Gain Score = Vector 1 + Vector 2 + Vector 3 + Vector 4 + Vector 5
```

| Score Band | Rating | Interpretation | Suggested Action |
| :---: | :--- | :--- | :--- |
| **85–100** | **Exceptional** | Strong differentiated value under the scored scope; no outcome is guaranteed. | Record evidence and proceed to editorial judgment. |
| **75–84** | **Strong** | Meets the rubric's current minimum when this assessment is required. | Record evidence and proceed to editorial judgment. |
| **50–74** | **Moderate** | Differentiation gaps may remain for the stated query/sample. | Revise, rescope or document a justified exception. |
| **30–49** | **Low** | Little demonstrated differentiation in the assessed scope. | Review audience need and evidence before deciding. |
| **0–29** | **Minimal** | Little or no differentiated value demonstrated in the assessed scope. | Rescope, seek evidence or record why scoring is not applicable. |

### Applicable Threshold
The canonical rubric threshold is 75/100 when competitive differentiation is explicitly required by the brief/site policy. A score is not an automatic publication decision and does not guarantee search performance.

---

## 3. SERP Diff Audit Methodology

1. **Top 10 Competitor Baseline**: Scan the top 10 organic results for the target query. Extract the core arguments, shared diagrams, and commonly cited statistics.
2. **Overlap Isolation**: Identify sections in the draft that merely repeat what the top 10 competitors already state.
3. **Document the Differential**: When this assessment is in scope, record the meaningful additions and supporting evidence; there is no universal minimum number or type of asset.
4. **Contract Recording**: When assessed, record `information_gain_score`, rubric/version, scope, evidence and any exception in the applicable handoff/audit contract. Keep qualitative rating distinct.

Last updated: 2026-10-13
