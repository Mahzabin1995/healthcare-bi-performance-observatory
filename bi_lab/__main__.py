import argparse
from pathlib import Path
from .data import make_demo
from .pipeline import run

def main():
    p=argparse.ArgumentParser(description="Healthcare clinical/operational BI research companion")
    sub=p.add_subparsers(dest="cmd",required=True)
    d=sub.add_parser("demo");d.add_argument("--out",type=Path,required=True);d.add_argument("--facilities",type=int,default=300);d.add_argument("--seed",type=int,default=42)
    r=sub.add_parser("run");r.add_argument("--general",type=Path,required=True);r.add_argument("--timely",type=Path,required=True);r.add_argument("--hrrp",type=Path,required=True)
    r.add_argument("--out",type=Path,required=True);r.add_argument("--kind",choices=["synthetic_demo","cms_public_snapshot"],required=True)
    r.add_argument("--release",required=True);r.add_argument("--seed",type=int,default=42);r.add_argument("--boot",type=int,default=1000)
    r.add_argument("--split",choices=["facility","state"],default="facility");r.add_argument("--quick",action="store_true");r.add_argument("--skip-model",action="store_true")
    e=sub.add_parser("extras");e.add_argument("--adoption",type=Path,required=True);e.add_argument("--payer",type=Path,required=True)
    e.add_argument("--out",type=Path,required=True);e.add_argument("--kind",choices=["synthetic_demo","authorized_aggregate"],required=True)
    f=sub.add_parser("fetch",help="download the three CMS files with a provenance record");f.add_argument("--out",type=Path,required=True)
    rn=sub.add_parser("render",help="write run results as Markdown");rn.add_argument("--run",type=Path,action="append",required=True);rn.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if a.cmd=="demo":
        tables=make_demo(a.facilities,a.seed);a.out.mkdir(parents=True,exist_ok=False)
        for table,name in zip(tables,["general.csv","timely.csv","hrrp.csv"],strict=True):table.to_csv(a.out/name,index=False)
        from .extensions import demo_extras
        adoption,payer=demo_extras(a.seed)
        adoption.to_csv(a.out/"adoption.csv",index=False);payer.to_csv(a.out/"payer.csv",index=False)
        print("Generated fictional CMS-shaped and complementary aggregate fixtures; not CMS or publication data.")
    elif a.cmd=="run":
        report=run(a.general,a.timely,a.hrrp,a.out,a.kind,a.release,a.seed,a.quick,a.boot,a.split,a.skip_model)
        print(f"Completed {report['data_kind']} warehouse and evidence run: {a.out}")

    elif a.cmd=="render":
        from .results_md import render
        a.out.write_text(render(a.run),encoding="utf-8");print("Wrote",a.out)
    elif a.cmd=="fetch":
        from .acquire import fetch_release
        m=fetch_release(a.out)
        print("Fetched",", ".join(f"{k}: {v['rows']} rows" for k,v in m["datasets"].items()),"->",a.out)
    else:
        from .extensions import run_extras
        run_extras(a.adoption,a.payer,a.out,a.kind)
        print(f"Completed independent aggregate analysis: {a.out}")
if __name__=="__main__":main()
