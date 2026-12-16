# Dataset cards and acquisition

## Original article
DOI https://doi.org/10.37547/tajas/Volume07Issue08-06. The paper synthesizes secondary literature, public hospital performance reports, case studies, and previously published practitioner interviews. It identifies broad sources (WHO, HIMSS, Deloitte and journal publications) but does not disclose a machine-learning training dataset, a complete source-level extraction table, source-linked facility rows, precise numeric time series, train/validation/test partitions or code. Neither original hospital records nor original interview transcripts are available in this package. No exact training or reproduction can be claimed.

## Independent official benchmark (CMS Provider Data Catalog)
Download the **same release snapshot** of these three publicly accessible datasets, not three unrelated releases. Use provider catalog's download full dataset / data archive. Record release date, acquisition timestamp, exact URLs, CSV filename, source field definitions, license/reuse terms, and file hashes. The user-declared release label is preserved, but the adapter cannot automatically authenticate equal release provenance. The source pages and dictionaries were verified via public search; actual files were not downloaded in this environment.

| Dataset | Official link | Purpose |
|---|---|---|
| Hospital General Information | https://data.cms.gov/provider-data/dataset/xubh-q36u | Facility registry and ownership/type context |
| Timely and Effective Care - Hospital | https://data.cms.gov/provider-data/dataset/yv7e-xc69 | OP-18b and OP-22 process measures |
| Hospital Readmissions Reduction Program | https://data.cms.gov/provider-data/dataset/9n3s-kdb3 | Condition-specific excess readmission ratios |

Official dictionary: https://data.cms.gov/provider-data/; hospital measure definitions/current reporting periods at https://data.cms.gov/provider-data/topics/hospitals/measures-and-current-data-collection-periods. These are US facility-level reporting data, NOT the global BI-adoption study dataset. They do not identify whether hospitals adopted BI, BI platform, payer-specific rates, utilization of dashboards, internal staffing/supply costs or patient-level records. Report publication and observation windows are distinct. The measures are not contemporaneous simply because released together. Current pages may be revised. The portal flags limitations in some publicly reported national readmission comparison values; use only specified HRRP columns as published, verify measure-specific data notes and do not invent missing comparisons.

### Field dictionary

| CSV and column | Meaning / role |
|---|---|
| general: Facility ID | Six-character provider identifier, string preserving leading zeros; join key, never model feature |
| general: State | Registry region, predictor/categorical cohort; not patient demographics |
| general: Hospital Type | Registry institutional category, predictor |
| general: Hospital Ownership | Original labels, mapped transparently to government, voluntary nonprofit, proprietary for-profit, or other/unknown |
| general: Emergency Services | Registry attribute, predictor; may vary over time |
| timely: Facility ID | Facility join key |
| timely: Measure ID | Select OP-18b, OP-22 only |
| timely: Score | Reported measure value; parse numeric only |
| timely: Sample | Reported count when available; audit only, never model predictor or pooling weight |
| timely: Footnote | Source quality caveat, retained locally; numeric values with footnotes counted in audit, review footnotes before public claims |
| timely: Start Date / End Date | Observation window, one per measure; not release date |
| HRRP: Facility ID | Join key |
| HRRP: Measure Name | Known READM-30-AMI/HF/PN/COPD/CABG/HIP-KNEE-HRRP codes |
| HRRP: Excess Readmission Ratio | Predicted readmission rate divided by expected rate, not raw readmission %, not claim denial rate |
| HRRP: Number of Discharges | Case count if numeric, audit only |
| HRRP: Footnote | Original caveat |
| HRRP: Start Date / End Date | Condition-specific observation window |

OP-18b: hospital median arrival-to-departure minutes among discharged ED patients excluding those transferred and certain psychiatric/mental health cases; not pure waiting time. OP-22: percentage leaving ED without being seen. HRRP: condition/procedure-specific risk-standardized predicted-to-expected ratio. A ratio above 1 is above expected in that CMS measure; it is not proof of harm or a hospital ranking. Do not combine units or treat means of medians/ratios as pooled patient rates. Reporting availability among registry facilities is not a true eligible-patient or eligible-hospital coverage rate; many hospitals may be out of scope.

### Pipeline
1. Preserve original identifiers, validate required headers, omit unnecessary address, phone and name fields. Reject invalid ID or conflicting metadata. Drop exact repeats; reject conflicting facility/measure/window records.
2. Select relevant measure codes, reject multiple distinct measurement windows per measure in supplied file; specify and document a prefiltered snapshot rather than cherry-picking periods.
3. Parse numeric scores/counts; unavailable, suppressed, invalid, negative or nonfinite scores become unavailable null; OP-22 values above 100 invalid. Keep missing sample counts null; no interpolated or fabricated clinical score. Preserve footnote strings. Document unmatched facility facts and excluded counts.
4. Build SQLite star schema `facility_dim`, `measure_dim`, `measure_fact` with explicit key and fact grain facility × measure × observation window. Load only matched facts. Read-only queries use parameters.
5. Summarize by ownership, state, hospital type. Report registry size, measure-record count, available count, unavailable count, absence, facility median/mean/IQR, units and reporting window. No patient weighting.
6. Compare observed government versus combined private nonprofit/proprietary hospitals independently per measure (minimum 10 per group), unadjusted mean difference, facility-resampling percentile bootstrap CI, Welch t-test and Holm correction across valid comparisons. This assumes independent facilities and cannot address geographic clustering, selection, case mix, reporting differences or BI adoption. Consider cluster-aware analysis and confounder modeling on suitable data before public conclusions.

