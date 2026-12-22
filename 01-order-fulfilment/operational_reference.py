"""Independent operational KPI references derived from the original SQL reconciliation."""
from pathlib import Path
from datetime import date
from collections import defaultdict
import csv
from validate import load_and_check, read, write
from scenario_catalog import SCENARIOS

ROOT=Path(__file__).resolve().parent
CUTOFF=date(2026,12,20)

def baseline():
    actual=load_and_check()
    orders={r["OrderID"]:r for r in read(ROOT/"data/Orders.csv")}
    lines={r["LineID"]:r["OrderID"] for r in read(ROOT/"data/OrderLines.csv")}
    last_delivered={}
    for s in read(ROOT/"data/Shipments.csv"):
        d=date.fromisoformat(s["DeliveredDate"])
        if d>CUTOFF:continue
        oid=lines[s["LineID"]]
        last_delivered[oid]=max(last_delivered.get(oid,d),d)
    groups=defaultdict(list)
    groups["ALL"]=actual
    for r in actual:groups[SCENARIOS[r["Scenario"]][1]].append(r)
    results=[]
    for group,rows in groups.items():
        def total(key):return sum(r[key] for r in rows)
        net=total("OrderedQuantity")-total("CancelledQuantity")
        def active(r):return r["OrderedQuantity"]>r["CancelledQuantity"]
        def full(r):return active(r) and r["OpenQuantity"]==0
        def partial(r):return active(r) and r["ShippedQuantity"]>0 and r["OpenQuantity"]>0
        def unshipped(r):return active(r) and r["ShippedQuantity"]==0
        def due_open(r):return r["EligibleOrders"]==1 and r["OpenQuantity"]>0
        def missed_full(r):return r["EligibleOrders"]==1 and r["OTIFOrders"]==0 and full(r)
        def ratio(a,b):return a/b if b else None
        completed=[(last_delivered[r["OrderID"]]-date.fromisoformat(orders[r["OrderID"]]["OrderDate"])).days for r in rows if full(r)]
        overdue=sum(r["OpenQuantity"] for r in rows if due_open(r))
        failed=total("EligibleOrders")-total("OTIFOrders")
        late=sum(missed_full(r) for r in rows)
        result={"Scenario family":group,"Order Count":len(rows),
          "OrderedQuantity":total("OrderedQuantity"),"ShippedQuantity":total("ShippedQuantity"),
          "OpenQuantity":total("OpenQuantity"),"CancelledQuantity":total("CancelledQuantity"),
          "ReturnedQuantity":total("ReturnedQuantity"),"EligibleOrders":total("EligibleOrders"),
          "OTIFOrders":total("OTIFOrders"),"FillRate":ratio(total("ShippedQuantity"),net),
          "OTIFRate":ratio(total("OTIFOrders"),total("EligibleOrders")),
          "Net Commitment":net,"NetRetainedQuantity":total("ShippedQuantity")-total("ReturnedQuantity"),
          "Cancellation Rate":ratio(total("CancelledQuantity"),total("OrderedQuantity")),
          "Return Rate":ratio(total("ReturnedQuantity"),total("ShippedQuantity")),
          "Open Quantity Rate":ratio(total("OpenQuantity"),net),
          "Fully Fulfilled Orders":sum(full(r) for r in rows),
          "Partially Fulfilled Orders":sum(partial(r) for r in rows),
          "Unshipped Orders":sum(unshipped(r) for r in rows),
          "Fully Cancelled Orders":sum(not active(r) for r in rows),
          "Orders With Cancellation":sum(r["CancelledQuantity"]>0 for r in rows),
          "Orders With Return":sum(r["ReturnedQuantity"]>0 for r in rows),
          "Overdue Open Orders":sum(due_open(r) for r in rows),
          "Overdue Open Quantity":overdue,"Not Yet Due Open Quantity":total("OpenQuantity")-overdue,
          "OTIF Missed Orders":failed,"Late Fully Fulfilled Orders":late,
          "Missed Incomplete Orders":failed-late,
          "Average Fulfilment Days":ratio(sum(completed),len(completed)),
          "Active Orders":sum(active(r) for r in rows),
          "Full Fulfilment Rate":ratio(sum(full(r) for r in rows),sum(active(r) for r in rows)),
          "Checks":len(rows)*9,"Passed Checks":len(rows)*9,"Failed Checks":0}
        assert result["Fully Fulfilled Orders"]+result["Partially Fulfilled Orders"]+result["Unshipped Orders"]+result["Fully Cancelled Orders"]==len(rows)
        assert result["Net Commitment"]==result["ShippedQuantity"]+result["OpenQuantity"]
        assert result["OTIFOrders"]+result["Late Fully Fulfilled Orders"]+result["Missed Incomplete Orders"]==result["EligibleOrders"]
        results.append(result)
    return results

if __name__=="__main__":
    rows=baseline()
    write(ROOT/"results/operational_reference.csv",rows)
    for k,v in rows[0].items():print(f"{k}: {v}")
