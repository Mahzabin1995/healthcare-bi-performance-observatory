"""Download the three CMS Provider Data Catalog files with a provenance record.

Network access happens only when `fetch_release` is called. Hosts are allow-listed and
file size is capped. Raw files go under a caller-chosen directory that Git ignores.
"""
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen
import csv
import json
from .data import sha,URLS

HOST="data.cms.gov"
IDS={"general":"xubh-q36u","timely":"yv7e-xc69","hrrp":"9n3s-kdb3"}
META_URL="https://"+HOST+"/provider-data/api/1/metastore/schemas/dataset/items/{id}"
MAX_BYTES=400*1024*1024

def checked_url(url):
    parts=urlparse(url)
    if parts.scheme!="https" or parts.hostname!=HOST:raise ValueError(f"Only https://{HOST} is allowed: {url}")
    return url

def describe_csv(path):
    with open(path,newline="",encoding="utf-8-sig") as f:
        reader=csv.reader(f);columns=next(reader);rows=sum(1 for _ in reader)
    return {"rows":rows,"columns":columns,"sha256":sha(path),"bytes":Path(path).stat().st_size}

def _read(url,max_bytes):
    with urlopen(checked_url(url),timeout=300) as r:  # nosec B310 - https and host allow-listed by checked_url
        data=r.read(max_bytes+1)
    if len(data)>max_bytes:raise ValueError(f"Download exceeds {max_bytes} bytes: {url}")
    return data

def fetch_release(out,ids=None,max_bytes=MAX_BYTES):
    """Fetch each dataset, then write provenance.json beside the CSVs."""
    out=Path(out)
    if out.exists():raise FileExistsError(f"Use a fresh directory: {out}")
    ids=ids or IDS;out.mkdir(parents=True)
    datasets={}
    for name,dataset_id in ids.items():
        meta=json.loads(_read(META_URL.format(id=dataset_id),max_bytes))
        url=meta["distribution"][0]["downloadURL"]
        target=out/f"{name}.csv";target.write_bytes(_read(url,max_bytes))
        datasets[name]={"dataset_id":dataset_id,"title":meta.get("title"),"portal_page":URLS.get(name),
            "download_url":url,"portal_released":meta.get("released"),"portal_modified":meta.get("modified"),
            **describe_csv(target)}
    manifest={"retrieved_utc":datetime.now(timezone.utc).isoformat(),"datasets":datasets,
              "note":"Release identity is the portal's own released/modified fields; same-release is not independently verified."}
    (out/"provenance.json").write_text(json.dumps(manifest,indent=2)+"\n")
    return manifest
