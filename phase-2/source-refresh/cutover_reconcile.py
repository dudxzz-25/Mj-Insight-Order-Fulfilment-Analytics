"""Reconcile actual captured legacy/target exports directly; optional new rollback evidence."""
import argparse,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'phase-2/qa'))
import qa

def check(rollback=None):
    cases=json.loads((HERE/'native_config.json').read_text())['cases']
    summaries=[qa.run(case,ROOT)[0] for case in cases]
    business=[m for m in cases[0]['measures'] if not m['expected'].endswith('Source')]
    direct={**cases[0],'name':'Legacy actual vs target actual: business KPIs','expected':cases[0]['actual'],'actual':cases[1]['actual'],
            'expected_csv':{'delimiter':'\t'},'measures':business,'evidence':'Independent native Desktop exports, direct comparison'}
    summaries.append(qa.run(direct,ROOT)[0])
    if rollback is not None:
        summaries.append(qa.run({**cases[0],'name':'Native rollback to legacy','actual':str(rollback.absolute()),'evidence':'Separate supplied rollback export'},ROOT)[0])
        summaries.append(qa.run({**direct,'name':'Legacy actual vs separate rollback actual','actual':str(rollback.absolute())},ROOT)[0])
    return {'status':'FAIL' if any(s['failed'] for s in summaries) else 'PASS',
            'rollback_status':'NOT_CAPTURED' if rollback is None else 'FAIL' if any(s['failed'] for s in summaries[-2:]) else 'PASS',
            'comparisons':summaries}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--rollback',type=Path);a=p.parse_args()
    result=check(a.rollback);print(json.dumps(result,indent=2));raise SystemExit(result['status']!='PASS')
