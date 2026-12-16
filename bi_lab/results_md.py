"""Render run artifacts into Markdown so every published number comes from a file, not retyping."""
import json
from pathlib import Path
import pandas as pd
from .data import MEASURES

def _cell(v,digits):
    if v is None or (isinstance(v,float) and pd.isna(v)):return ""
    if isinstance(v,float):return f"{v:.{digits}f}"
    return str(v).replace("|","\\|")

def md_table(df,digits=3):
    cols=list(df.columns)
    head="| "+" | ".join(cols)+" |\n|"+"|".join("---" for _ in cols)+"|\n"
    return head+"".join("| "+" | ".join(_cell(v,digits) for v in row)+" |\n" for row in df.itertuples(index=False))

def _banner(report):
    if report["data_kind"]=="synthetic_demo":
        return ("> **SYNTHETIC FIXTURE OUTPUT.** Fictional facilities, not CMS or paper data. "
                "These numbers verify code paths only and say nothing about hospitals.\n\n")
    return ("> Computed from the CMS public files named below. Associations are unadjusted and descriptive; "
            "nothing here ranks hospitals or shows an effect of business intelligence.\n\n")

def _audit(report):
    a=report["data_audit"];t=a["timely"];h=a["hrrp"]
    rows=[("Registry facilities",a["registry_facilities"]),("Timely rows read / OP-18b+OP-22 selected",f"{t['input_rows']} / {t['selected_rows']}"),
          ("HRRP rows read / selected",f"{h['input_rows']} / {h['selected_rows']}"),
          ("Fact rows matched to registry",a["matched_fact_rows"]),("Fact rows excluded (ID not in registry)",a["unmatched_fact_rows_excluded"]),
          ("Facts unavailable (stored NULL, never zero)",a["unavailable_facts"]),
          ("Numeric scores carrying a footnote (timely / HRRP)",f"{t['numeric_footnote_rows']} / {h['numeric_footnote_rows']}")]
    windows=pd.DataFrame([{"measure":p["measure_id"],"start":p["start_date"],"end":p["end_date"]} for p in t["periods"]+h["periods"]])
    hashes=pd.DataFrame([{"file":k,"sha256":v} for k,v in a["source_hashes"].items()])
    return (md_table(pd.DataFrame(rows,columns=["Item","Value"]))+"\nObservation windows (one per measure; they differ across measures):\n\n"
            +md_table(windows)+"\nSource file hashes:\n\n"+md_table(hashes))

def _section(run_dir):
    run_dir=Path(run_dir);report=json.loads((run_dir/"report.json").read_text())
    out=[f"## Run `{run_dir.name}`\n\n",_banner(report),f"Declared release: {report['declared_release']}\n\nSeed {report['seed']}, quick={report['quick']}.\n\n","### Data audit\n\n",_audit(report),"\n"]
    k=pd.read_csv(run_dir/"kpis.csv");k=k[k.dimension=="ownership_group"]
    cols=["category","measure_id","registry_facilities","reported_rows","available","unavailable","not_in_measure_file","facility_median","q25","q75"]
    out+=["### Reporting availability and facility medians by ownership\n\n","Each facility counts once. `available` = observed numeric values; `unavailable` = row present, value suppressed or not numeric; `not_in_measure_file` = registry facility with no row. Medians are medians of facility medians, not patient-weighted.\n\n",md_table(k[cols],2),"\n"]
    c=pd.read_csv(run_dir/"ownership_comparison.csv")
    cc=["measure_id","unit","government_n","private_n","government_mean","private_mean","difference_gov_minus_private","ci_low","ci_high","ci_low_state_cluster","ci_high_state_cluster","p_holm"]
    out+=["### Ownership comparison (government minus combined private), unadjusted\n\n","`ci_*` = facility bootstrap; `ci_*_state_cluster` = bootstrap resampling whole states. A measure whose facility interval excludes zero but whose state-cluster interval does not should not be read as a clear difference.\n\n",md_table(c[cc],3),"\n"]
    sf=run_dir/"ownership_by_hospital_type.csv"
    if sf.is_file():
        st=pd.read_csv(sf);ok=st.dropna(subset=["difference_gov_minus_private"])
        out+=["### Ownership comparison within hospital type, unadjusted for anything else\n\n",f"Government minus private, estimated only where both groups have at least 10 observed facilities ({len(ok)} of {len(st)} measure-by-type cells). Holm is applied across the estimated cells. Compare with the pooled table above: a gap that shrinks here reflects hospital-type mix, not ownership.\n\n",md_table(ok.drop(columns=["note"]),3),"\n"]
    b=report["benchmark"]
    if b is None:return "".join(out+["### Benchmark\n\nSkipped for this run.\n\n"])
    out+=["### Benchmark\n\n",f"Task: {b['task']}.\n\nSplit `{b['split_mode']}`: "+", ".join(f"{k} {v['facilities']} facilities / {v['states']} states" for k,v in b["split"].items())+f". Observed target facilities: {b['observed_target_facilities']}. Selected by minimum validation MAE: **{b['selected_model']}**. Test states unseen in training: {', '.join(b['unseen_test_states']) or 'none'}.\n\n",md_table(pd.read_csv(run_dir/"model_metrics.csv"),3)]
    p=b["selected_vs_median"]
    if p["mean_mae_difference"] is None:out.append(f"\nSelected vs median baseline: {p['note']}\n\n")
    else:out.append(f"\nSelected model minus median baseline, mean absolute error on test: {p['mean_mae_difference']:.2f} min (95% facility-bootstrap CI {p['ci_low']:.2f} to {p['ci_high']:.2f}). {p['note']}\n\n")
    out+=["Held-out error by ownership group:\n\n",md_table(pd.read_csv(run_dir/"subgroup_error.csv"),2),"\n### Validation permutation diagnostic\n\n",md_table(pd.read_csv(run_dir/"validation_importance.csv"),3),"\nDiagnostic only; not causal. A state-holdout run gives `state` zero importance by construction because test states are unseen.\n\n"]
    return "".join(out)

def render(run_dirs,title="Healthcare BI Performance Observatory: measured run results"):
    synthetic=any(json.loads((Path(r)/"report.json").read_text())["data_kind"]=="synthetic_demo" for r in run_dirs)
    top="> **SYNTHETIC FIXTURE OUTPUT in this file: not CMS or paper data.**\n\n" if synthetic else ""
    head=f"# {title}\n\n{top}Generated by `python -m bi_lab render` from run artifacts; do not edit by hand.\n\nMeasures: "+"; ".join(f"`{k}` {v['label']} ({v['unit']})" for k,v in MEASURES.items())+"\n\n"
    return (head+"".join(_section(r) for r in run_dirs)).rstrip()+"\n"
