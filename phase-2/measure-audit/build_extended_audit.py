"""Independent all-measure fixture and optional native export; never manufactures actual results."""
import json
from build_audit import HERE,inventory,fixture,write

def build():
    names=[m['measure'] for m in inventory()]
    aliases={m:f'M{i:03}' for i,m in enumerate(names,1)}
    rows=fixture(extended=True)
    assert all(set(names)<=set(row) for row in rows)
    write(HERE/'extended_expected.csv',[{'Scope':r['Scope'],'Key':r['Key'],**{a:r[m] for m,a in aliases.items()}} for r in rows])
    args=',\n        '.join(f'"{a}", [{m}]' for m,a in aliases.items())
    select=', '.join(f'"{a}", [{a}]' for a in aliases.values())
    columns=[('FAMILY',['Scenario Family']),('ORDER',['OrderID']),('SCENARIO',['Scenario']),
             ('CUSTOMER',['CustomerID']),('SCENARIO_CUSTOMER',['Scenario','CustomerID']),
             ('FAMILY_CUSTOMER',['Scenario Family','CustomerID'])]
    blocks=['ROW("Scope", "TOTAL", "Key", "ALL",\n        '+args+')']
    for scope,cols in columns:
        fields=', '.join(f'Orders[{c}]' for c in cols)
        key=' & "|" & '.join(f'Orders[{c}]' for c in cols)
        blocks.append(f'SELECTCOLUMNS(SUMMARIZECOLUMNS({fields},\n        {args}), "Scope", "{scope}", "Key", {key}, {select})')
    (HERE/'extended_all_55_measures.dax').write_text('EVALUATE\nUNION(\n  '+',\n  '.join(blocks)+'\n)\nORDER BY [Scope], [Key]\n')
    config={'cases':[{'name':'55 measures / extended scopes','expected':'phase-2/measure-audit/extended_expected.csv',
                       'actual':'phase-2/measure-audit/extended_native_actual.csv','evidence':'PENDING independent native DAX export',
                       'keys':[{'expected':'Scope'},{'expected':'Key'}],
                       'measures':[{'name':m,'expected':a,'type':'text' if 'Status' in m else 'number','abs_tol':'0.00000001',
                                    'allow_blank':True,'blank_tokens':['','(blank)','null']} for m,a in aliases.items()]}]}
    (HERE/'extended_config.json').write_text(json.dumps(config,indent=2)+'\n')
    report={'status':'EXPECTED_FIXTURE_ONLY','measures':len(names),'scopes':len(rows),'cells':len(rows)*len(names),
            'scopes_by_type':{s:sum(r['Scope']==s for r in rows) for s,_ in [('TOTAL',[]),*columns]},'native_cells':0}
    (HERE/'extended_status.json').write_text(json.dumps(report,indent=2)+'\n')
    return report
if __name__=='__main__':print(json.dumps(build(),indent=2))
