# Healthcare BI Performance Observatory

**A reproducible research companion to *Data-driven healthcare: the role of business intelligence tools in optimizing clinical and operational performance* (2025), whose masthead lists Mahzabin Binte Rahman first.**

This repository turns the article's theme into something a reader can inspect and re-run: a standardized hospital-measure warehouse built from official CMS public files, explicit data-quality rules, measure-by-measure cohort comparisons with honest uncertainty, a transparent machine-learning benchmark, and a local dashboard. It is a **research reference**, not a hospital-selection tool, a clinical decision system, or the original study's code.

## Research spotlight

Mahzabin Binte Rahman is listed first in the article's masthead and is affiliated with Trine University's Master of Science in Business Analytics program (Detroit, Michigan). The coauthored study examines how business intelligence can connect clinical and operational performance analysis with strategic data governance. This independent companion translates that research theme into an auditable facility-level BI warehouse, standardized metric analytics and a transparent benchmark, making the work easier to inspect and extend.

- Article: [10.37547/tajas/Volume07Issue08-06](https://doi.org/10.37547/tajas/Volume07Issue08-06), *The American Journal of Applied Sciences* 7(8), 50-73, 18 August 2025.
- Authors (masthead order): Mahzabin Binte Rahman, Maham Saeed, Kami Yangzen Lama, Keya Karabi Roy. All four are credited.
- Profiles supplied by the requester, not independently verified here: [Google Scholar](https://scholar.google.com/citations?user=2YdyhAoAAAAJ), [GitHub](https://github.com/Mahzabin1995).
- **Metadata discrepancy.** The article's own citation box (p. 50) names only Maham Saeed. The masthead and the Crossref record for the DOI (checked 2026-12-16) both list the four authors above in that order. The Crossref record also carries four empty author stubs and no deposited reference list, so a corrected deposit is worth requesting from the publisher. Until then, cite the four-author form.
- Individual roles (design, programming, analysis, writing) are **not** asserted anywhere in this repository. See [docs/CONTRIBUTIONS.md](docs/CONTRIBUTIONS.md).

## What the article is, and what this repository is not

The article is a secondary mixed-methods synthesis of published reports, case studies and literature (pp. 54-55). It does not release source-level data, a trained model, code or full inferential outputs, so **none of its numbers is reproduced here**. The CMS files used below are independent public data. They contain no business-intelligence adoption measure, no payer-specific cohort and no workforce, inventory or revenue-cycle data, so they cannot test the article's central claim that BI improves performance.

## Architecture

```mermaid
flowchart TD
    A[CMS Hospital General Information] --> D[Validated ELT: IDs, windows, missingness, measure-ID normalization]
    B[CMS Timely and Effective Care] --> D
    C[CMS HRRP] --> D
    D --> E[SQLite star schema: facility and measure dimensions, measure facts]
    E --> F[Cohort KPIs: ownership, state, hospital type]
    F --> I[Pooled ownership contrast: facility and state-cluster bootstrap, Welch, Holm]
    F --> S[Within-hospital-type contrast]
    E --> G[OP-18b structural-metadata benchmark]
    G --> H[Train / validation / holdout: facility or state split]
    H --> J[MAE, RMSE, R2, paired gain over median, subgroup error, validation permutation]
    K[Separately authorized adoption and payer aggregates] --> L[Rates with small-cell suppression]
    I --> M[Markdown results and local Streamlit dashboard]
    S --> M
    J --> M
    L --> M
```

## Measured results on the real CMS release

Data: CMS Provider Data Catalog, portal "released" 2026-11-12, retrieved 2026-12-16 04:15 UTC. File hashes and per-file portal dates are in [results/cms_2026-12-16/provenance.json](results/cms_2026-12-16/provenance.json). Full tables, generated from the run artifacts: [docs/RESULTS_CMS.md](docs/RESULTS_CMS.md).

| Fact | Value |
|---|---|
| Registry facilities | 5,435 |
| OP-18b observed facilities (target for the benchmark) | 4,077 |
| Observation windows | OP-18b 2025; OP-22 2024; HRRP 2021-07-01 to 2024-06-30 (differ by measure) |
| Fact rows loaded / unavailable (stored NULL, never zero) | 27,418 / 7,891 |

**Headline: the pooled ownership gap is mostly hospital-type mix.**

| OP-18b, median ED arrival-to-departure (minutes) | Government minus private | 95% interval |
|---|---|---|
| Pooled (853 government vs 3,155 private) | -18.45 | facility bootstrap -22.42 to -14.30; state-cluster -25.62 to -11.31 |
| Within Acute Care Hospitals only | -1.88 | -7.51 to 3.74 |
| Within Critical Access Hospitals only | -1.39 | -4.33 to 1.55 |

Critical Access Hospitals have a facility median of 114 minutes and Acute Care Hospitals 170, and government hospitals include many critical-access facilities. The apparent "government hospitals are faster" result disappears within type. Likewise OP-22 (left without being seen) is pooled -0.21 percentage points (Holm p = 0.021) but the state-cluster interval (-0.48 to 0.11) crosses zero and the within-type Acute Care estimate flips sign (+0.25, Holm p = 0.115). HRRP ratios differ by under 0.01 between groups; none survives Holm correction at 0.05 (smallest: HF 0.061, PN 0.064).

**Benchmark** (cross-sectional estimation of the reported OP-18b facility median from state, ownership group, hospital type and emergency-services flag only; fixed seed 42):

| Split | Train / validation / test facilities (states) | Selected on validation | Test MAE, selected | Test MAE, median baseline | Selected minus baseline |
|---|---|---|---|---|---|
| Random facility | 2,446 / 815 / 816 (52 / 52 / 53) | random forest | 28.28 min (R2 0.42) | 39.66 min | -11.39 min (95% CI -13.10 to -9.66) |
| State holdout | 2,313 / 944 / 820 (31 / 11 / 11) | histogram GB | 33.36 min (R2 0.30) | 41.33 min | -7.97 min (95% CI -9.60 to -6.34) |

Ridge, random forest and gradient boosting are within about 0.1 minute of each other on the random split, so the "winner" there is not meaningful. Validation permutation puts hospital type first by a wide margin (about 12 minutes of MAE), which is the same fact as the confounding above. This is structural estimation, not forecasting and not a hospital score.

### Paper-reported values versus what was measured here

| Paper-reported (secondary sources, not reproduced) | Measured here | Comparable? |
|---|---|---|
| Wait time down by up to 35%; readmissions down 20% | OP-18b / OP-22 / HRRP ratios by ownership | No. No pre/post, no BI adoption, no control group. |
| Dashboard use 38% public vs 64% private; EHR-BI integration 41% vs 78% | Nothing | No. Adoption is not in CMS files; the adoption module needs separately authorized aggregates. |
| Payer-type readmission lines (Fig. 3) | Nothing | No. HRRP is hospital-by-condition, not payer-by-quarter. |
| Workforce utilization +25%, inventory waste -22%, claim denials -20% | Nothing | No. Not in any CMS file used. |

The article's 35% wait-time figure and this repository's OP-18b contrast should not be read together: the first is a claimed before/after change attributed to BI in cited studies; the second is a cross-hospital difference in a median that moves with hospital type.

## Quick start

Python 3.11 or 3.12. The exact resolved environment that was tested is pinned in [requirements-lock.txt](requirements-lock.txt).

```bash
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements-lock.txt   # or requirements.txt for ranges
python -m pip install -r requirements-dashboard.txt coverage
python -m unittest discover -s tests -v
```

**Offline demonstration (fictional data, code verification only).**

```bash
python -m bi_lab demo --out data/demo --facilities 300 --seed 42
python -m bi_lab run --general data/demo/general.csv --timely data/demo/timely.csv --hrrp data/demo/hrrp.csv \
  --kind synthetic_demo --release DEMO-ONLY --out runs/demo --quick --boot 50
python -m bi_lab extras --adoption data/demo/adoption.csv --payer data/demo/payer.csv --kind synthetic_demo --out runs/extras
```

**Real CMS files.** `fetch` downloads only from `https://data.cms.gov`, caps size, hashes every file and writes `provenance.json`.

```bash
python -m bi_lab fetch --out data/cms
REL="CMS PDC portal released YYYY-MM-DD; retrieved <UTC timestamp>"   # copy from data/cms/provenance.json
python -m bi_lab run --general data/cms/general.csv --timely data/cms/timely.csv --hrrp data/cms/hrrp.csv \
  --kind cms_public_snapshot --release "$REL" --out runs/cms --seed 42
python -m bi_lab run --general data/cms/general.csv --timely data/cms/timely.csv --hrrp data/cms/hrrp.csv \
  --kind cms_public_snapshot --release "$REL" --out runs/cms_state_holdout --split state --seed 42
python -m bi_lab render --run runs/cms --run runs/cms_state_holdout --out docs/RESULTS_CMS.md
```

Use a fresh `--out` directory every time. If a release has too few observed OP-18b rows, add `--skip-model` and keep the BI analysis. The real CMS Timely file names measures `OP_18b` and `OP_22`; the loader normalizes them to `OP-18b` and `OP-22`.

**Dashboard (local only).**

```bash
streamlit run dashboard.py --server.address 127.0.0.1
```

## Outputs of a run

| File | Purpose |
|---|---|
| warehouse.sqlite | Normalized facility and measure dimensions plus facts, with key constraints; read-only access in code |
| report.json, manifest.json | Provenance, counts, windows, configuration, package versions, output hashes, caveats |
| kpis.csv | Per-cohort availability, medians, quartiles and windows, by ownership, state and type |
| ownership_comparison.csv | Pooled government-minus-private contrast: facility and state-cluster intervals, Welch, Holm |
| ownership_by_hospital_type.csv | Same contrast within each hospital type |
| model_metrics.csv, subgroup_error.csv, validation_importance.csv | Benchmark scores, ownership subgroup error, permutation diagnostic |
| split_manifest.csv, test_predictions.csv | Facility-level benchmark evidence; **never commit**, ignored by Git |
| quality.png, benchmark.png | Figures |

## Documentation

- [docs/RESULTS_CMS.md](docs/RESULTS_CMS.md) measured results with provenance.
- [docs/TRACEABILITY.md](docs/TRACEABILITY.md) paper question, source page, claim, companion code, validation, open evidence.
- [docs/DATASETS.md](docs/DATASETS.md) dataset cards, field dictionary, pipeline rules, live-release verification.
- [docs/MODEL_CARD.md](docs/MODEL_CARD.md) benchmark model card and field lineage.
- [docs/PAPER_ANALYSIS.md](docs/PAPER_ANALYSIS.md) article analysis and reported values.
- [docs/VERIFICATION.md](docs/VERIFICATION.md) what was executed, with counts.
- [docs/CONTRIBUTIONS.md](docs/CONTRIBUTIONS.md) credit and attribution rules.

## Research safeguards

- Each measure keeps its own unit and window. Unlike measures are never averaged. Facility means of medians are not patient-weighted rates.
- OP-18b is median arrival-to-departure for a defined discharged population, not pure waiting time. HRRP values are predicted-to-expected ratios, not readmission percentages and not claim denials.
- Suppressed, unavailable or non-numeric scores are stored as NULL and never imputed. "Not in the measure file" and "unavailable" are reported separately, and neither is a clinical eligibility denominator.
- Government vs private is a registry category. It is not BI adoption, and the comparisons are unadjusted associations. Without adoption timing and a credible comparison design, no BI effect can be estimated from these files.
- The benchmark uses structural metadata only (no ID, no other measure, no sample size) and makes no patient-level, prospective or policy claim.
- Row-level outputs, SQLite files and raw CMS CSVs are Git-ignored. Only aggregates and provenance are published.

## Limitations to read before citing anything

Registry attributes may be dated differently from the target window. OP-22, OP-18b and HRRP cover different periods. HRRP in the current release is the FY2026 file (window ending 2024-06-30), older than the other two. VA, Department of Defense, Tribal and physician-owned hospitals sit in `other_or_unknown` (VA and psychiatric hospitals have no OP-18b values), so "government" here means the CMS "Government - ..." categories. State clustering is addressed only by an interval; there is no hierarchical model, case-mix or size adjustment. The adoption and payer modules run on generated fixtures only.

## Rights, license and citation

The article is CC BY 4.0 per its own page. That does not license this code or CMS data. **No license file is included yet**: the repository owner must choose one and confirm every contributor agrees. CMS data are public, but the catalog's license field is empty, so confirm reuse terms at the portal before redistributing raw files (none are redistributed here). See [CITATION.cff](CITATION.cff); cite the article separately.

Development used AI assistance. The code and documentation were reviewed and tested by running them (see [docs/VERIFICATION.md](docs/VERIFICATION.md)); that is a statement about the software, not about the original research.
