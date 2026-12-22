"""Execute synthetic source migration and restore the previous configuration.
Power BI definitions are edited structurally; M/DAX runtime is not available here.
Run from any directory: python 05-source-migration/cutover_lab/run_cutover.py
"""
import csv, json, hashlib, sys, sqlite3, zipfile, copy, shutil, tempfile
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
import migration_audit as ma
sys.path.insert(0,str(ROOT/'02-oracle-reconciliation'))
import compare_exports as ce
OUT=HERE/'evidence'
OUT.mkdir(exist_ok=True)
ARCHIVE=ROOT/'01-order-fulfilment/source/MJ_Insight_Order_Fulfilment_Final.zip'
def sha(b): return hashlib.sha256(b).hexdigest()
def save_csv(path, columns, rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(columns); w.writerows(rows)
def read_export(folder):
    c=sqlite3.connect(':memory:')
    for t,cols in ma.SCHEMAS.items():
        c.execute(f"CREATE TABLE {t} ({','.join(x+(' INTEGER' if x in ma.NUMERIC else ' TEXT') for x in cols)})")
        rows=ma.rows(folder/(t+'.csv'))
        c.executemany(f"INSERT INTO {t} VALUES ({','.join('?' for _ in cols)})",[ma.typed(r,cols) for r in rows])
    return c
def export(c,folder):
    folder.mkdir(exist_ok=True)
    for t,cols in ma.SCHEMAS.items():
        save_csv(folder/(t+'.csv'),cols,c.execute(f"SELECT {','.join(cols)} FROM {t} ORDER BY {cols[0]}"))
def validate(a,b,label):
    result=ma.audit(a,b)
    fails=[r for r in result if r[-1]=='FAIL']
    save_csv(OUT/(label+'.csv'),['CheckType','BusinessKey','Field','Before','After','Status'],result)
    return len(result),len(fails)
def metrics(c,path):
    rows=ma.metric_rows(c)
    save_csv(path,['OrderID','Scenario',*ma.METRICS],[(k,s,*[d[m] for m in ma.METRICS]) for k,(s,d) in sorted(rows.items())])
def write_binding(folder,pointer):
    temp=pointer.with_suffix('.tmp');temp.write_text(json.dumps({'source':folder.name})+'\n');temp.replace(pointer)
def selected(pointer):
    return read_export(HERE/'sources'/json.loads(pointer.read_text())['source'])
def model(source_folder):
    with zipfile.ZipFile(ARCHIVE) as z:
        report={n:z.read(n) for n in z.namelist() if n.startswith('MJ_Insight.Report/') and not n.endswith('/')}
        old=json.loads(z.read('MJ_Insight.SemanticModel/model.bim'))
        new=copy.deepcopy(old)
        for t in new['model']['tables']:
            name=t['name']
            if name not in ma.SCHEMAS: continue
            expr=t['partitions'][0]['source']['expression']
            end=next(i for i,line in enumerate(expr) if line.strip().startswith('Typed ='))
            # Only replace Source; retain original type and subsequent scenario logic.
            target=[f'    Raw = Csv.Document(File.Contents(pSourceFolder & "\\{name}.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
                    '    Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),']
            cols=ma.SCHEMAS[name]
            # CSV empty strings are normalized to null explicitly before original types.
            target.append('    Source = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, {'+', '.join('"'+x+'"' for x in cols)+'}),')
            t['partitions'][0]['source']['expression']=['let',*target,*expr[end:]]
        new['model'].setdefault('expressions',[]).append({'name':'pSourceFolder','kind':'m','expression':['"C:\\MJ_Insight_Migration\\sources\\target" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]']})
        # Ensure model differs only in four expressions and new parameter, including all measures and relationship definitions.
        check=copy.deepcopy(new);check['model'].pop('expressions')
        for a,b in zip(old['model']['tables'],check['model']['tables']):
            if a['name'] in ma.SCHEMAS:b['partitions'][0]['source']['expression']=a['partitions'][0]['source']['expression']
        assert check==old
        out=HERE/'MJ_Insight_Source_Switch_PBIP.zip'
        with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as w:
            for n in z.namelist():
                if n.startswith('MJ_Insight.Report/') or n.startswith('MJ_Insight.SemanticModel/') or n=='MJ_Insight.pbip':
                    w.writestr(n,json.dumps(new,indent=2).encode() if n=='MJ_Insight.SemanticModel/model.bim' else z.read(n))
            for f in sorted((HERE/'sources').rglob('*.csv')): w.write(f,f.relative_to(HERE))
            w.writestr('OPEN_FIRST.txt','Extract all files. Open MJ_Insight.pbip in Power BI Desktop. In Transform data > Edit Parameters set pSourceFolder to the absolute extracted sources/target directory, then Refresh. To restore the original source use the original published PBIP archive; or point to sources/legacy for the equivalent legacy CSV snapshot. Native refresh and DAX must be tested before deployment. No credentials needed.\n')
        with zipfile.ZipFile(out) as q:
            assert q.testzip() is None
            assert all(q.read(n)==v for n,v in report.items())
        return {'base_archive_sha256':sha(ARCHIVE.read_bytes()),'report_files_unchanged':len(report),'measures_unchanged':sum(len(t.get('measures',[])) for t in old['model']['tables']),'relationships_unchanged':len(old['model']['relationships']),'changed_partitions':4,'target_archive_sha256':sha(out.read_bytes())}
def main():
    old,new=ma.load_old(),ma.load_new()
    sources=HERE/'sources';sources.mkdir(exist_ok=True)
    legacy=sources/'legacy';target=sources/'target'
    export(old,legacy);export(new,target)
    pointer=OUT/'active_source.json'
    write_binding(legacy,pointer)
    a=selected(pointer); stage=read_export(target)
    checks,failures=validate(a,stage,'precutover')
    assert failures==0
    write_binding(target,pointer)
    b=selected(pointer); post,postfail=validate(a,b,'postcutover')
    assert postfail==0
    metrics(b,OUT/'target_sql_actual.csv')
    native=ce.load(ROOT/'02-oracle-reconciliation/dax_actual.csv')
    actual=ce.load(OUT/'target_sql_actual.csv')
    with (OUT/'target_sql_vs_prior_native_dax.csv').open('w',newline='') as f,(OUT/'scenario_comparison.csv').open('w',newline='') as s:
        w=csv.writer(f); sw=csv.writer(s)
        w.writerow(['Comparison','OrderID','Metric','Left','Right','Status']);sw.writerow(['Comparison','OrderID','LeftScenario','RightScenario','Status'])
        assert ce.compare(actual,native,set(native),'Target CSV SQL vs prior native DAX',w,sw)==0
    # Deliberate post-switch failure while using a disposable target copy.
    bad=sources/'injected_defect';shutil.copytree(target,bad,dirs_exist_ok=True)
    p=bad/'Shipments.csv';data=ma.rows(p);data[0]['Quantity']=str(int(data[0]['Quantity'])+1)
    save_csv(p,ma.SCHEMAS['Shipments'],[[r[x] for x in ma.SCHEMAS['Shipments']] for r in data])
    write_binding(bad,pointer)
    badc=selected(pointer); defect_checks,defect_fails=validate(a,badc,'injected_defect')
    assert defect_fails>0
    write_binding(legacy,pointer)
    restored=selected(pointer); rollback,rollback_fails=validate(a,restored,'rollback')
    assert rollback_fails==0
    shutil.rmtree(bad)
    result={'scope':'Local CSV/SQLite cutover, not native Power BI refresh','precutover':{'checks':checks,'failures':failures},'postcutover':{'checks':post,'failures':postfail},'prior_native_dax_comparison':{'metrics':len(native)*len(ma.METRICS),'scenario_identities':len(native),'failures':0},'deliberate_defect':{'checks':defect_checks,'failures_detected':defect_fails},'rollback':{'checks':rollback,'failures':rollback_fails,'restored_binding':json.loads(pointer.read_text())['source']},'model_structure':model(sources)}
    (OUT/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
