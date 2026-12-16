"""CMS-shaped facility facts and independent artificial test fixtures."""
import hashlib
import numpy as np
import pandas as pd

URLS={
 "general":"https://data.cms.gov/provider-data/dataset/xubh-q36u",
 "timely":"https://data.cms.gov/provider-data/dataset/yv7e-xc69",
 "hrrp":"https://data.cms.gov/provider-data/dataset/9n3s-kdb3"}
MEASURES={
 "OP-18b":{"unit":"minutes","label":"Median ED arrival-to-departure, specified discharged population","max":None},
 "OP-22":{"unit":"percent","label":"Left ED without being seen","max":100},
 **{f"READM-30-{m}-HRRP":{"unit":"ratio","label":f"{m} excess readmission ratio","max":None}
    for m in ["AMI","HF","PN","COPD","CABG","HIP-KNEE"]}}
G_MAP={"Facility ID":"facility_id","State":"state","Hospital Type":"hospital_type",
       "Hospital Ownership":"ownership_raw","Emergency Services":"emergency_services"}
T_MAP={"Facility ID":"facility_id","Measure ID":"measure_id","Score":"raw_value","Sample":"raw_sample",
       "Footnote":"footnote","Start Date":"start_date","End Date":"end_date"}
H_MAP={"Facility ID":"facility_id","Measure Name":"measure_id","Excess Readmission Ratio":"raw_value",
       "Number of Discharges":"raw_sample","Footnote":"footnote","Start Date":"start_date","End Date":"end_date"}
FACT_COLS=["facility_id","measure_id","start_date","end_date","source","unit","value","sample",
           "status","footnote"]
DIM_COLS=["facility_id","state","hospital_type","ownership_raw","ownership_group","emergency_services"]

def sha(path):
    """Streamed SHA-256 (portable: hashlib.file_digest needs Python 3.11+)."""
    digest=hashlib.sha256()
    with open(path,"rb") as f:
        for block in iter(lambda:f.read(1<<20),b""):digest.update(block)
    return digest.hexdigest()

def ownership_group(value):
    s=str(value).strip().lower()
    if s.startswith("government"):return "government"
    if s.startswith("voluntary non-profit"):return "private_nonprofit"
    if s=="proprietary" or s.startswith("proprietary -"):return "private_forprofit"
    return "other_or_unknown"

def read_csv(path,mapping):
    raw=pd.read_csv(path,dtype=str,keep_default_na=False,usecols=lambda c:c in mapping)
    if not set(mapping)<=set(raw):raise ValueError(f"Missing required columns: {sorted(set(mapping)-set(raw))}")
    raw=raw.rename(columns=mapping)
    for col in raw:raw[col]=raw[col].str.strip()
    # The live CMS Timely file publishes OP_18b / OP_22; this code stores OP-18b / OP-22.
    if "measure_id" in raw:raw["measure_id"]=raw["measure_id"].str.replace("_","-",regex=False)
    if not raw.facility_id.str.fullmatch(r"[0-9A-Z]{6}").all():
        raise ValueError("Facility ID must be six-character text; preserve original leading zeros")
    return raw

def clean_facts(raw,source):
    ids=[k for k in MEASURES if k.startswith("OP-")== (source=="timely")]
    before=len(raw);df=raw[raw.measure_id.isin(ids)].copy()
    selected=len(df);df=df.drop_duplicates()
    dup=selected-len(df)
    if df.empty:raise ValueError(f"No selected measures in {source}")
    for c in ("start_date","end_date"):
        dt=pd.to_datetime(df[c],errors="coerce",format="mixed")
        if dt.isna().any():raise ValueError(f"Invalid {source} reporting dates")
        df[c]=dt.dt.strftime("%Y-%m-%d")
    if (df.start_date>df.end_date).any():raise ValueError("Invalid date interval")
    # Refuse mixed reporting windows for the same measure; user must prefilter
    # to a single explicitly documented snapshot, rather than selecting favorable rows.
    periods=df[["measure_id","start_date","end_date"]].drop_duplicates()
    if periods.measure_id.duplicated().any():raise ValueError("Multiple windows for a measure: choose one documented window")
    if df.duplicated(["facility_id","measure_id","start_date","end_date"]).any():
        raise ValueError("Conflicting duplicate facility/measure/window records")
    v=pd.to_numeric(df.raw_value,errors="coerce").replace([np.inf,-np.inf],np.nan)
    valid=v.ge(0)
    for k,meta in MEASURES.items():
        if meta["max"] is not None:valid &= (df.measure_id.ne(k) | v.le(meta["max"]))
    s=pd.to_numeric(df.raw_sample,errors="coerce").replace([np.inf,-np.inf],np.nan)
    df["sample"]=s.where(s.ge(0)&s.mod(1).eq(0))
    df["value"]=v.where(valid);df["status"]=np.where(valid,"observed","unavailable")
    df["unit"]=df.measure_id.map({k:m["unit"] for k,m in MEASURES.items()})
    df["source"]=source
    return df[FACT_COLS],{"input_rows":before,"selected_rows":selected,"exact_duplicates_removed":dup,
        "periods":periods.to_dict("records"),"numeric_footnote_rows":int((valid&df.footnote.ne("")).sum())}

