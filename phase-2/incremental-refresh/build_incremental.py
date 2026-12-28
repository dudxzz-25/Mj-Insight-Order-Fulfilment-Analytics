"""Prepare a separate TMDL Retail project with imported, foldable Databricks fact source."""
import argparse,json,shutil,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARAMS=['RangeStart','RangeEnd','pDatabricksHost','pDatabricksHttpPath','pCatalog','pSchema']
def build(base,out):
    if out.exists(): raise FileExistsError(out)
    pbip=next(base.glob('*.pbip')); sm=next(base.glob('*.SemanticModel')); report=next(base.glob('*.Report'))
    out.mkdir(parents=True);shutil.copy2(pbip,out/pbip.name)
    for f in (sm,report):shutil.copytree(f,out/f.name,ignore=shutil.ignore_patterns('.pbi','*.abf','*.tmp'))
    definition=out/sm.name/'definition'
    f=definition/'tables/fSales.tmdl'; old=f.read_text()
    assert '\n\tpartition fSales = m' in old
    expr=(HERE/'fSales.m').read_text().strip().splitlines()
    # sourceExpression and partition source are identical so service-generated partitions use the same filter.
    indented='\n'.join('\t\t\t'+l for l in expr)
    policy='\n\trefreshPolicy\n\t\tpolicyType: basic\n\t\trollingWindowGranularity: month\n\t\trollingWindowPeriods: 36\n\t\tincrementalGranularity: month\n\t\tincrementalPeriods: 3\n\t\tsourceExpression =\n'+indented+'\n'
    f.write_text(old.split('\n\tpartition fSales = m')[0]+policy+'\n\tpartition fSales = m\n\t\tmode: import\n\t\tsource =\n'+indented+'\n')
    # Keep the complete fixture calendar independent of the fact partition and preview window.
    d=definition/'tables/dDate.tmdl'
    old_date=d.read_text()
    date_expr='\n'.join('\t\t\t'+l for l in (HERE/'dDate.m').read_text().strip().splitlines())
    marker=re.search(r'\n\t+source =\n',old_date); assert marker
    d.write_text(old_date[:marker.start()]+'\n\t\tsource =\n'+date_expr+'\n')
    ex=definition/'expressions.tmdl'; assert not ex.exists();shutil.copy2(HERE/'expressions.tmdl',ex)
    model=definition/'model.tmdl'; model.write_text(model.read_text()+'\n'+''.join('ref expression '+p+'\n' for p in PARAMS))
    for p in report.rglob('*'):
        if p.is_file() and '.pbi' not in p.parts:assert p.read_bytes()==(out/report.name/p.relative_to(report)).read_bytes()
    for p in (sm/'definition').rglob('*'):
        if p.is_file() and p.name not in ('model.tmdl','fSales.tmdl','dDate.tmdl'):assert p.read_bytes()==(definition/p.relative_to(sm/'definition')).read_bytes()
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('out',type=Path);a=p.parse_args();print(build(a.base,a.out))
