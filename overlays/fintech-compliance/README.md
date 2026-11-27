# Fintech Compliance Overlay

Composable overlay for the `data-analyst` and financial risk modeling roles when developing regulatory-grade retail credit scorecards, probability of default (PD) engines, and financial compliance audits.

This overlay codifies Basel II/III Internal Ratings-Based (IRB) standards, Fair Lending explainability requirements, monotonic Weight of Evidence (WOE) transformations, Information Value (IV) variable filtering, Points to Double Odds (PDO) scorecard calibration, and Population Stability Index (PSI) drift monitoring.

## Scope

- Binary default target modeling and credit risk feature engineering
- Strictly monotonic Weight of Evidence (WOE) continuous and categorical binning
- Information Value (IV) predictive power screening ($0.02 \le \text{IV} \le 0.50$)
- Logistic regression scorecard scaling with Points to Double Odds (PDO) calibration
- Population Stability Index (PSI) and Characteristic Stability Index (CSI) drift detection
- Model explainability, adverse action code generation, and Basel governance compliance

## Included

- `rules/credit-scorecard-rules.md` — Regulatory rules for monotonic WOE binning, IV thresholds, PDO scaling, and PSI drift
- `skills/build-credit-scorecard/SKILL.md` — Regulatory credit risk scorecard modeling and calibration skill

## Activation

```
Role: data-analyst
Overlay: overlays/fintech-compliance
```

Compose with `overlays/data-analyst-stack` when executing SQL/DuckDB feature extraction or Metabase risk monitoring dashboards.

Last updated: 2026-10-15
