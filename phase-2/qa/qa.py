"""Config-driven CSV reconciliation. No credentials or model-specific assumptions."""
import argparse, csv, json, hashlib, html, re
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path
from datetime import datetime, timezone

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def normalize(s):
    s=s.strip()
    return (s.rsplit('[',1)[-1].rstrip(']') if '[' in s else s).casefold()

def read(path, fields, keys, side, options=None):
    options=options or {}
    delimiter=options.get('delimiter',',')
    if not isinstance(delimiter,str) or len(delimiter)!=1 or delimiter in '\r\n"':
        raise ValueError(f'{side}: invalid CSV delimiter')
    try: f=path.open(encoding=options.get('encoding','utf-8-sig'),newline='')
    except LookupError as e: raise ValueError(f'{side}: invalid CSV encoding') from e
    with f:
        reader=csv.reader(f,delimiter=delimiter,strict=True); header=next(reader,[])
        names=[normalize(x) for x in header]
        if len(set(names))!=len(names): raise ValueError(f'{side}: duplicate normalized headers')
        missing={normalize(x) for x in fields}-set(names)
        if missing: raise ValueError(f'{side}: missing columns {sorted(missing)}')
        data={}
        for n,row in enumerate(reader,2):
            if len(row)!=len(names): raise ValueError(f'{side}: malformed row {n}')
            record=dict(zip(names,row))
            key=tuple(record[normalize(k)].strip() for k in keys)
            if not all(key): raise ValueError(f'{side}: blank key at row {n}')
            if key in data: raise ValueError(f'{side}: duplicate key {key}')
            data[key]=record
        if not data: raise ValueError(f'{side}: empty dataset')
        return data

def number(s):
    n=Decimal(s) if '/' not in s else Decimal(Fraction(s).numerator)/Decimal(Fraction(s).denominator)
    if not n.is_finite(): raise ValueError('Non-finite number')
    return n

def display_number(s, fmt=None):
    """Parse explicitly configured export formatting; never guess locale or scale."""
    if not fmt:return number(s)
    dec=fmt.get('decimal_separator','.')
    group=fmt.get('thousands_separator')
    pct=fmt.get('percent_as_fraction',False)
    if dec not in ('.',',') or group not in (None,'.',',',' ','\u00a0','\u202f') or dec==group:
        raise ValueError('Invalid numeric format separators')
    if pct:
        if not s.endswith('%'):raise ValueError('Expected explicit percent sign')
        s=s[:-1].strip()
    elif '%' in s:raise ValueError('Percent sign needs explicit format configuration')
    # Fractions/exponents remain supported under the canonical number parser;
    # an explicitly localized/display-formatted field must be an ordinary decimal.
    pat = r'[+-]?(?:[0-9]+|[0-9]{1,3}(?:'+re.escape(group)+r'[0-9]{3})+)' if group else r'[+-]?[0-9]+'
    pat += r'(?:'+re.escape(dec)+r'[0-9]+)?'
    if not re.fullmatch(pat,s):raise ValueError('Invalid localized numeric value')
    if group:s=s.replace(group,'')
    if dec!='.':s=s.replace(dec,'.')
    value=number(s)
    return value/100 if pct else value

def compare_value(a,b,m):
    # Empty and zero are distinct. Both blanks pass only if explicitly allowed.
    a,b=a.strip(),b.strip()
    blanks={str(x).casefold() for x in m.get('blank_tokens',[''])}
    a='' if a.casefold() in blanks else a
    b='' if b.casefold() in blanks else b
    if not a or not b: return (not a and not b and m.get('allow_blank',False),'blank comparison')
    if m.get('type','number')=='text': return (a==b,'exact text')
    try:
        x,y=display_number(a,m.get('expected_number_format')),display_number(b,m.get('actual_number_format'))
        at=number(str(m.get('abs_tol','0'))); rt=number(str(m.get('rel_tol','0')))
        if min(at,rt)<0: raise ValueError('Negative tolerance')
        d=abs(x-y)
        return (d<=max(at,rt*abs(x)),str(d))
    except (InvalidOperation, ValueError) as e: return (False,'invalid number or tolerance: '+str(e))

