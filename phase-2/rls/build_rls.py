"""Build a separate evidence-ready Retail V3 PBIP from the original editable project."""
import argparse,json,shutil,zipfile
from pathlib import Path
ROLES={'Manager_Southeast':'Southeast','Manager_South':'South','Manager_CentralWest':'Central-West','Manager_Northeast':'Northeast','Manager_North':'North','Deny_All':None}
METRICS={
 'AllowedStore':'COALESCE(COUNTROWS(dStores),0)',
 'SalesRows':'COALESCE(COUNTROWS(fSales),0)',
 'Revenue':'[Total Revenue]',
 'TargetRows':'COALESCE(COUNTROWS(fTargets),0)',
 'RevenueTarget':'[Revenue Target]',
 'ProfitTarget':'[Profit Target]',
 'PartialTarget':'[Revenue Target]',
 'ProductTarget':'[Revenue Target]',
 'AllStoreRevenue':'[Total Revenue]',
 'AllStoreTarget':'[Revenue Target]'}
def dump(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def build(base,out):
    if out.exists(): raise FileExistsError(out)
    src=list(base.glob('*.pbip')); assert len(src)==1
    report=next(base.glob('*.Report')); semantic=next(base.glob('*.SemanticModel'))
    out.mkdir(parents=True)
    shutil.copy2(src[0],out/src[0].name)
    for folder in (report,semantic):
        shutil.copytree(folder,out/folder.name,ignore=shutil.ignore_patterns('.pbi','*.abf','*.tmp'))
    sm=out/semantic.name; model=sm/'definition/model.tmdl'; defs=model.parent
    roles=defs/'roles'; roles.mkdir(exist_ok=True)
    for name,region in ROLES.items():
        expr=f'dStores[Region] = "{region}"' if region else 'FALSE()'
        (roles/f'{name}.tmdl').write_text(f'role {name}\n\tmodelPermission: read\n\ttablePermission dStores = {expr}\n',encoding='utf8')
    mt=model.read_text(encoding='utf8')
    mt+='\nref table RLSAudit\n'+''.join(f'ref role {name}\n' for name in ROLES)
    model.write_text(mt,encoding='utf8')
    # Disconnected probe IDs are intentionally public synthetic store codes.
    t=['table RLSAudit','', '\tcolumn ProbeStore','\t\tdataType: int64','\t\tsourceColumn: ProbeStore','\t\tsummarizeBy: none','']
    date='DATESBETWEEN(dDate[Date], DATE(2025,1,1), DATE(2025,1,31))'
    store='TREATAS({SELECTEDVALUE(RLSAudit[ProbeStore])}, dStores[StoreID])'
    for name,metric in METRICS.items():
        f=date
        if name=='PartialTarget': f='DATESBETWEEN(dDate[Date], DATE(2025,1,1), DATE(2025,1,15))'
        filters=[f,'REMOVEFILTERS(dStores)']
        if not name.startswith('AllStore'): filters.append(store)
        if name=='ProductTarget': filters.append('dProducts[ProductID] = 1')
        if name=='AllowedStore': filters.remove(f)
        t += [f'\tmeasure {name} = CALCULATE({metric}, '+', '.join(filters)+')',
              '\t\tformatString: '+('0' if name in ('AllowedStore','SalesRows','TargetRows') else '0.0000'),'']
    t+=['\tpartition RLSAudit = m','\t\tmode: import','\t\tsource = #table(type table [ProbeStore = Int64.Type], {'+', '.join('{'+str(i)+'}' for i in range(1,13))+'})','']
    (defs/'tables/RLSAudit.tmdl').write_text('\n'.join(t),encoding='utf8')
    dax='EVALUATE\nSUMMARIZECOLUMNS(RLSAudit[ProbeStore],\n    '+',\n    '.join(f'"{m}", RLSAudit[{m}]' for m in METRICS)+')\nORDER BY RLSAudit[ProbeStore]\n'
    (sm/'DAXQueries').mkdir(exist_ok=True);(sm/'DAXQueries/RLS_January_2025.dax').write_text(dax)
    (out/'RLS_January_2025.dax').write_text(dax)
    # An actual report visual is available for Desktop View As, avoiding reliance on DAX query tabs honoring impersonation.
    pages=out/report.name/'definition/pages'; metadata=pages/'pages.json'; pageid='7d7b4925a8ee40f5a601'
    meta=json.loads(metadata.read_text()); assert pageid not in meta['pageOrder'];meta['pageOrder'].append(pageid);dump(metadata,meta)
    dump(pages/pageid/'page.json',{'$schema':'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json','name':pageid,'displayName':'RLS QA — January 2025','displayOption':'FitToPage','height':720,'width':1920})
    fields=[]
    for k in ['ProbeStore',*METRICS]:
        kind='Column' if k=='ProbeStore' else 'Measure'
        fields.append({'field':{kind:{'Expression':{'SourceRef':{'Entity':'RLSAudit'}},'Property':k}},'queryRef':'RLSAudit.'+k,'nativeQueryRef':k})
    visid='1f40ea2d8c8544369fe1'
    visual={'$schema':'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.12.0/schema.json','name':visid,'position':{'x':20,'y':20,'z':0,'height':660,'width':1880,'tabOrder':0},'visual':{'visualType':'tableEx','query':{'queryState':{'Values':{'projections':fields}}},'visualContainerObjects':{'title':[{'properties':{'show':{'expr':{'Literal':{'Value':'true'}}},'text':{'expr':{'Literal':{'Value':"'RLS audit | January 2025 | store-level probes'"}}}}}]}}}
    dump(pages/pageid/'visuals'/visid/'visual.json',visual)
    # Existing page and visual definitions remain byte-identical.
    for p in (report/'definition/pages').rglob('*'):
        if p.is_file() and p.name!='pages.json':
            assert p.read_bytes()==(out/report.name/p.relative_to(report)).read_bytes(),p
    # Original semantic definitions preserved except model references.
    for p in (semantic/'definition').rglob('*'):
        if p.is_file() and p.name!='model.tmdl':
            assert p.read_bytes()==(out/semantic.name/p.relative_to(semantic)).read_bytes(),p
    return out
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('base',type=Path);a.add_argument('output',type=Path);args=a.parse_args();print(build(args.base,args.output))
