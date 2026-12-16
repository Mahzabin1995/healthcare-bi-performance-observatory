"""Local SQLite star schema; immutable, parameterized reads."""
from pathlib import Path
from contextlib import closing
import sqlite3
import pandas as pd
from .data import DIM_COLS,FACT_COLS,MEASURES

DDL="""
CREATE TABLE facility_dim(
 facility_id TEXT PRIMARY KEY, state TEXT NOT NULL, hospital_type TEXT NOT NULL,
 ownership_raw TEXT NOT NULL, ownership_group TEXT NOT NULL, emergency_services TEXT NOT NULL);
CREATE TABLE measure_dim(
 measure_id TEXT PRIMARY KEY, unit TEXT NOT NULL, label TEXT NOT NULL);
CREATE TABLE measure_fact(
 facility_id TEXT NOT NULL REFERENCES facility_dim(facility_id),
 measure_id TEXT NOT NULL REFERENCES measure_dim(measure_id),
 start_date TEXT NOT NULL, end_date TEXT NOT NULL, source TEXT NOT NULL,
 unit TEXT NOT NULL, value REAL, sample INTEGER, status TEXT NOT NULL CHECK(status IN ('observed','unavailable')),
 footnote TEXT NOT NULL, CHECK((status='observed' AND value IS NOT NULL) OR (status='unavailable' AND value IS NULL)),
 PRIMARY KEY(facility_id,measure_id,start_date,end_date));
CREATE INDEX fact_measure ON measure_fact(measure_id,status);
"""

def create_warehouse(path,dim,fact):
    path=Path(path)
    if path.exists():raise FileExistsError(path)
    with closing(sqlite3.connect(path)) as con:
        con.execute("PRAGMA foreign_keys=ON");con.executescript(DDL)
        def rows(frame,cols):
            return list(frame[cols].astype(object).where(frame[cols].notna(),None).itertuples(index=False,name=None))
        with con:
            con.executemany("INSERT INTO facility_dim VALUES (?,?,?,?,?,?)",rows(dim,DIM_COLS))
            con.executemany("INSERT INTO measure_dim VALUES (?,?,?)",[(k,m["unit"],m["label"]) for k,m in MEASURES.items()])
            con.executemany("INSERT INTO measure_fact VALUES (?,?,?,?,?,?,?,?,?,?)",rows(fact,FACT_COLS))

def connect_readonly(path):
    return sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True)

def read_facilities(path):
    with closing(connect_readonly(path)) as con:return pd.read_sql_query("SELECT * FROM facility_dim",con)

def read_facts(path,measure=None):
    if measure is not None and measure not in MEASURES:raise ValueError("Unknown measure")
    with closing(connect_readonly(path)) as con:
        if measure is None:return pd.read_sql_query("SELECT * FROM measure_fact",con)
        return pd.read_sql_query("SELECT * FROM measure_fact WHERE measure_id=?",con,params=(measure,))