def run(case,root):
    ep,ap=(root/case[x] for x in ('expected','actual'))
    keys=case['keys']; measures=case['measures']
    if not keys or not measures: raise ValueError('Keys and measures must be nonempty')
    en=[k['expected'] for k in keys]; an=[k.get('actual',k['expected']) for k in keys]
    es=[m['expected'] for m in measures]; ats=[m.get('actual',m['expected']) for m in measures]
    e=read(ep,en+es,en,'expected',case.get('expected_csv')); a=read(ap,an+ats,an,'actual',case.get('actual_csv'))
    results=[]
    def add(key,metric,x,y,ok,detail):
        results.append(dict(key=json.dumps(key,ensure_ascii=False),metric=metric,expected=x,actual=y,status='PASS' if ok else 'FAIL',detail=detail))
    for k in sorted(set(e)|set(a)):
        if k not in e or k not in a:
            add(k,'KEY PRESENT',str(k in e),str(k in a),False,'unexpected or missing key');continue
        for m,x,y in zip(measures,es,ats):
            m={**m}
            for side in ('expected','actual'):
                field=side+'_number_format'
                if field in case or field in m:m[field]={**case.get(field,{}),**m.get(field,{})}
            expected,actual=e[k][normalize(x)],a[k][normalize(y)]
            ok,detail=compare_value(expected,actual,m)
            add(k,m.get('name',x),expected,actual,ok,detail)
    summary=dict(case=case['name'],evidence=case.get('evidence','unspecified'),expected_rows=len(e),actual_rows=len(a),
                 expected_sha256=digest(ep),actual_sha256=digest(ap),checks=len(results),
                 passed=sum(r['status']=='PASS' for r in results),failed=sum(r['status']=='FAIL' for r in results))
    return summary,results

def report(summaries,out):
    out.mkdir(parents=True,exist_ok=True)
    (out/'summary.json').write_text(json.dumps(summaries,indent=2)+'\n')
    esc=lambda v: html.escape(str(v))
    rows=''.join('<tr>'+''.join('<td>'+esc(s[k])+'</td>' for k in ('case','evidence','expected_rows','actual_rows','checks','passed','failed'))+'</tr>' for s in summaries)
    (out/'report.html').write_text('<!doctype html><meta charset="utf-8"><title>Model reconciliation</title><style>body{font:16px system-ui;color:#17283e;margin:3rem}table{border-collapse:collapse;width:100%}td,th{padding:10px;border-bottom:1px solid #ccd5df;text-align:left}th{background:#17365d;color:white}</style><h1>Model reconciliation report</h1><p>CSV comparison of separately supplied expected and actual evidence. No live model execution implied.</p><table><tr><th>Case</th><th>Evidence</th><th>Expected rows</th><th>Actual rows</th><th>Checks</th><th>Passed</th><th>Failed</th></tr>'+rows+'</table><p>See summary.json for evidence hashes and individual CSVs for discrepancies.</p>')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('config',type=Path);p.add_argument('--root',type=Path,default=Path.cwd());p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();cfg=json.loads(args.config.read_text());summaries=[];args.out.mkdir(parents=True,exist_ok=True)
    for i,case in enumerate(cfg['cases'],1):
        try:
            s,r=run(case,args.root)
            with (args.out/f'case_{i:02}_details.csv').open('w',newline='',encoding='utf-8') as f:
                w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
        except (ValueError,KeyError,OSError,csv.Error) as e:
            s=dict(case=case.get('name',str(i)),evidence='ERROR: '+str(e),expected_rows=0,actual_rows=0,checks=0,passed=0,failed=1)
        summaries.append(s)
    report(summaries,args.out)
    print(json.dumps(summaries,indent=2))
    return int(any(s['failed'] for s in summaries) or not summaries)
if __name__=='__main__': raise SystemExit(main())
