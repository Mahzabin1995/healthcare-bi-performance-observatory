"""Cross-sectional facility benchmark, not prospective or patient prediction."""
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split,GroupShuffleSplit
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import make_pipeline
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor,HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error,mean_squared_error,r2_score
from sklearn.inspection import permutation_importance

FEATURES=["state","ownership_group","hospital_type","emergency_services"]
TARGET="OP-18b"

def feature_matrix(dim,fact):
    y=fact[(fact.measure_id==TARGET)&(fact.status=="observed")][["facility_id","value"]]
    data=dim[["facility_id"]+FEATURES].merge(y,on="facility_id",how="inner",validate="one_to_one")
    if data.facility_id.duplicated().any():raise ValueError("One target per facility required")
    return data.rename(columns={"value":"target"}).sort_values("facility_id").reset_index(drop=True)

def split_rows(data,mode,seed):
    if len(data)<30:raise ValueError("need at least 30 observed facilities")
    if mode=="facility":
        tr,tmp=train_test_split(data,test_size=.4,random_state=seed)
        va,te=train_test_split(tmp,test_size=.5,random_state=seed)
    elif mode=="state":
        if data.state.nunique()<5:raise ValueError("need five states for geographically disjoint split")
        a,b=next(GroupShuffleSplit(n_splits=1,test_size=.4,random_state=seed).split(data,groups=data.state))
        tr,tmp=data.iloc[a],data.iloc[b]
        i,j=next(GroupShuffleSplit(n_splits=1,test_size=.5,random_state=seed).split(tmp,groups=tmp.state))
        va,te=tmp.iloc[i],tmp.iloc[j]
    else:raise ValueError("unknown split mode")
    if min(len(tr),len(va),len(te))<2:raise ValueError("insufficient partition")
    return tr.copy(),va.copy(),te.copy()

def score(y,p):
    y=np.asarray(y);p=np.asarray(p)
    return {"mae_minutes":float(mean_absolute_error(y,p)),
        "rmse_minutes":float(np.sqrt(mean_squared_error(y,p))),
        "r2":float(r2_score(y,p)) if len(y)>1 and np.var(y)>0 else None}

def models(seed,quick):
    values={"median":DummyRegressor(strategy="median"),"ridge":Ridge(alpha=10),
            "rf":RandomForestRegressor(n_estimators=30 if quick else 300,min_samples_leaf=5,n_jobs=1,random_state=seed),
            "hist_gb":HistGradientBoostingRegressor(max_iter=25 if quick else 150,max_leaf_nodes=15,
              l2_regularization=2,random_state=seed)}
    return {k:make_pipeline(ColumnTransformer([("categoricals",OneHotEncoder(handle_unknown="ignore",sparse_output=False),FEATURES)]),v)
             for k,v in values.items()}

def paired_vs_median(y,selected,baseline,champion,seed,n_boot):
    """Facility-bootstrap CI for mean(|err_selected| - |err_median|) on the test partition.
    Negative means the selected model beats the median baseline. Ignores state clustering."""
    if champion=="median":
        return {"mean_mae_difference":None,"ci_low":None,"ci_high":None,"bootstrap":0,
                "note":"Median baseline was selected; no model beat it on validation."}
    d=np.abs(y-selected)-np.abs(y-baseline)
    rng=np.random.default_rng(seed)
    means=d[rng.integers(0,len(d),size=(n_boot,len(d)))].mean(axis=1)
    lo,hi=np.quantile(means,[.025,.975])
    return {"mean_mae_difference":float(d.mean()),"ci_low":float(lo),"ci_high":float(hi),"bootstrap":n_boot,
            "note":"Negative = selected model has lower held-out MAE than the median baseline. Facility bootstrap; geographic clustering ignored."}

def train_benchmark(dim,fact,mode="facility",seed=42,quick=False):
    df=feature_matrix(dim,fact);tr,va,te=split_rows(df,mode,seed)
    estimators=models(seed,quick);validation={};test={};pred={}
    # All models are fit on train only. Selection is frozen before test scoring.
    for name,est in estimators.items():
        est.fit(tr[FEATURES],tr.target)
        validation[name]=score(va.target,np.maximum(est.predict(va[FEATURES]),0))
    champ=min(validation,key=lambda k:validation[k]["mae_minutes"])
    for name,est in estimators.items():
        pred[name]=np.maximum(est.predict(te[FEATURES]),0)
        test[name]=score(te.target,pred[name])
    output=te[["facility_id","state","ownership_group","target"]].copy()
    for name,p in pred.items():output[name]=p
    output["selected_prediction"]=pred[champ]
    output["absolute_error"]=abs(output.target-output.selected_prediction)
    paired=paired_vs_median(te.target.to_numpy(float),pred[champ],pred["median"],champ,seed,500 if quick else 2000)
    cohort=output.groupby("ownership_group").absolute_error.agg(["size","mean"]).reset_index()
    cohort=cohort.rename(columns={"size":"facilities","mean":"mae_minutes"})
    # Diagnostic only: permutation features on validation; no causal interpretation.
    perm=permutation_importance(estimators[champ],va[FEATURES],va.target,
             scoring="neg_mean_absolute_error",n_repeats=3 if quick else 10,n_jobs=1,random_state=seed)
    importance=pd.DataFrame({"feature":FEATURES,"mean_mae_increase":perm.importances_mean,
                             "std":perm.importances_std}).sort_values("mean_mae_increase",ascending=False)
    counts={name:{"facilities":len(x),"states":int(x.state.nunique())} for name,x in [("train",tr),("validation",va),("test",te)]}
    manifest=pd.concat([x[["facility_id","state"]].assign(partition=name) for name,x in [("train",tr),("validation",va),("test",te)]])
    metadata={"task":"Cross-sectional OP-18b facility median estimation; not future or patient-level prediction",
              "observed_target_facilities":len(df),"split_mode":mode,"split":counts,"features":FEATURES,
              "selected_model":champ,"selection_rule":"Minimum validation MAE","validation_metrics":validation,
              "test_metrics":test,"selected_vs_median":paired,"unseen_test_states":sorted(set(te.state)-set(tr.state)),
              "warning":"Structural metadata and target are from a declared snapshot, with possible temporal mismatch. No causal adjustment or operational recommendation."}
    m=pd.DataFrame([{"model":n,"split":s,**v} for s,t in [("validation",validation),("test",test)] for n,v in t.items()])
    return metadata,m,output,cohort,importance,manifest
