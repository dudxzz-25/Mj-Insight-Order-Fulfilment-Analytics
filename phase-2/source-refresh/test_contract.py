"""Structural and negative tests only; no fabricated native evidence."""
import csv,json,sys,tempfile,zipfile
from pathlib import Path
from build_source_switch import build,TABLES
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'phase-2/qa'));import qa
def test():
    prior=ROOT/'05-source-migration/cutover_lab/MJ_Insight_Source_Switch_PBIP.zip'
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/'candidate.zip';build(prior,out)
        with zipfile.ZipFile(prior) as a,zipfile.ZipFile(out) as b:
            report=[n for n in a.namelist() if n.startswith('MJ_Insight.Report/') and not n.endswith('/')]
            assert all(a.read(n)==b.read(n) for n in report)
            m=json.loads(b.read('MJ_Insight.SemanticModel/model.bim'))['model']
            assert sum(len(t.get('measures',[])) for t in m['tables'])==55
            assert len(m['relationships'])==4
            for t in m['tables']:
                if t['name'] in TABLES:
                    assert any(c['name']=='_AuditSource' and c['isHidden'] for c in t['columns'])
                    assert 'source_marker.txt' in '\n'.join(t['partitions'][0]['source']['expression'])
            assert b.read('sources/legacy/source_marker.txt')==b'legacy'
            assert b.read('sources/target/source_marker.txt')==b'target'
        # Unit fixture deliberately derived from expected solely for negative comparator unit tests,
        # never stored as actual evidence or used to assert native execution.
        case=json.loads((HERE/'native_config.json').read_text())['cases'][1]
        with (ROOT/case['expected']).open(newline='') as f:rows=list(csv.DictReader(f))
        rows[0]['ShipmentsSource']='legacy'
        synthetic=Path(d)/'unit-test-only.tsv'
        with synthetic.open('w',newline='') as f:
            w=csv.DictWriter(f,delimiter='\t',fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
        s,_=qa.run({**case,'actual':str(synthetic)},ROOT)
        assert s['checks']==2600 and s['failed']==1,s
        print(f'PASS: {len(report)} original report files byte-identical; 55 measures and 4 relationships preserved; four imported stamps; stale-marker negative unit test rejected ({s["failed"]} failure).')
if __name__=='__main__':test()
