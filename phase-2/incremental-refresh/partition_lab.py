"""Execute local SQL half-open window and closed partition correction tests.
This is not proof of Power Query folding or Power BI Service partition processing.
"""
import argparse,csv,datetime,json,sqlite3
from decimal import Decimal
from pathlib import Path
HERE=Path(__file__).resolve().parent
def month(y,m):return f'{y:04d}-{m:02d}-01 00:00:00'
def following(y,m):return month(y+int(m==12),1 if m==12 else m+1)
def run(clean):
    db=sqlite3.connect(':memory:')
    db.executescript('CREATE TABLE sales(id INTEGER PRIMARY KEY, dt TEXT NOT NULL, qty INTEGER NOT NULL, price TEXT NOT NULL, discount TEXT NOT NULL);CREATE INDEX idx_sales_dt ON sales(dt);')
    with clean.open(newline='') as f:
        db.executemany('INSERT INTO sales VALUES(?,?,?,?,?)',[(int(r['VendaID']),r['Data'],int(r['Quantidade']),r['PrecoUnitario'],r['Desconto']) for r in csv.DictReader(f)])
    query='SELECT id,dt,qty,price,discount FROM sales WHERE dt>=? AND dt<? ORDER BY dt,id'
    sql_trace=[];db.set_trace_callback(sql_trace.append)
    windows=[(month(y,m),following(y,m)) for y in (2024,2025) for m in range(1,13)]
    cache={a:db.execute(query,(a,b)).fetchall() for a,b in windows}
    results=[]
    def check(name,condition,detail):
        results.append({'name':name,'status':'PASS' if condition else 'FAIL','detail':detail});assert condition,name
    def model():return sorted((r for rows in cache.values() for r in rows))
    def source():return db.execute('SELECT * FROM sales ORDER BY id').fetchall()
    def rev(rows):return sum((Decimal(r[2])*Decimal(r[3])*(1-Decimal(r[4])) for r in rows),Decimal(0))
    plan=db.execute('EXPLAIN QUERY PLAN '+query,windows[0]).fetchall()
    check('source range predicate uses index',any('idx_sales_dt' in str(r) and 'SEARCH' in str(r) for r in plan),plan)
    check('24 partitions reconstruct exact source',model()==source(),len(model()))
    check('distinct sale ID',len(set(x[0] for x in model()))==15485,len(model()))
    check('retail full revenue baseline',rev(model())==Decimal('23222565.9430'),str(rev(model())))
    traces=[q for q in sql_trace if 'WHERE dt>=' in q]
    check('database trace includes both window predicates',len(traces)==24 and all('AND dt<' in q for q in traces),len(traces))
    # Dedicated synthetic boundary rows are inserted then removed before mutation test.
    ids=(9999991,9999992); boundary='2025-10-01 00:00:00'
    db.executemany('INSERT INTO sales VALUES(?,?,?,?,?)',[(ids[0],'2025-09-30 23:59:59',1,'1','0'),(ids[1],boundary,1,'1','0')])
    sep=db.execute(query,(month(2025,9),boundary)).fetchall();octo=db.execute(query,(boundary,month(2025,11))).fetchall()
    a={r[0] for r in sep};b={r[0] for r in octo}
    check('half-open boundary row appears only in next partition',ids[0] in a and ids[1] in b and ids[1] not in a and not(a&b),sorted(a&b))
    db.executemany('DELETE FROM sales WHERE id=?',[(x,) for x in ids])
    recent=windows[-3:]
    def refresh(ws):
        for a,b in ws:cache[a]=db.execute(query,(a,b)).fetchall()
    oldwin=windows[1]; old=cache[oldwin[0]][0];newwin=windows[-1];active=cache[newwin[0]][0]
    db.execute('UPDATE sales SET qty=qty+1 WHERE id=?',(old[0],));db.execute('UPDATE sales SET qty=qty+2 WHERE id=?',(active[0],))
    refresh(recent)
    got={r[0]:r for r in model()};expected={r[0]:r for r in source()}
    check('active correction refreshed',got[active[0]]==expected[active[0]],active[0])
    check('closed partition correction remains stale',got[old[0]]!=expected[old[0]],old[0])
    refresh([oldwin]);check('targeted closed partition rebuild repairs full model',model()==source(),str(rev(model())))
    # Hard delete and late insert in a different historical partition.
    third=windows[2]; deleted=cache[third[0]][0]; late=9999993
    db.execute('DELETE FROM sales WHERE id=?',(deleted[0],))
    db.execute('INSERT INTO sales VALUES (?,?,?,?,?)',(late,third[0],2,'10','0'))
    refresh(recent); got={r[0] for r in model()}
    check('historical hard delete and late insert stay stale',deleted[0] in got and late not in got,[deleted[0],late])
    refresh([third]);check('historical delete/insert repaired',model()==source(),len(model()))
    # Move a record across dates: repair both original and destination partitions.
    moved=cache[oldwin[0]][1];db.execute('UPDATE sales SET dt=? WHERE id=?',(newwin[0],moved[0]))
    refresh(recent);check('date movement can produce duplicate when old partition stale',sum(r[0]==moved[0] for r in model())==2,moved[0])
    refresh([oldwin,newwin]);check('both date partitions repaired',model()==source(),len(model()))
    report={'scope':'Executed SQLite source predicates and simulated Power BI import partition lifecycle. Not mashup-engine folding or service evidence.','effective_date':'2026-01-01','history_months':36,'fixture_partitions':24,'refresh_months':3,'source_rows_initial':15485,'passed':len(results),'failed':0,'tests':results,'example_query':traces[0],'explain':plan}
    (HERE/'partition_results.json').write_text(json.dumps(report,indent=2)+'\n'); print(json.dumps(report,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('clean',type=Path);a=p.parse_args();run(a.clean)
