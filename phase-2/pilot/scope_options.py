"""Transparent fixed-fee planning, not an accepted quote."""
from itertools import product
import csv,sys
OPTIONS=('Second source','Regional RLS','Ten measures')
def variants():
    for flags in product((0,1),repeat=3):
        count=sum(flags);hours=30+12*count
        yield {'scope':' + '.join(n for n,f in zip(OPTIONS,flags) if f) or 'Base pilot','extra_hours':12*count,'total_hours':hours,'total_business_days':hours//6,'total_usd':35*hours}
if __name__=='__main__':
    rows=list(variants());assert len(rows)==8 and len({r['scope'] for r in rows})==8
    for row in rows:
        assert row['total_hours']==6*row['total_business_days']
        assert row['total_usd']==35*row['total_hours']
    w=csv.DictWriter(sys.stdout,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
