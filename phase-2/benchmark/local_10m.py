"""10M-row local SQL analogue. NOT Databricks or cloud cost evidence."""
import sqlite3,time,json,platform,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent
c=sqlite3.connect(':memory:')
t=time.perf_counter()
# A deterministic cross join of digits creates exactly 10 million rows.
c.execute('CREATE TABLE digits(d INTEGER PRIMARY KEY)')
c.executemany('INSERT INTO digits VALUES (?)',[(i,) for i in range(10)])
c.execute("""CREATE TABLE sales AS WITH ids AS (
 SELECT a.d+10*b.d+100*c.d+1000*d.d+10000*e.d+100000*f.d+1000000*g.d AS id
 FROM digits a CROSS JOIN digits b CROSS JOIN digits c CROSS JOIN digits d CROSS JOIN digits e CROSS JOIN digits f CROSS JOIN digits g)
 SELECT id%365 AS day,((id*31+id/365)%20) AS store,((id*13+id/7300)%8) AS category,
 1+id%7 AS qty,(1+id%7)*(100+(id*97)%24900) AS net_cents FROM ids""")
load=time.perf_counter()-t
t=time.perf_counter()
c.execute('CREATE TABLE daily AS SELECT day,store,category,SUM(qty) qty,SUM(net_cents) net_cents FROM sales GROUP BY day,store,category')
c.execute('CREATE INDEX idx_daily ON daily(day,store)')
build=time.perf_counter()-t
n=c.execute('SELECT COUNT(*) FROM sales').fetchone()[0];assert n==10_000_000
ag=c.execute('SELECT COUNT(*) FROM daily').fetchone()[0]
results=[];checks=0;plans={}
for label,lo in [('14_day',351),('90_day',275),('365_day',0)]:
 q=lambda tab:f'SELECT store,category,SUM(qty),SUM(net_cents) FROM {tab} WHERE day>=? AND day<365 GROUP BY store,category ORDER BY store,category'
 reference=c.execute(q('sales'),(lo,)).fetchall();assert reference==c.execute(q('daily'),(lo,)).fetchall()
 checks+=len(reference)*2
 plans[label]={tab:c.execute('EXPLAIN QUERY PLAN '+q(tab),(lo,)).fetchall() for tab in ['sales','daily']}
 for trial in range(3):
    for tab in (['sales','daily'] if trial%2==0 else ['daily','sales']):
        t=time.perf_counter();actual=c.execute(q(tab),(lo,)).fetchall();elapsed=(time.perf_counter()-t)*1000
        assert actual==reference
        results.append(dict(workload=label,trial=trial+1,phase=tab,elapsed_ms=elapsed))
print(json.dumps(dict(engine='SQLite '+sqlite3.sqlite_version,platform=platform.platform(),rows=n,aggregate_rows=ag,load_seconds=load,build_seconds=build,equivalence_checks=checks,failures=0,trials=results,plans=plans,scope='Local SQL only; no native Databricks evidence or cloud costs'),indent=2))
