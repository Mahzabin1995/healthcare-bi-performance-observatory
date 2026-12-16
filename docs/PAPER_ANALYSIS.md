# Research analysis and evidence traceability

**Working citation following masthead:** Rahman, M. B., Saeed, M., Lama, K. Y., & Roy, K. K. (2025). Data-driven healthcare: the role of business intelligence tools in optimizing clinical and operational performance. *The American Journal of Applied Sciences*, 7(8), 50–73. 18 August 2025. DOI https://doi.org/10.37547/tajas/Volume07Issue08-06. The supplied article lists the four authors in this order, Mahzabin Binte Rahman first, affiliated with Trine University. The citation box on p. 50 lists only Maham Saeed; publisher/DOI metadata must be reconciled before claiming formal first-author citation status. The DOI resolves (HTTP 302) to the publisher page https://theamericanjournals.com/index.php/tajas/article/view/6554/6040. Publication indicates CC BY 4.0.

## Contribution and methodology
The article integrates clinical decision support, operational efficiency, and comparative public/private BI implementation. It emphasizes that analytical dashboards must be connected to data governance, change management and institutional readiness. Methods pp. 54–55 describe secondary mixed-methods synthesis: published case studies, institutional dashboards, publicly available reports, previously published practitioner interviews and systematic reviews; descriptive statistics, t-tests and regressions where applicable using Excel/SPSS, visualizations using Tableau/Matplotlib, thematic analysis with NVivo, PRISMA/STROBE as reporting references. There is no named original downloadable training set or disclosed trained model architecture, original extracted numeric source-level table, cohort size or precise statistical outputs. Unlike the healthcare strategy article, this paper does not report an original 18-executive/nine-institution interview study. Avoid conflating the papers.

## Reported results (not new experiments)
| Location | Reported observation |
|---|---|
| Abstract p. 50 | Up to 35% shorter patient wait time; 20% lower readmissions; 25% higher staff use. Distinct scope from specific cases below. |
| Fig. 3 p. 59 | 20-quarter 2016–2020 payer lines: visually ~17% Medicare, ~13.6% Medicaid, ~11.9% self-pay, ~8.5% private; flat plotted lines, underlying source numerators/denominators not supplied. These are figure readings only, not verified time-series data. |
| Fig. 4 p. 61 and p. 64 | Dashboard usage public 38%, private 64% (+26 pp); EHR-BI integration public 41%, private 78% (+37 pp); denominators not disclosed. |
| Fig. 5 p. 63 and p. 64 | Workforce utilization +25%; equipment downtime −17% in figure (text describes 17% more availability, not equivalent); inventory waste −22%; surgical kit waste −14%; claims denials −20%; reimbursement time 28% improvement as stated, direction/sign of turnaround not unambiguously quantified in figure. |
| p. 63 | Critical-care response time −27%; ED prioritization accuracy +32%; ALOS 1.8 days shorter among certain chronic illness cases; CAUTI −21%, SSI −19% over two years; postoperative readmissions −18%. |
| p. 64 | Evidence-based pathway compliance +24%; one metropolitan group oncology efficacy +15%; chronic disease adherence +29% over 12 months; procurement savings 11% of quarterly budget; operating margin +8% as reported (not 8 percentage points without evidence). |
| p. 64 | Private implementation 9–12 months vs public 18–24 months; one pilot public hospital dashboard engagement +47% in six months; case examples patient complaints −36% and follow-up compliance +40% in four months. |

No study-level sample counts, detailed definitions, raw observations, uncertainty estimates or original numeric source files are given for these claims. Abstract figures and case-study results are not equivalent. Equipment downtime reduction vs relative availability gain require baseline; 28% reimbursement enhancement cannot be assumed 28% longer/shorter without definition. Hospital ownership is not payer category. The study acknowledges secondary data, confounding, positive reporting/publication bias, heterogeneous systems, variable BI definitions, and missing societal/ethical/long-term validation. Findings motivate research rather than establishing causal efficacy or promised savings.

## Figure-to-code mapping
- Figure 1, p. 53: BI functional domains (clinical decisions, analytics, dashboards, inventory) → warehouse plus analytical view; no operational inventory data in CMS.
- Figure 2, p. 55: source screening/statistical/thematic workflow → provenance, data validation, unit/period controls, SQL and comparative measures; no original qualitative coding available.
- Figure 3, p. 59: payer-specific readmission trends → separate authorized aggregate module with numerator/denominator per payer-quarter; no claim that CMS files contain payer data; no reproduction using invented coordinates.
- Figure 4, p. 61: public/private dashboard usage and EHR integration → optional separate adoption aggregate module, not inferred from ownership alone.
- Figure 5, p. 63: operational outcome gains → metric-specific reporting and evidence ledger. CMS operational throughput and clinical HRRP are narrow independent indicators, not the six original metrics. No attempt to infer workforce utilization, equipment utilization, waste, claims or financial effects from mismatched data.

## New architecture, evaluation and limitations
This new repository is a BI observatory, not a fraud classifier or hospital capacity time series project. It integrates CMS registry + timely/effective care + HRRP into normalized SQLite dimensions/facts, audits missing scores/footnotes/window mismatches, and produces disaggregated cohort measures with facility denominators. Its additional structural-metadata regression task estimates reported ED throughput cross-sectionally and supplies a validation baseline; not a clinical model, future forecast or imputing tool. Fixed model settings and splits are clearly new. Validated on artificial inputs only. Separate optional adopted-dashboard usage and payer aggregates transform standardized counts into rates with disclosure suppression. Neither original secondary dataset nor actual CMS data was run here. Any real validation must address source revisions, case mix, eligibility, ownership confounders, geography, facility types and reporting bias. To evaluate BI adoption causally, collect trustworthy adoption timing and comparable longitudinal outcomes, use suitable controlled study designs and verify identification assumptions; do not infer BI effects from CMS ownership differences. No raw patient data, claims adjudication or actual hospital ranking.

References beyond source article:
- CMS General Information https://data.cms.gov/provider-data/dataset/xubh-q36u
- CMS Timely and Effective Care https://data.cms.gov/provider-data/dataset/yv7e-xc69
- CMS HRRP https://data.cms.gov/provider-data/dataset/9n3s-kdb3
- CMS measures/reporting periods https://data.cms.gov/provider-data/topics/hospitals/measures-and-current-data-collection-periods

## Independent metadata check (2026-12-16)

- **Crossref** (`api.crossref.org/works/10.37547/tajas/Volume07Issue08-06`): title "Data-Driven Healthcare: The Role of Business Intelligence Tools in Optimizing Clinical and Operational Performance"; journal *The American Journal of Applied Sciences*, volume 7, issue 08, pages 50-73; published 2025-08-18; publisher The USA Journals. Named authors in order: Mahzabin Binte Rahman, Maham Saeed, Kami Yangzen Lama, Keya Karabi Roy. The record also holds four blank author entries (one marked "first", which precedes Rahman) and **no** deposited references and **no** license field.
- **Printed article**: the masthead lists the same four authors; the citation box on p. 50 lists only Maham Saeed.
- **Conclusion**: the four-author form is corroborated by two independent sources. The citation-box and blank-author entries are publisher metadata defects. Request a correction; do not treat the box as authoritative.
- **Not verified**: the Scholar and GitHub profiles supplied by the requester; the verified-email-domain claim; any individual contribution.
