"""Optional approved aggregate adoption and payer-trend scaffolds.
These data are NOT present in the CMS input tables; never join as if they were.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from .data import sha
from .pipeline import save_json

OWN=["government","private_nonprofit","private_forprofit","other_or_unknown"]
PAYERS=["Medicare","Medicaid","Private","Self-pay"]

def demo_extras(seed=42):
    rng=np.random.default_rng(seed);ad=[];pay=[]
    for i in range(60):
        group=OWN[i%3];eligible=int(rng.integers(30,200))
        ad.append((f"DEMO-{i:03}",group,eligible,int(rng.integers(0,eligible+1)),
                   int(rng.integers(0,2)),int(rng.integers(5,35))))
    for quarter in pd.period_range("2016Q1","2020Q4",freq="Q-DEC"):
        for payer in PAYERS:
            n=int(rng.integers(150,1500));k=int(rng.binomial(n,.13))
            pay.append((str(quarter),payer,n,k))
    return (pd.DataFrame(ad,columns=["facility_code","ownership_group","eligible_staff","dashboard_users","ehr_bi_integrated","deployment_months"]),
            pd.DataFrame(pay,columns=["quarter","payer","eligible_discharges","readmissions_30d"]))

def count_valid(frame,col):
    v=pd.to_numeric(frame[col],errors="coerce")
    if not np.isfinite(v).all() or not (v.ge(0)&v.mod(1).eq(0)).all():raise ValueError(f"Invalid count: {col}")
    return v.astype(int)

def adoption_summary(df,min_facilities=5,min_staff=30):
    req={"facility_code","ownership_group","eligible_staff","dashboard_users","ehr_bi_integrated","deployment_months"}
    if not req<=set(df) or df.empty:raise ValueError("Missing/empty adoption inputs")
    if df.facility_code.isna().any() or df.facility_code.duplicated().any():raise ValueError("One anonymous facility row required")
    if not df.ownership_group.isin(OWN).all():raise ValueError("Unknown ownership category")
    df=df.copy()
    for c in ["eligible_staff","dashboard_users","ehr_bi_integrated","deployment_months"]:df[c]=count_valid(df,c)
    if (df.dashboard_users>df.eligible_staff).any() or not df.ehr_bi_integrated.isin([0,1]).all():
        raise ValueError("Invalid numerator or integration marker")
    rows=[]
    for group,g in df.groupby("ownership_group"):
        n=len(g);eligible=int(g.eligible_staff.sum());users=int(g.dashboard_users.sum())
        release=n>=min_facilities and eligible>=min_staff and eligible>0
        rows.append({"ownership_group":group,"facilities":n,
                     "eligible_staff":eligible if release else None,
                     "dashboard_users":users if release else None,
                     "dashboard_usage_rate":users/eligible if release else None,
                     "integrated_facility_rate":float(g.ehr_bi_integrated.mean()) if release else None,
                     "median_deployment_months":float(g.deployment_months.median()) if release else None,
                     "status":"reported" if release else "small_group_suppressed"})
    return pd.DataFrame(rows)

def payer_trends(df,min_discharges=30):
    req={"quarter","payer","eligible_discharges","readmissions_30d"}
    if not req<=set(df) or df.empty:raise ValueError("Missing payer inputs")
    if not df.payer.isin(PAYERS).all():raise ValueError("Unknown payer label")
    df=df.copy()
    if not df.quarter.astype(str).str.fullmatch(r"\d{4}Q[1-4]").all():raise ValueError("Quarter must be YYYYQ1..YYYYQ4")
    if df.duplicated(["quarter","payer"]).any():raise ValueError("One pre-aggregated row per quarter/payer required")
    for c in ["eligible_discharges","readmissions_30d"]:df[c]=count_valid(df,c)
    if (df.readmissions_30d>df.eligible_discharges).any():raise ValueError("Numerator exceeds denominator")
    valid=df.eligible_discharges.ge(min_discharges)&df.eligible_discharges.gt(0)
    df["rate_pct"]=np.where(valid,100*df.readmissions_30d/df.eligible_discharges.where(valid),np.nan)
    df["status"]=np.where(valid,"reported","small_group_suppressed")
    # Suppress the numerator and denominator as well; local output shows no small counts.
    for c in ["eligible_discharges","readmissions_30d"]:df[c]=df[c].where(valid)
    return df.sort_values(["quarter","payer"])

def run_extras(adoption,payer,out,kind):
    out=Path(out)
    if kind not in {"synthetic_demo","authorized_aggregate"}:raise ValueError("explicit provenance required")
    if out.exists():raise FileExistsError(out)
    a=adoption_summary(pd.read_csv(adoption));p=payer_trends(pd.read_csv(payer))
    out.mkdir(parents=True,exist_ok=False)
    a.to_csv(out/"adoption_summary.csv",index=False);p.to_csv(out/"payer_trends.csv",index=False)
    save_json(out/"extras_manifest.json",{"data_kind":kind,"adoption_sha256":sha(adoption),
                 "payer_sha256":sha(payer),"note":"Independent aggregate input only; no original paper data. No causal or fairness claims. Review disclosure risk before sharing."})
