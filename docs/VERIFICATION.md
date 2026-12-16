# Verification record

Everything below was executed on 2026-12-16, Windows 11, Python 3.11.9, in a fresh virtual environment with NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0, scikit-learn 1.8.0, Matplotlib 3.10.8, Streamlit 1.68.0 (`requirements-lock.txt`).

## Source reconstruction
- 21 files extracted from `Healthcare_BI_Complete_Code.md`; all 21 SHA-256 values matched the file's own inventory before any change.
- Baseline before changes: 10 tests passed, 90% coverage, CLI untested.

## Test suite (current)
- `python -m unittest discover -s tests -v`: **43 tests, 0 failures, 0 errors, 0 skips**.
- `coverage report`: **99% of `bi_lab`** (487 statements, 7 missed). Missed lines are one defensive branch each plus the end of the CLI dispatcher.
- `python -m compileall -q bi_lab tests dashboard.py`: passed.
- `ruff check bi_lab dashboard.py --select E9,F,B`: clean. `bandit -r bi_lab dashboard.py`: one finding (B310, `urlopen`) reviewed and annotated: the URL is restricted to `https://data.cms.gov` by `checked_url` on the line before.
- `pip-audit` on the environment: only `setuptools 65.5.0` (build tooling in the venv, not a runtime dependency) was flagged.
- New tests added after running real data (written first, seen failing, then made to pass): measure-ID normalization; streamed SHA-256; state-cluster intervals (shape, order, determinism, suppression); paired baseline comparison; CLI end to end; read-only SQL and foreign keys; NULL-not-zero handling; fetch allow-list, size cap and provenance; Markdown rendering; within-hospital-type contrasts; five Streamlit AppTest interactions.

## Real CMS data
- `python -m bi_lab fetch --out data/cms` against data.cms.gov succeeded; a second independent download was byte-identical (SHA-256 equal for all three files).
- Real runs completed: facility split and state holdout, seed 42, 1,000 bootstrap draws. Artifacts and hashes: `results/cms_2026-12-16/`; tables: `docs/RESULTS_CMS.md`.
- The first attempt with the code exactly as supplied would have failed on the real file (`OP_18b` vs `OP-18b`); that defect is fixed and tested.

## Clean-clone reproduction
- Fresh `git clone` of commit `16e4c76`, fresh venv from `requirements-lock.txt` plus Streamlit and coverage: 43 tests passed; demo CLI produced 300 facilities split 180 / 60 / 60.

## Dashboard
- Headless interaction (Streamlit AppTest) on both the synthetic runs and the real CMS run: no exceptions across all measure and cohort-dimension combinations, threshold control and no-model run.
- `streamlit run dashboard.py` started on 127.0.0.1; `/_stcore/health` and `/` both returned HTTP 200. No screenshot was taken; no human visual review of layout has been done.

## Not verified
- GitHub Actions has not run (the repository has not been pushed from this machine).
- Python 3.12, Linux and macOS were not exercised locally; CI is configured for 3.11 and 3.12 on Ubuntu.
- The article's own numbers are not reproduced (no data released).
- Adoption and payer modules ran on generated fixtures only.
- Profile links, the verified-email-domain claim and individual contributions were not verified.
