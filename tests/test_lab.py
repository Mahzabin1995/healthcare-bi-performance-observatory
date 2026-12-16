import unittest,tempfile,json,sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
from bi_lab.data import make_demo,load_inputs,ownership_group,MEASURES
from bi_lab.warehouse import create_warehouse,read_facts,read_facilities
from bi_lab.metrics import summarize,compare_ownership
from bi_lab.model import split_rows,feature_matrix,train_benchmark
from bi_lab.pipeline import run
from bi_lab.extensions import demo_extras,adoption_summary,payer_trends,run_extras

class DataTests(unittest.TestCase):
    def test_classification(self):
        self.assertEqual(ownership_group("Government - Local"),"government")
        self.assertEqual(ownership_group("Voluntary non-profit - Private"),"private_nonprofit")
        self.assertEqual(ownership_group("Proprietary"),"private_forprofit")
        self.assertEqual(ownership_group("Physician"),"other_or_unknown")
    def test_demo_deterministic(self):
        a=make_demo(100,7);b=make_demo(100,7)
        for x,y in zip(a,b):pd.testing.assert_frame_equal(x,y)
    def test_data_validation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);g,t,h=make_demo(100,7);t["Score"]=t.Score.astype(object);t.loc[0,"Score"]="Not Available"
            g.to_csv(root/"g.csv",index=False);t.to_csv(root/"t.csv",index=False);h.to_csv(root/"h.csv",index=False)
            dim,fact,audit=load_inputs(root/"g.csv",root/"t.csv",root/"h.csv")
            self.assertEqual(len(dim),100)
            self.assertTrue(dim.facility_id.str.len().eq(6).all())
            self.assertTrue(fact.loc[fact.status=="unavailable","value"].isna().all())
            self.assertGreaterEqual(audit["unavailable_facts"],1)
            self.assertEqual(len(fact),800)
            pd.concat([t,t.iloc[[0]].assign(Score=5)]).to_csv(root/"t.csv",index=False)
            with self.assertRaises(ValueError):load_inputs(root/"g.csv",root/"t.csv",root/"h.csv")
    def test_multiple_period_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);g,t,h=make_demo(100,7)
            t.loc[0,"Start Date"]="01/01/2020"
            for a,b in [(g,"g"),(t,"t"),(h,"h")]:a.to_csv(root/(b+".csv"),index=False)
            with self.assertRaises(ValueError):load_inputs(root/"g.csv",root/"t.csv",root/"h.csv")

class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.root=Path(self.temp.name)
        for a,b in zip(make_demo(120,17),["g","t","h"]):a.to_csv(self.root/(b+".csv"),index=False)
        self.dim,self.fact,self.audit=load_inputs(self.root/"g.csv",self.root/"t.csv",self.root/"h.csv")
    def tearDown(self):self.temp.cleanup()
    def test_warehouse(self):
        path=self.root/"warehouse.sqlite"
        create_warehouse(path,self.dim,self.fact)
        self.assertEqual(len(read_facilities(path)),120)
        self.assertEqual(len(read_facts(path)),960)
        self.assertEqual(len(read_facts(path,"OP-18b")),120)
        with self.assertRaises(ValueError):read_facts(path,"' OR 1=1 --")
    def test_bi_metrics(self):
        k=summarize(self.dim,self.fact)
        self.assertTrue((k["available"]<=k["reported_rows"]).all())
        self.assertTrue((k["reported_rows"]<=k["registry_facilities"]).all())
        self.assertEqual(set(k.measure_id),set(MEASURES))
        c=compare_ownership(self.dim,self.fact,seed=7,n_boot=20)
        self.assertTrue(set(c.measure_id)<=set(MEASURES))
        self.assertTrue(c.p_holm.dropna().between(0,1).all())
    def test_features_and_split(self):
        frame=feature_matrix(self.dim,self.fact)
        self.assertNotIn("target",frame[["state","ownership_group","hospital_type","emergency_services"]])
        self.assertFalse(any(c.startswith("READM") for c in frame))
        for mode in ["facility","state"]:
            tr,va,te=split_rows(frame,mode,42)
            self.assertFalse(set(tr.facility_id)&set(te.facility_id))
            self.assertFalse(set(va.facility_id)&set(te.facility_id))
            if mode=="state":
                self.assertFalse(set(tr.state)&set(te.state))
                self.assertFalse(set(va.state)&set(te.state))
    def test_full_run(self):
        out=self.root/"run"
        r=run(self.root/"g.csv",self.root/"t.csv",self.root/"h.csv",out,"synthetic_demo","DEMO-ONLY",quick=True,boot=20)
        self.assertEqual(r["data_kind"],"synthetic_demo")
        self.assertIn(r["benchmark"]["selected_model"],["median","ridge","rf","hist_gb"])
        for f in ["warehouse.sqlite","kpis.csv","ownership_comparison.csv","model_metrics.csv",
                  "test_predictions.csv","report.json","manifest.json","benchmark.png","quality.png"]:
            self.assertTrue((out/f).is_file(),f)
        with self.assertRaises(FileExistsError):run(self.root/"g.csv",self.root/"t.csv",self.root/"h.csv",out,"synthetic_demo","DEMO-ONLY",quick=True,boot=20)
        self.assertEqual(json.loads((out/"report.json").read_text())["data_kind"],"synthetic_demo")
class ExtrasTests(unittest.TestCase):
    def test_suppression_and_ratios(self):
        adoption,payer=demo_extras(7)
        a=adoption_summary(adoption)
        self.assertTrue(a.dashboard_usage_rate.between(0,1).all())
        payer.loc[0,["eligible_discharges","readmissions_30d"]]=[4,1]
        p=payer_trends(payer)
        self.assertTrue(p.loc[p.status=="small_group_suppressed","rate_pct"].isna().all())
        self.assertTrue(p.loc[p.status=="small_group_suppressed","readmissions_30d"].isna().all())
        payer.loc[0,"readmissions_30d"]=5
        with self.assertRaises(ValueError):payer_trends(payer)
    def test_extras_workflow(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a,p=demo_extras(7)
            a.to_csv(root/"a.csv",index=False);p.to_csv(root/"p.csv",index=False)
            run_extras(root/"a.csv",root/"p.csv",root/"out","synthetic_demo")
            self.assertEqual(len(pd.read_csv(root/"out"/"payer_trends.csv")),80)
            self.assertEqual(json.loads((root/"out"/"extras_manifest.json").read_text())["data_kind"],"synthetic_demo")
if __name__=="__main__":unittest.main()
