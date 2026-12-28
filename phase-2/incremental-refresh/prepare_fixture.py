"""Clean the original synthetic raw fact globally, before date partition filtering."""
import argparse,csv,hashlib,json
from decimal import Decimal
from pathlib import Path
def clean(raw,out):
    with raw.open(encoding='utf-8-sig',newline='') as f:
        data=list(csv.DictReader(f)); fields=list(data[0])
    seen={}
    for r in data:
        k=r['VendaID']
        if k in seen and seen[k]!=r:raise ValueError('Conflicting VendaID: '+k)
        seen[k]=r
    rows=[]
    for k,v in sorted(seen.items(),key=lambda x:int(x[0])):
        r=dict(v)
        if int(r['Quantidade'])<=0 or Decimal(r['PrecoUnitario'])<0 or Decimal(r['CustoUnitario'])<0:continue
        r['Desconto']=r['Desconto'] or '0';r['Data']+=' 00:00:00';rows.append(r)
    with out.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
    result={'raw_rows':len(data),'clean_rows':len(rows),'duplicate_rows':len(data)-len(seen),'raw_sha256':hashlib.sha256(raw.read_bytes()).hexdigest(),'clean_sha256':hashlib.sha256(out.read_bytes()).hexdigest()}
    assert len(rows)==15485 and result['duplicate_rows']==28
    print(json.dumps(result,indent=2));return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('clean',type=Path);a=p.parse_args();clean(a.raw,a.clean)
