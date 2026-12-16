"""Local-only interactive BI research viewer, never a hospital ranking tool."""
from pathlib import Path
import json
import pandas as pd
import streamlit as st
from bi_lab.data import MEASURES

st.set_page_config(page_title="Healthcare BI Performance Observatory",layout="wide")
st.title("Healthcare BI Performance Observatory")
st.warning("Historical or synthetic facility aggregates; not a patient-, hospital-selection, clinical or policy decision tool.")
root=Path("runs");root.mkdir(exist_ok=True)
runs=[d for d in sorted(root.iterdir()) if d.is_dir() and not d.is_symlink()]
coh,bench,ext=st.tabs(["Clinical and operational KPIs","Cross-sectional benchmark","Adoption and payer trends"])
choices=[d.name for d in runs if (d/"report.json").is_file() and (d/"kpis.csv").is_file()]
if choices:
    selected=st.selectbox("Warehouse research run",choices)
    d=root/selected;report=json.loads((d/"report.json").read_text())
    st.caption(f"Data provenance: {report['data_kind']} | declared release {report['declared_release']}")
else:d=None;st.info("Run the warehouse pipeline first.")
with coh:
    if d is not None:
        k=pd.read_csv(d/"kpis.csv")
        measure=st.selectbox("Measure (different units never pooled)",list(MEASURES),
                             format_func=lambda m:f"{m} — {MEASURES[m]['label']}")
        dimension=st.selectbox("Cohort dimension",["ownership_group","state","hospital_type"])
        minimum=st.slider("Minimum observed facilities",5,100,10)
        sub=k[(k.measure_id==measure)&(k.dimension==dimension)&(k.available>=minimum)]
        st.caption(f"Unit: {MEASURES[measure]['unit']}. Each facility weighted equally.")
        if sub.empty:st.info("No cohorts satisfy the threshold.")
        else:
            st.bar_chart(sub.set_index("category")[["facility_median"]])
            st.dataframe(sub,hide_index=True)
        st.caption("Reporting availability denominator is all registry facilities in the cohort, not clinical eligibility.")
        st.dataframe(k[(k.measure_id==measure)&(k.dimension==dimension)][["category","registry_facilities","reported_rows","available","unavailable","not_in_measure_file"]],hide_index=True)
        comp=pd.read_csv(d/"ownership_comparison.csv")
        st.subheader("Unadjusted ownership contrast")
        st.dataframe(comp[comp.measure_id==measure],hide_index=True)
        st.caption("Ownership is not BI adoption. Associations do not prove cause or quality superiority.")
with bench:
    if d is not None and report["benchmark"] is not None:
        st.caption(report["benchmark"]["task"])
        st.write("Validation-selected model:",report["benchmark"]["selected_model"])
        st.dataframe(pd.read_csv(d/"model_metrics.csv"),hide_index=True)
        st.image(str(d/"benchmark.png"))
        st.dataframe(pd.read_csv(d/"subgroup_error.csv").query("facilities >= 10"),hide_index=True)
        st.dataframe(pd.read_csv(d/"validation_importance.csv"),hide_index=True)
        st.caption("No use of target-related ratios or score samples as model features. Importance is not causal.")
    else:st.info("No model benchmark in selected run.")
with ext:
    options=[p.name for p in runs if (p/"extras_manifest.json").is_file()]
    if options:
        path=root/st.selectbox("Independent aggregate run",options)
        st.caption(json.loads((path/"extras_manifest.json").read_text())["data_kind"])
        st.dataframe(pd.read_csv(path/"adoption_summary.csv"),hide_index=True)
        payer=pd.read_csv(path/"payer_trends.csv")
        st.line_chart(payer.pivot(index="quarter",columns="payer",values="rate_pct"))
        st.caption("Payer series require separate authorized counts; not available from CMS facility snapshot.")
    else:st.info("Optional independent aggregate run unavailable.")
