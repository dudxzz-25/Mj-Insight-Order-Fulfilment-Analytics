"""Plan only: affected physical partitions for immutable CDC before/after dates.
No Power BI connection or command execution. Use actual metadata, not guessed names.
"""
import argparse,json
from datetime import date
from pathlib import Path

def plan(data):
    retention=date.fromisoformat(data['retention_start'])
    recent=date.fromisoformat(data['incremental_start'])
    end=date.fromisoformat(data['retention_end'])
    if not retention<recent<end:raise ValueError('Invalid retention/refresh boundaries')
    table=data['table'];database=data['database']
    if not all(isinstance(v,str) and v.strip() for v in (table,database)):raise ValueError('Missing model identifiers')
    spans=sorted((date.fromisoformat(p['start']),date.fromisoformat(p['end']),p['name']) for p in data['partitions'])
    if not spans or spans[0][0]!=retention or spans[-1][1]!=end:raise ValueError('Incomplete physical partition map')
    if len({p[2] for p in spans})!=len(spans):raise ValueError('Duplicate partition name')
    for i,(a,b,name) in enumerate(spans):
        if a>=b or not isinstance(name,str) or not name.strip() or (i and spans[i-1][1]!=a):raise ValueError('Partition overlap, gap or invalid name')
    dirty={};outside=[]
    ids=set()
    for c in data['changes']:
        cid=c['change_id']
        if cid in ids:raise ValueError('Duplicate CDC identifier')
        ids.add(cid)
        before=c.get('before_date');after=c.get('after_date');op=c['operation']
        if op not in ('INSERT','UPDATE','DELETE') or (op=='INSERT' and (before or not after)) or (op=='DELETE' and (not before or after)) or (op=='UPDATE' and (not before or not after)):
            raise ValueError('Incomplete CDC before/after image')
        for d in {before,after}-{None}:
            dt=date.fromisoformat(d)
            if not retention<=dt<end:
                outside.append({'change_id':cid,'date':d});continue
            physical=next((p for a,b,p in spans if a<=dt<b))
            dirty.setdefault(physical,{'change_ids':set(),'contains_closed_change':False})
            dirty[physical]['change_ids'].add(cid)
            dirty[physical]['contains_closed_change']|=dt<recent
    affected=[{'partition':name,'change_ids':sorted(d['change_ids']),'contains_closed_change':d['contains_closed_change']} for name,d in sorted(dirty.items())]
    # Include both source and destination even for an active/closed move.
    command=None
    if affected and not outside:
        command={'refresh':{'type':'full','applyRefreshPolicy':False,
                            'objects':[{'database':database,'table':table,'partition':d['partition']} for d in affected]}}
    return {'status':'BLOCKED_OUTSIDE_RETENTION' if outside else 'READY_FOR_REVIEW' if affected else 'NO_CHANGES',
            'affected_partitions':affected,'outside_retention':outside,'proposed_tmsl':command,
            'execution':'NOT_EXECUTED; validate metadata, permissions, backup, and post-refresh parity before clearing CDC work.'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);a=p.parse_args()
    print(json.dumps(plan(json.loads(a.manifest.read_text())),indent=2))
