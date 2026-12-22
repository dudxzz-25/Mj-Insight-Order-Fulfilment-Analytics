"""Measured SQLite SQL analogue: raw aggregation vs materialized daily aggregate.
Not Databricks, Spark, Power BI, DBUs or end-to-end report latency.
"""
import sqlite3, csv, time, json, platform, random, statistics, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from benchmark import summarize
N=1_000_000
c=sqlite3.connect(':memory:')
c.execute('CREATE TABLE sales(day INTEGER,store INTEGER,category INTEGER,qty INTEGER,net_cents INTEGER)')
t=time.perf_counter()
# Deterministic, additive, exact cents; distribution spans 365 days, 20 stores, 8 categories.
rng=random.Random(108)
for start in range(0,N,10000):
    rows=[]
    for i in range(start,min(N,start+10000)):
        day=rng.randrange(365);store=rng.randrange(20);category=rng.randrange(8);qty=rng.randrange(1,8);price=rng.randrange(100,25000)
        rows.append((day,store,category,qty,qty*price))
    c.executemany('INSERT INTO sales VALUES(?,?,?,?,?)',rows)
c.commit()
load_sec=time.perf_counter()-t
t=time.perf_counter()
c.execute('CREATE TABLE daily AS SELECT day,store,category,SUM(qty) qty,SUM(net_cents) net_cents FROM sales GROUP BY day,store,category')
c.execute('CREATE INDEX daily_day_store ON daily(day,store)')
build_sec=time.perf_counter()-t
# Equivalent queries; grouping aligns the aggregate's grain, not distinct counts or ratios.
def query(table):
    return f'SELECT store,category,SUM(qty),SUM(net_cents) FROM {table} WHERE day>=? AND day<? GROUP BY store,category ORDER BY store,category'
workloads={'14_day':(351,365),'90_day':(275,365),'365_day':(0,365)}
trials=[];checks=[];plans={}
for name,params in workloads.items():
    before,after=query('sales'),query('daily')
    plans[name]={k:[list(r) for r in c.execute('EXPLAIN QUERY PLAN '+q,params)] for k,q in [('raw',before),('aggregate',after)]}
    a=c.execute(before,params).fetchall();b=c.execute(after,params).fetchall()
    assert a==b
    for x,y in zip(a,b): checks.extend([(name,x[0],x[1],'qty',x[2],y[2],'PASS'),(name,x[0],x[1],'net_cents',x[3],y[3],'PASS')])
    for trial in range(20):
        # Alternate order to reduce timing-order bias; single connection, warm only.
        phases=[('before',before),('after',after)]
        if trial%2:phases.reverse()
        for phase,q in phases:
            start=time.perf_counter_ns();res=c.execute(q,params).fetchall();elapsed=(time.perf_counter_ns()-start)/1e6
            assert res==a
            trials.append(dict(workload=name,cache_state='warm',concurrency=1,trial=str(trial+1),phase=phase,elapsed_ms=elapsed))
with (HERE/'measurements.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=trials[0]);w.writeheader();w.writerows(trials)
with (HERE/'equivalence.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['workload','store','category','metric','raw','aggregate','status']);w.writerows(checks)
cols=['workload','cache_state','concurrency','matched_trials','raw_p50_ms','aggregate_p50_ms','raw_p95_ms','aggregate_p95_ms','p95_reduction_pct','sample_flag']
results=[dict(zip(cols,r)) for r in summarize(trials)]
with (HERE/'summary.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(results)
metadata={'engine':'SQLite '+sqlite3.sqlite_version,'python':platform.python_version(),'platform':platform.system()+' '+platform.machine(),'rows':N,'aggregate_rows':c.execute('SELECT COUNT(*) FROM daily').fetchone()[0],'load_seconds':load_sec,'aggregate_build_seconds':build_sec,'checks':len(checks),'failures':0,'timing_scope':'warm single-connection SQL fetch; excludes Power BI, Databricks, network, cold starts, and cloud costs','results':results,'query_plans':plans}
(HERE/'metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
print(json.dumps(metadata,indent=2))
