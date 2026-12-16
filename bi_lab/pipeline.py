"""Auditable ELT, descriptive analytics, optional ML benchmark, and artifacts."""
from pathlib import Path
from datetime import datetime,timezone
import json
import platform
import importlib.metadata
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .data import load_inputs,sha,URLS,MEASURES
from .warehouse import create_warehouse,read_facilities,read_facts
from .metrics import summarize,compare_ownership,compare_ownership_stratified
from .model import train_benchmark

def save_json(p,obj):Path(p).write_text(json.dumps(obj,indent=2,allow_nan=False)+"\n")

def plot_quality(out,kpis):
    a=kpis[(kpis.dimension=="ownership_group")&(kpis.measure_id=="OP-18b")].copy()
    fig,ax=plt.subplots(figsize=(8,4.5))
    ax.bar(a.category,a.availability_among_registry,color="#478CB1")
    ax.set(ylabel="Observed values / registered facilities",ylim=(0,1.05),
           title="OP-18b reporting availability (not eligibility or quality)")
    ax.tick_params(axis="x",rotation=20);fig.tight_layout();fig.savefig(out/"quality.png",dpi=160);plt.close(fig)

def plot_benchmark(out,m):
    data=m[m.split=="test"]
    fig,ax=plt.subplots(figsize=(7,4))
    ax.bar(data.model,data.mae_minutes,color="#478CB1")
    ax.set(ylabel="Held-out MAE (minutes)",title="Cross-sectional ED throughput estimation")
    fig.tight_layout();fig.savefig(out/"benchmark.png",dpi=160);plt.close(fig)

def run(general,timely,hrrp,out,kind,release,seed=42,quick=False,boot=1000,split="facility",skip_model=False):
    out=Path(out)
    if out.exists():raise FileExistsError(f"Use fresh run directory {out}")
    if kind not in {"synthetic_demo","cms_public_snapshot"}:raise ValueError("explicit data provenance required")
    if not str(release).strip():raise ValueError("declare release/version")
    dim,fact,audit=load_inputs(general,timely,hrrp)
    out.mkdir(parents=True,exist_ok=False)
    db=out/"warehouse.sqlite";create_warehouse(db,dim,fact)
    # BI queries read the same normalized warehouse used for the model.
    dim=read_facilities(db);fact=read_facts(db)
    kpis=summarize(dim,fact);compare=compare_ownership(dim,fact,seed,boot)
    kpis.to_csv(out/"kpis.csv",index=False);compare.to_csv(out/"ownership_comparison.csv",index=False)
    compare_ownership_stratified(dim,fact).to_csv(out/"ownership_by_hospital_type.csv",index=False)
    plot_quality(out,kpis)
    benchmark=None
    if not skip_model:
        benchmark,m,p,c,i,s=train_benchmark(dim,fact,split,seed,quick)
        m.to_csv(out/"model_metrics.csv",index=False);p.to_csv(out/"test_predictions.csv",index=False)
        c.to_csv(out/"subgroup_error.csv",index=False);i.to_csv(out/"validation_importance.csv",index=False)
        s.to_csv(out/"split_manifest.csv",index=False);plot_benchmark(out,m)
    report={"data_kind":kind,"declared_release":release,"source_urls":URLS if kind=="cms_public_snapshot" else {},
             "data_audit":audit,"measures":MEASURES,"benchmark":benchmark,"seed":seed,"quick":quick,
             "warnings":["Dataset files and release identifier are supplied by user; equal release provenance is not automatically verified.",
                "Registry availability is not denominator eligibility; missing or suppressed CMS values are never zero.",
                "All KPIs aggregate facility metrics without patient weights; means of medians are not pooled patient medians.",
                "HRRP ratios are condition-specific predicted/expected ratios, not raw readmission percentages.",
                "Government vs private association is not BI adoption or a causal contrast; reporting and case mix differ.",
                "For clinical decisions, hospital ratings, individual triage, staffing or policy allocation, this software is not validated."]}
    save_json(out/"report.json",report)
    save_json(out/"manifest.json",{"created_utc":datetime.now(timezone.utc).isoformat(),"data_kind":kind,
        "declared_release":release,"source_sha256":audit["source_hashes"],"seed":seed,"quick":quick,"boot":boot,
        "split_mode":split,"skip_model":skip_model,"python":platform.python_version(),"packages":{p:importlib.metadata.version(p)
          for p in ["numpy","pandas","scipy","scikit-learn","matplotlib"]},
        "outputs_sha256":{p.name:sha(p) for p in out.iterdir() if p.is_file()}})
    return report