def load_inputs(general,timely,hrrp):
    g=read_csv(general,G_MAP);before=len(g);g=g.drop_duplicates()
    if g.facility_id.duplicated().any():raise ValueError("Conflicting facility metadata for ID")
    for c in ["state","hospital_type","ownership_raw","emergency_services"]:g[c]=g[c].replace("","Unknown")
    g["ownership_group"]=g.ownership_raw.map(ownership_group)
    g=g[DIM_COLS].sort_values("facility_id").reset_index(drop=True)
    t,ta=clean_facts(read_csv(timely,T_MAP),"timely");h,ha=clean_facts(read_csv(hrrp,H_MAP),"hrrp")
    allfacts=pd.concat([t,h],ignore_index=True)
    missing=~allfacts.facility_id.isin(g.facility_id)
    fact=allfacts[~missing].sort_values(["measure_id","facility_id"]).reset_index(drop=True)
    if fact.empty:raise ValueError("No facts match registry")
    audit={"registry_input_rows":before,"registry_facilities":len(g),
           "registry_exact_duplicates_removed":before-len(g),"timely":ta,"hrrp":ha,
           "unmatched_fact_rows_excluded":int(missing.sum()),"matched_fact_rows":len(fact),
           "unavailable_facts":int(fact.status.eq("unavailable").sum()),
           "missing_sample_counts":int(fact["sample"].isna().sum()),
           "source_hashes":{"general":sha(general),"timely":sha(timely),"hrrp":sha(hrrp)}}
    return g,fact,audit

def make_demo(n=300,seed=42):
    """CMS-shaped fictional release: NOT CMS data or original paper observations."""
    if n<50 or n>999999:raise ValueError("fixture size must be 50..999999")
    rng=np.random.default_rng(seed);ids=[f"{i:06d}" for i in range(1,n+1)]
    states=rng.choice(["AA","BB","CC","DD","EE","FF","GG","HH"],n)
    owner=rng.choice(["Government - Local","Voluntary non-profit - Private","Proprietary","Physician"],n,p=[.25,.45,.25,.05])
    kind=rng.choice(["Acute Care Hospitals","Critical Access Hospitals"],n,p=[.8,.2])
    g=pd.DataFrame({"Facility ID":ids,"State":states,"Hospital Type":kind,"Hospital Ownership":owner,"Emergency Services":"Yes"})
    timely=[];hrrp=[]
    for i,id in enumerate(ids):
        loc=90+15*(kind[i]=="Acute Care Hospitals")+10*(owner[i]=="Proprietary")+rng.normal(0,18)
        for measure,score in [("OP-18b",max(30,loc)),("OP-22",max(0,rng.normal(2,.6)))]:
            timely.append((id,measure,round(score,2),int(rng.integers(100,1500)),"","01/01/2024","12/31/2024"))
        for m in ["AMI","HF","PN","COPD","CABG","HIP-KNEE"]:
            ratio=max(.3,rng.normal(1,.08))
            hrrp.append((id,f"READM-30-{m}-HRRP",round(ratio,4),int(rng.integers(30,500)),"","07/01/2021","06/30/2024"))
    return (g,pd.DataFrame(timely,columns=list(T_MAP)),pd.DataFrame(hrrp,columns=list(H_MAP)))