### Training dataset for independent optional ML extension
Task: cross-sectional estimation of the reported OP-18b facility median using structural registry metadata. One record per facility with numeric target. This is not the original study, not patient-level triage, not forecast or validated imputation of suppressed scores.
- Predictors exactly state, ownership group, hospital type, emergency services. Exclude facility ID, actual OP-18b, sample/denominator, final ratings, HRRP predicted/expected components, and all quality measures as predictors. Registry may be measured later than the target window; this alone precludes claiming prediction as-of time.
- Default 60% train, 20% validation, 20% test (random distinct facilities). Alternative `--split state` disjoint states across three partitions, hold-out proportions may differ and require enough states. Fitted one-hot encoder handles unseen categories.
- Median baseline, Ridge, Random Forest, HistGradientBoosting. Train only on training rows; fixed hyperparameters; minimum validation MAE selects model; frozen later test scores for all four; MAE, RMSE in minutes, R², ownership subgroup error and validation permutation diagnostics. No real clinical deployment or future generalization claim.
- Missing target scores excluded; selection bias and censored reporting must be examined; never fill missing quality scores based on this prototype. Actual real CMS fit remains pending.

## Optional independent aggregate inputs: adoption & payer trends
CMS files do not contain BI adoption or payer trends. Separately authorized anonymous institutional aggregates may supply one facility code, ownership group, eligible staff count, dashboard user count, binary EHR-BI integration indicator and deployment months under consistent definitions. Summary uses summed users / summed eligible staff and fraction of reporting facilities with integration; small groups suppressed. No claim that CMS ownership measures adoption. Another authorized aggregate file may supply one row per quarter/payer (Medicare, Medicaid, Private, Self-pay) with eligible discharges, 30-day readmissions; compute numerator/denominator rate, suppress small denominators and verify definitions/eligibility. Do not imply fairness findings, actual payer-specific discrimination, or reproduce paper Figure 3 from artificial numbers. Review all disclosure risk and coverage before sharing. No patient-level data.

## Test fixtures
`demo` generates 300 fictional CMS-shaped hospitals, 600 timely facts, 1,800 HRRP facts (2,400 total), one independent 60-facility adoption fixture, and 80 artificial payer/quarter rows (2016–2020). Fake state codes and nonoriginal random values are deliberate. Demonstration performance is not scientific evidence. Keep raw CSVs, databases, row outputs and secrets ignored by Git.

## Live release verification (2026-12-16)

Run against the real files, not only the fixtures. `python -m bi_lab fetch` recorded `results/cms_2026-12-16/provenance.json`; two independent downloads were byte-identical.

| File | Portal dataset | Portal "released" | Portal "modified" | Rows | Observation window(s) |
|---|---|---|---|---|---|
| general | xubh-q36u | 2026-11-12 | 2026-10-26 | 5,435 | registry |
| timely | yv7e-xc69 | 2026-11-12 | 2026-10-19 | 161,313 | OP_18b 2025-01-01 to 2025-12-31; OP_22 2024-01-01 to 2024-12-31 |
| hrrp | 9n3s-kdb3 | 2026-11-12 | 2026-01-26 | 18,330 | 2021-07-01 to 2024-06-30 (FY2026 file) |

**The three files share a portal release date but not a content date.** HRRP is the FY2026 cycle and is older than the others. Same-release identity is the portal's metadata, not something the code can authenticate.

Differences from the fixture assumptions, all handled:
1. **Measure IDs use underscores** in the live file (`OP_18b`, `OP_22`), the code uses hyphens. Without normalization the run fails with "No selected measures". The loader now maps `_` to `-` for measure IDs.
2. **Windows differ by measure** (see table). The loader requires one window per measure and reports it; it never merges windows.
3. **Extra columns** (name, address, telephone, county) are dropped at read time by `usecols`.
4. **222 fact rows** carry a Facility ID absent from the registry and are excluded and counted.
5. **Ownership strings in the registry:** Voluntary non-profit - Private 2,341; Proprietary 1,064; Government - Hospital District or Authority 512; Government - Local 391; Voluntary non-profit - Other 350; Voluntary non-profit - Church 261; Government - State 212; Veterans Health Administration 132; Physician 80; Government - Federal 43; Department of Defense 32; Tribal 17. VA, DoD, Tribal and Physician map to `other_or_unknown` (a deliberate, documented choice; VA hospitals report no OP-18b).
6. **OP-18b observed for 4,077 facilities; OP-22 for 3,806 (sums of the per-ownership `available` counts in `docs/RESULTS_CMS.md`).** Rows present but non-numeric are `unavailable`; facilities absent from the measure file are `not_in_measure_file`.
7. **HRRP**: 3,055 facilities x six conditions = 18,330 rows; numeric ratios for 11,720; `Number of Discharges` is "N/A" for 10,088 rows. Counts and ratios are kept separate.
8. The catalog metadata license field is empty. Reuse terms must be confirmed at the portal. No raw CMS file is committed.
