"""Config-driven CSV reconciliation. No credentials or model-specific assumptions."""
import argparse, csv, json, hashlib, html, re, codecs, sys
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path
from datetime import datetime, timezone

VERSION = "2.1.0"

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def normalize(s):
    s=s.strip()
    return (s.rsplit('[',1)[-1].rstrip(']') if '[' in s else s).casefold()

def nonempty(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'{label}: expected nonempty text')
    return value

def object_fields(value, allowed, label):
    if not isinstance(value, dict):
        raise ValueError(f'{label}: expected object')
    extra=set(value)-set(allowed)
    if extra: raise ValueError(f'{label}: unknown fields {sorted(extra)}')

def csv_options(options, label):
    object_fields(options, {'delimiter','encoding'}, label)
    d=options.get('delimiter',',')
    if not isinstance(d,str) or len(d)!=1 or d in '\r\n"\x00':
        raise ValueError(f'{label}: invalid CSV delimiter')
    try: codecs.lookup(nonempty(options.get('encoding','utf-8-sig'),label+' encoding'))
    except LookupError as e: raise ValueError(f'{label}: invalid CSV encoding') from e

def validate_number_format(fmt, label, *, partial=False):
    object_fields(fmt, {'decimal_separator','thousands_separator','percent_as_fraction'},label)
    dec=fmt.get('decimal_separator','.')
    group=fmt.get('thousands_separator')
    if dec not in ('.',',') or group not in (None,'.',',',' ','\u00a0','\u202f'):
        raise ValueError(f'{label}: invalid numeric format separators')
    if dec==group and (not partial or 'decimal_separator' in fmt):
        raise ValueError(f'{label}: decimal and thousands separators must differ')
    if type(fmt.get('percent_as_fraction',False)) is not bool:
        raise ValueError(f'{label}: percent_as_fraction must be a boolean')

def validate_case(case,root):
    """Reject ambiguous or invalid comparison definitions before reading evidence."""
    object_fields(case, {'name','expected','actual','evidence','keys','measures',
                        'expected_csv','actual_csv','expected_number_format','actual_number_format'},'case')
    for field in ('name','expected','actual'):
        nonempty(case.get(field),field)
    if 'evidence' in case: nonempty(case['evidence'],'evidence')
    for side in ('expected','actual'):
        if side+'_csv' in case: csv_options(case[side+'_csv'],side)
        if side+'_number_format' in case: validate_number_format(case[side+'_number_format'],side)
    keys,measures=case.get('keys'),case.get('measures')
    if not isinstance(keys,list) or not keys or not isinstance(measures,list) or not measures:
        raise ValueError('Keys and measures must be nonempty lists')
    for label, records, allowed in [
        ('key',keys,{'expected','actual'}),
        ('measure',measures,{'expected','actual','name','type','abs_tol','rel_tol','allow_blank',
                            'blank_tokens','expected_number_format','actual_number_format'})]:
        seen={'expected':set(),'actual':set(),'name':set()}
        for i,record in enumerate(records,1):
            context=f'{label} {i}'
            object_fields(record,allowed,context)
            nonempty(record.get('expected'),context+' expected')
            for side in ('expected','actual'):
                field=normalize(nonempty(record.get(side,record['expected']),context+' '+side))
                if not field: raise ValueError(f'{context}: empty normalized {side} column')
                if field in seen[side]: raise ValueError(f'{context}: duplicate {label} {side} column {field!r}')
                seen[side].add(field)
            if label=='key': continue
            name=nonempty(record.get('name',record['expected']),context+' name').strip().casefold()
            if name in seen['name']: raise ValueError(f'{context}: duplicate measure name {name!r}')
            seen['name'].add(name)
            if record.get('type','number') not in ('number','text'):
                raise ValueError(f'{context}: unsupported measure type')
            if type(record.get('allow_blank',False)) is not bool:
                raise ValueError(f'{context}: allow_blank must be a boolean')
            blanks=record.get('blank_tokens',[''])
            if not isinstance(blanks,list) or not all(isinstance(x,str) for x in blanks):
                raise ValueError(f'{context}: blank_tokens must be a list of strings')
            for field in ('abs_tol','rel_tol'):
                try:
                    if number(str(record.get(field,'0')))<0: raise ValueError('Negative tolerance')
                except (ArithmeticError,ValueError,TypeError) as e:
                    raise ValueError(f'{context}: invalid {field}: {e}') from e
            for side in ('expected','actual'):
                field=side+'_number_format'
                if field in record:
                    validate_number_format(record[field],context+' '+field,partial=True)
                    validate_number_format({**case.get(field,{}),**record[field]},context+' '+field)
    ep,ap=(root/case[x] for x in ('expected','actual'))
    if ep.resolve()==ap.resolve() or (ep.exists() and ap.exists() and ep.samefile(ap)):
        raise ValueError('Expected and actual resolve to the same file; independent evidence is required')
    return ep,ap

