"""Measure-specific descriptive cohort summaries, not patient-level pooled rates."""
import numpy as np
import pandas as pd
from scipy import stats
from .data import MEASURES

def summarize(dim,fact):
    rows=[]
    # Ownership summary and geographic summary, explicitly not patient-weighted.
    for dimension in ["ownership_group","state","hospital_type"]:
        for category,facilities in dim.groupby(dimension):
            subset=fact[fact.facility_id.isin(facilities.facility_id)]
            for measure,meta in MEASURES.items():
                g=subset[subset.measure_id==measure];valid=g[g.status=="observed"]
                x=valid.value.to_numpy(dtype=float);size=len(facilities)
                rows.append({"dimension":dimension,"category":category,"measure_id":measure,
                    "unit":meta["unit"],"registry_facilities":size,"reported_rows":len(g),
                    "available":len(x),"unavailable":len(g)-len(x),
                    "not_in_measure_file":size-len(g),"availability_among_registry":len(x)/size,
                    "facility_mean":float(np.mean(x)) if len(x) else np.nan,
                    "facility_median":float(np.median(x)) if len(x) else np.nan,
                    "q25":float(np.quantile(x,.25)) if len(x) else np.nan,
                    "q75":float(np.quantile(x,.75)) if len(x) else np.nan,
                    "reporting_period_start":g.start_date.iloc[0] if len(g) else "",
                    "reporting_period_end":g.end_date.iloc[0] if len(g) else ""})
    return pd.DataFrame(rows)

def holm(p):
    p=np.asarray(p,dtype=float);order=np.argsort(p)
    a=np.minimum(1,np.maximum.accumulate((len(p)-np.arange(len(p)))*p[order]))
    out=np.empty_like(a);out[order]=a;return out

PRIVATE=["private_nonprofit","private_forprofit"]

def state_cluster_interval(g,rng,n_boot):
    """Percentile CI for gov-minus-private mean, resampling whole states (cluster bootstrap).
    Wider than the facility bootstrap when facilities within a state are correlated."""
    pieces=[]
    for _,s in g.groupby("state"):
        gov=s[s.ownership_group.eq("government")].value;pri=s[s.ownership_group.isin(PRIVATE)].value
        pieces.append((gov.sum(),len(gov),pri.sum(),len(pri)))
    t=np.asarray(pieces,dtype=float)
    idx=rng.integers(0,len(t),size=(n_boot,len(t)))
    gs,gn,ps,pn=(t[idx,k].sum(axis=1) for k in range(4))
    ok=(gn>0)&(pn>0)
    if ok.sum()<max(2,n_boot//2):return np.nan,np.nan
    diff=gs[ok]/gn[ok]-ps[ok]/pn[ok]
    lo,hi=np.quantile(diff,[.025,.975]);return float(lo),float(hi)

def compare_ownership(dim,fact,seed=42,n_boot=1000,min_group=10):
    """Government versus combined private nonprofit/for-profit, exploratory Welch and percentile CI."""
    if n_boot<1 or min_group<2:raise ValueError("invalid analysis configuration")
    rng=np.random.default_rng(seed)
    data=fact[fact.status=="observed"].merge(dim[["facility_id","ownership_group","state"]],on="facility_id",validate="many_to_one")
    rows=[]
    for measure,g in data.groupby("measure_id"):
        a=g[g.ownership_group.eq("government")].value.to_numpy(float)
        b=g[g.ownership_group.isin(["private_nonprofit","private_forprofit"])].value.to_numpy(float)
        r={"measure_id":measure,"unit":MEASURES[measure]["unit"],"government_n":len(a),"private_n":len(b),
           "government_mean":float(a.mean()) if len(a) else np.nan,"private_mean":float(b.mean()) if len(b) else np.nan,
           "difference_gov_minus_private":np.nan,"ci_low":np.nan,"ci_high":np.nan,"ci_low_state_cluster":np.nan,"ci_high_state_cluster":np.nan,
           "n_states":int(g.state.nunique()),"p_raw":np.nan,
           "note":"Unadjusted facility-level comparison; ownership is not BI adoption."}
        if min(len(a),len(b))>=min_group:
            r["difference_gov_minus_private"]=float(a.mean()-b.mean())
            bs=[rng.choice(a,len(a),replace=True).mean()-rng.choice(b,len(b),replace=True).mean() for _ in range(n_boot)]
            r["ci_low"],r["ci_high"]=map(float,np.quantile(bs,[.025,.975]))
            r["ci_low_state_cluster"],r["ci_high_state_cluster"]=state_cluster_interval(g,rng,n_boot)
            if np.var(a)>0 or np.var(b)>0:r["p_raw"]=float(stats.ttest_ind(a,b,equal_var=False).pvalue)
        else:r["note"]="Insufficient observed facilities; difference/interval/test not estimated."
        rows.append(r)
    out=pd.DataFrame(rows)
    if out.empty:return pd.DataFrame(columns=["measure_id","p_holm"])
    out["p_holm"]=np.nan
    valid=out.p_raw.notna()&np.isfinite(out.p_raw)
    if valid.any():out.loc[valid,"p_holm"]=holm(out.loc[valid,"p_raw"])
    return out

def welch_interval(a,b):
    va,vb=np.var(a,ddof=1)/len(a),np.var(b,ddof=1)/len(b)
    se=np.sqrt(va+vb)
    if se==0:return np.nan,np.nan,np.nan
    df=(va+vb)**2/(va**2/(len(a)-1)+vb**2/(len(b)-1))
    d=a.mean()-b.mean();t=stats.t.ppf(.975,df)
    return d-t*se,d+t*se,float(stats.ttest_ind(a,b,equal_var=False).pvalue)

def compare_ownership_stratified(dim,fact,stratum="hospital_type",min_group=10):
    """Government minus private within each hospital type, so ownership is not confounded with
    the mix of critical-access, acute-care and specialty hospitals. Welch CI, Holm across valid cells.
    Still unadjusted for state, size, case mix; still not an effect of BI."""
    data=fact[fact.status=="observed"].merge(dim[["facility_id","ownership_group",stratum]],on="facility_id",validate="many_to_one")
    rows=[]
    for (measure,level),g in data.groupby(["measure_id",stratum]):
        a=g[g.ownership_group.eq("government")].value.to_numpy(float)
        b=g[g.ownership_group.isin(PRIVATE)].value.to_numpy(float)
        r={"measure_id":measure,"unit":MEASURES[measure]["unit"],stratum:level,"government_n":len(a),"private_n":len(b),
           "difference_gov_minus_private":np.nan,"ci_low":np.nan,"ci_high":np.nan,"p_raw":np.nan,"note":""}
        if min(len(a),len(b))>=min_group:
            r["difference_gov_minus_private"]=float(a.mean()-b.mean())
            r["ci_low"],r["ci_high"],r["p_raw"]=welch_interval(a,b)
        else:r["note"]="Insufficient observed facilities in a group; not estimated."
        rows.append(r)
    out=pd.DataFrame(rows,columns=["measure_id","unit",stratum,"government_n","private_n","difference_gov_minus_private","ci_low","ci_high","p_raw","note"])
    out["p_holm"]=np.nan
    valid=out.p_raw.notna()&np.isfinite(out.p_raw)
    if valid.any():out.loc[valid,"p_holm"]=holm(out.loc[valid,"p_raw"])
    return out
