"""Generate 200 fictional orders using 20 hand-specified scenarios, 10 scales."""
from pathlib import Path
import csv
from datetime import date, timedelta
from fractions import Fraction

ROOT = Path(__file__).resolve().parent
AS_OF = date(2026, 12, 20)

# Line specification: (original qty, cancelled qty, shipments, returns).
# Each shipment/return is (day relative to promised date, qty).
# All cancellations occur prior to the promise and snapshot.
def line(q, c=0, shipments=(), returns=()):
    return (q, c, shipments, returns)

# Expected values are independent, hand-written case oracles:
# original, cancelled, gross shipped as of cutoff, open, returned, eligible, OTIF.
# Promised date relative to cutoff; negative = past due.
CASES = [
    ("on_time_full", -2, [line(10, shipments=((-1, 10),))], (10,0,10,0,0,1,1)),
    ("exact_due_full", -2, [line(10, shipments=((0,10),))], (10,0,10,0,0,1,1)),
    ("late_full", -2, [line(10, shipments=((1,10),))], (10,0,10,0,0,1,0)),
    ("partial_overdue", -2, [line(10, shipments=((-1,4),))], (10,0,4,6,0,1,0)),
    ("unshipped_overdue", -2, [line(10)], (10,0,0,10,0,1,0)),
    ("fully_cancelled", -2, [line(10,10)], (10,10,0,0,0,0,0)),
    ("partial_cancel_full", -2, [line(10,3,((-1,7),))], (10,3,7,0,0,1,1)),
    ("partial_cancel_partial", -2, [line(10,2,((-1,3),))], (10,2,3,5,0,1,0)),
    ("split_ship_on_time", -2, [line(10,0,((-2,4),(0,6)))], (10,0,10,0,0,1,1)),
    ("split_ship_last_late", -2, [line(10,0,((-2,4),(1,6)))], (10,0,10,0,0,1,0)),
    ("multi_line_all_on_time", -2, [line(6,0,((-1,6),)),line(4,0,((0,4),))], (10,0,10,0,0,1,1)),
    ("multi_line_one_late", -2, [line(6,0,((-1,6),)),line(4,0,((1,4),))], (10,0,10,0,0,1,0)),
    ("multi_line_one_cancelled", -2, [line(6,0,((0,6),)),line(4,4)], (10,4,6,0,0,1,1)),
    ("partial_return", -2, [line(10,0,((-2,10),),((1,3),))], (10,0,10,0,3,1,1)),
    ("full_return", -2, [line(10,0,((-2,10),),((1,10),))], (10,0,10,0,10,1,1)),
    ("not_due_unshipped", 3, [line(10)], (10,0,0,10,0,0,0)),
    ("not_due_early_full", 3, [line(10,0,((-4,10),))], (10,0,10,0,0,0,0)),
    ("future_shipment_excluded", -2, [line(10,0,((-1,4),(3,6)))], (10,0,4,6,0,1,0)),
    ("due_today_full", 0, [line(10,0,((0,10),))], (10,0,10,0,0,1,1)),
    ("future_return_excluded", -2, [line(10,0,((-1,10),),((3,2),))], (10,0,10,0,0,1,1)),
]

def write(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

def main():
    orders, lines, shipments, returns, expected = [], [], [], [], []
    for scale in range(1, 11):
        for idx, (case, due_offset, items, oracle) in enumerate(CASES, 1):
            order_id = f"ORD-{(scale-1)*20+idx:04}"
            due = AS_OF + timedelta(days=due_offset)
            created = AS_OF - timedelta(days=10+scale)
            orders.append(dict(OrderID=order_id, Scenario=case, OrderDate=created.isoformat(),
                               PromisedDate=due.isoformat(), CustomerID=f"CUST-{(idx+scale)%13+1:03}"))
            for j, (original, cancelled, dispatches, refunds) in enumerate(items, 1):
                line_id = f"{order_id}-{j:02}"
                lines.append(dict(LineID=line_id, OrderID=order_id, SKU=f"SKU-{(idx+j)%9+1:03}",
                                  OrderedQty=original*scale, CancelledQty=cancelled*scale,
                                  CancellationDate=(created+timedelta(days=1)).isoformat() if cancelled else ""))
                for day, qty in dispatches:
                    shipments.append(dict(ShipmentID=f"SHP-{len(shipments)+1:04}", LineID=line_id,
                                          DeliveredDate=(due+timedelta(days=day)).isoformat(), Quantity=qty*scale))
                for day, qty in refunds:
                    returns.append(dict(ReturnID=f"RET-{len(returns)+1:04}", LineID=line_id,
                                        ReturnDate=(due+timedelta(days=day)).isoformat(), Quantity=qty*scale))
            ordered, cancelled, shipped, open_qty, returned, eligible, otif = oracle
            expected.append(dict(OrderID=order_id, Scenario=case,
                                 OrderedQuantity=ordered*scale, CancelledQuantity=cancelled*scale,
                                 ShippedQuantity=shipped*scale, OpenQuantity=open_qty*scale,
                                 ReturnedQuantity=returned*scale,
                                 FillRate=str(Fraction(shipped, ordered-cancelled)) if ordered!=cancelled else "",
                                 EligibleOrders=eligible, OTIFOrders=otif,
                                 OTIFRate=str(otif) if eligible else ""))
    for name, rows in [("Orders",orders),("OrderLines",lines),("Shipments",shipments),("Returns",returns)]:
        write(ROOT/"data"/f"{name}.csv", list(rows[0]), rows)
    write(ROOT/"tests"/"expected_by_order.csv", list(expected[0]), expected)
    print(f"Generated {len(orders)} orders, {len(lines)} lines, {len(shipments)} shipments, {len(returns)} returns.")

if __name__ == "__main__":
    main()