def unique_json_object(pairs):
    obj={}
    for key,value in pairs:
        if key in obj: raise ValueError(f'Duplicate JSON property {key!r}')
        obj[key]=value
    return obj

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
    kind=m.get('type','number')
    if kind=='text': return (a==b,'exact text')
    if kind!='number': return (False,'unsupported measure type')
    try:
        x,y=display_number(a,m.get('expected_number_format')),display_number(b,m.get('actual_number_format'))
        at=number(str(m.get('abs_tol','0'))); rt=number(str(m.get('rel_tol','0')))
        if min(at,rt)<0: raise ValueError('Negative tolerance')
        d=abs(x-y)
        return (d<=max(at,rt*abs(x)),str(d))
    except (ArithmeticError, ValueError, TypeError) as e: return (False,'invalid number or tolerance: '+str(e))

def run(case,root):
    ep,ap=validate_case(case,root)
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

def report(summaries,out,failures=None):
    out.mkdir(parents=True,exist_ok=True)
    (out/'summary.json').write_text(json.dumps(summaries,indent=2)+'\n')
    esc=lambda v: html.escape(str(v))
    rows=''.join('<tr>'+''.join('<td>'+esc(s[k])+'</td>' for k in ('case','evidence','expected_rows','actual_rows','checks','passed','failed'))+'</tr>' for s in summaries)
    failed=sum(s['failed'] for s in summaries)
    checks=sum(s['checks'] for s in summaries)
    passed=sum(s['passed'] for s in summaries)
    examples=''.join('<tr>'+''.join('<td>'+esc(row.get(k,''))+'</td>' for k in ('case','key','metric','expected','actual','detail'))+'</tr>' for row in (failures or [])[:20])
    failure_section=('<h2>First 20 reported discrepancies or input errors</h2><table><tr><th>Case</th><th>Key</th><th>Metric</th><th>Expected</th><th>Actual</th><th>Detail</th></tr>'+examples+'</table>') if examples else ''
    status='FAIL / BLOCKED' if failed or not summaries else 'PASS'
    (out/'report.html').write_text('<!doctype html><meta charset="utf-8"><title>Model reconciliation</title><style>body{font:16px system-ui;color:#17283e;margin:3rem}table{border-collapse:collapse;width:100%}td,th{padding:10px;border-bottom:1px solid #ccd5df;text-align:left;vertical-align:top}th{background:#17365d;color:white}.status{font-size:1.5rem;font-weight:700}</style><h1>Model reconciliation report</h1><p>CSV comparison of separately supplied expected and actual evidence. No live model execution implied.</p><p class="status">'+status+'</p><p>'+str(checks)+' comparisons performed; '+str(passed)+' passed; '+str(failed)+' failures or blocked input errors.</p><table><tr><th>Case</th><th>Evidence</th><th>Expected rows</th><th>Actual rows</th><th>Checks</th><th>Passed</th><th>Failed</th></tr>'+rows+'</table>'+failure_section+'<p>See <a href="summary.json">summary.json</a> for evidence hashes, the run manifest, and individual CSVs for full discrepancies. Import raw CSV as text when opening untrusted values in spreadsheets; the HTML report escapes all values.</p>',encoding='utf-8')

def error_summary(name,error):
    return dict(case=name,evidence='ERROR: '+str(error),expected_rows=0,actual_rows=0,checks=0,passed=0,failed=1)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('config',type=Path);p.add_argument('--root',type=Path,default=Path.cwd());p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();summaries=[];failures=[];args.out.mkdir(parents=True,exist_ok=True)
    config_hash=None
    try:
        config_hash=digest(args.config)
        cfg=json.loads(args.config.read_text(encoding='utf-8-sig'),object_pairs_hook=unique_json_object)
        object_fields(cfg,{'cases'},'configuration')
        cases=cfg.get('cases')
        if not isinstance(cases,list) or not cases: raise ValueError('Configuration must contain a nonempty cases list')
        names=[nonempty(c.get('name') if isinstance(c,dict) else None,'case name').strip().casefold() for c in cases]
        if len(names)!=len(set(names)):raise ValueError('Duplicate case names')
    except (ValueError,KeyError,OSError,TypeError,UnicodeError) as e:
        cases=[]
        summaries.append(error_summary('Configuration',e))
        failures.append({'case':'Configuration','metric':'INPUT ERROR','detail':str(e)})
    for i,case in enumerate(cases,1):
        detail_path=args.out/f'case_{i:02}_details.csv'
        try:
            s,r=run(case,args.root)
        except (ValueError,KeyError,OSError,csv.Error,ArithmeticError,TypeError,UnicodeError) as e:
            s=error_summary(case.get('name',str(i)),e)
            r=[dict(key='',metric='INPUT ERROR',expected='',actual='',status='FAIL',detail=str(e))]
        with detail_path.open('w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
        failures.extend({'case':s['case'],**row} for row in r if row['status']=='FAIL')
        summaries.append(s)
    report(summaries,args.out,failures)
    (args.out/'run_manifest.json').write_text(json.dumps({
        'qa_version':VERSION,'config_sha256':config_hash,'python_version':sys.version.split()[0],
        'cases_processed':len(cases),'details_files':[f'case_{i:02}_details.csv' for i in range(1,len(cases)+1)],
        'executed_comparisons':sum(s['checks'] for s in summaries),
        'failed_checks_or_input_errors':sum(s['failed'] for s in summaries)
    },indent=2)+'\n',encoding='utf-8')
    print(json.dumps(summaries,indent=2))
    return int(any(s['failed'] for s in summaries) or not summaries)
if __name__=='__main__': raise SystemExit(main())
