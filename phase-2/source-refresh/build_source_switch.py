"""Create an evidence-ready copy of the original parameterized PBIP archive."""
import argparse,csv,json,zipfile
from pathlib import Path
TABLES=('Orders','OrderLines','Shipments','Returns')
METRICS=('OrderedQuantity','CancelledQuantity','ShippedQuantity','OpenQuantity','ReturnedQuantity','FillRate','EligibleOrders','OTIFOrders','OTIFRate')
def build(archive,destination):
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        files={n:z.read(n) for n in z.namelist() if not n.endswith('/')}
    key='MJ_Insight.SemanticModel/model.bim'; m=json.loads(files[key])
    original=json.loads(files[key]); model=m['model']
    for t in model['tables']:
        if t['name'] not in TABLES: continue
        expr=t['partitions'][0]['source']['expression']
        assert expr[-2].strip()=='in'
        last=expr[-1].strip()
        expr[-3]+=','
        expr[-2:]=[
            '    SourceStamp = Text.Trim(Text.FromBinary(File.Contents(pSourceFolder & "\\source_marker.txt"), TextEncoding.Utf8)),',
            '    CheckedStamp = if List.Contains({"legacy", "target"}, SourceStamp) then SourceStamp else error "Invalid source marker",',
            f'    Audited = Table.AddColumn({last}, "_AuditSource", each CheckedStamp, type text)',
            'in','    Audited']
        t['columns'].append({'name':'_AuditSource','dataType':'string','sourceColumn':'_AuditSource','isHidden':True,'summarizeBy':'none'})
    assert [t.get('measures') for t in original['model']['tables']]==[t.get('measures') for t in model['tables']]
    assert original['model']['relationships']==model['relationships']
    files[key]=json.dumps(m,indent=2,ensure_ascii=False).encode()
    for s in ('legacy','target'):
        files[f'sources/{s}/source_marker.txt']=s.encode()
    dax=['EVALUATE','VAR Results = SUMMARIZECOLUMNS(Orders[OrderID], Orders[Scenario],']
    dax += ['    '+',\n    '.join(f'"{x}", [{x}]' for x in METRICS)+')']
    for t in TABLES: dax.append(f'VAR Stamp{t} = SELECTEDVALUE({t}[_AuditSource])')
    dax.append('RETURN ADDCOLUMNS(Results, '+', '.join(f'"{t}Source", Stamp{t}' for t in TABLES)+')')
    dax.append('ORDER BY Orders[OrderID]')
    files['MJ_Insight.SemanticModel/DAXQueries/Source Refresh Audit.dax']='\n'.join(dax).encode()
    files['Source_Refresh_Audit.dax']='\n'.join(dax).encode()
    files['OPEN_FIRST.txt']=b'Open MJ_Insight.pbip (not PBIX). Set pSourceFolder to absolute sources/legacy path, apply and full refresh. Run Source Refresh Audit.dax; copy all results. Set parameter to sources/target, apply and full refresh, capture new results. Save before and after screenshots, showing parameter and successful refresh. Source markers are read by all four imports. Do not modify the first delivery.\n'
    destination.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED) as z:
        for n,b in files.items(): z.writestr(n,b)
    with zipfile.ZipFile(destination) as z: assert z.testzip() is None
    return len(files)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('output',type=Path);a=p.parse_args();print('archive entries:',build(a.base,a.output))
