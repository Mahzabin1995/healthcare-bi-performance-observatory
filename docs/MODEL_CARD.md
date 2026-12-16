# Model card: cross-sectional OP-18b facility benchmark

## Intent
Estimate a facility's **reported** median ED arrival-to-departure minutes (CMS measure OP_18b) from four structural registry attributes, to show how much of the cross-hospital variation is explained by facility type and geography before any claim about ownership or business intelligence is made. It is a diagnostic benchmark, **not** a forecast, triage tool, hospital rating, staffing model or policy instrument.

## Not the paper's model
The 2025 article trains no model and discloses no architecture, data split or hyperparameters. Nothing here reproduces or approximates a model from the article.

## Data
CMS Provider Data Catalog, retrieved 2026-12-16 (see `results/cms_2026-12-16/provenance.json`). Unit of analysis: one facility. Target: OP-18b score for 2025-01-01 to 2025-12-31 where observed and numeric (4,077 of 5,435 registry facilities). Missing or suppressed targets are excluded, **not imputed**; missingness is structured (VA, psychiatric, children's, long-term, cancer and rural emergency hospitals report no OP-18b), so the benchmark applies only to hospital types that report it.

## Field lineage
| Model input | CMS file and column | Transformation | Role |
|---|---|---|---|
| state | General Information: State | none | feature, one-hot |
| ownership_group | General Information: Hospital Ownership | mapped: Government* to government; Voluntary non-profit* to private_nonprofit; Proprietary to private_forprofit; all else (VA, DoD, Tribal, Physician) to other_or_unknown | feature, one-hot |
| hospital_type | General Information: Hospital Type | none | feature, one-hot |
| emergency_services | General Information: Emergency Services | none | feature, one-hot |
| target | Timely and Effective Care: Score where Measure ID = OP_18b | numeric parse; negative or non-finite becomes NULL | label |
| facility_id | any file | text, leading zeros preserved | join key only, never a feature |
Excluded on purpose: facility ID, name, address, any other quality measure, HRRP components, Sample sizes, footnotes.

## Training and evaluation
Random 60/20/20 facility split, or a state-disjoint split (`--split state`), seed 42. Encoder fitted on train only; unseen categories ignored. Four fixed-parameter estimators: median baseline, Ridge (alpha 10), random forest (300 trees, min leaf 5), histogram gradient boosting (150 iterations, 15 leaves, L2 2). Choice by lowest validation MAE, frozen before test scoring. Reported: MAE, RMSE (minutes), R2, ownership subgroup error with counts, validation permutation importance, and a facility-bootstrap CI for test MAE of the selected model minus the median baseline.

## Measured performance (CMS, 2026-12-16 retrieval)
| Split | Test facilities | Selected | Test MAE | Median-baseline MAE | Difference (95% CI) |
|---|---|---|---|---|---|
| Facility | 816 | random forest | 28.28 | 39.66 | -11.39 (-13.10, -9.66) |
| State | 820 | histogram GB | 33.36 | 41.33 | -7.97 (-9.60, -6.34) |
Full tables in `docs/RESULTS_CMS.md`. On the random split the three non-baseline models differ by about 0.1 minute, so the selected one is a tie-break, not a finding. The state-disjoint split is harder (about 5 minutes more error), the honest number for any new-geography use.

## Known limitations
- Hospital type carries almost all the signal (validation permutation about 12 minutes of MAE). The model largely rediscovers that Critical Access and Acute Care hospitals differ.
- The registry snapshot may be dated differently from the target window; this is estimation, not prediction.
- Reporting is selective, so error is unknown for hospitals that do not report OP-18b.
- No uncertainty accounts for state clustering in the paired CI.
- No fairness assessment beyond ownership-group MAE, whose groups are small (10 to 507 facilities).
- Pooled median of facility values is not patient-level time.

## Appropriate and inappropriate use
Appropriate: teaching and methods comparison; checking how much structure explains a cross-hospital measure. Inappropriate: ranking hospitals, setting staffing or funding, patient advice, claims that BI adoption changes ED time.
