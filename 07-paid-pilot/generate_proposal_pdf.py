from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from pathlib import Path
out=Path(__file__).with_name("Pilot_Proposal.pdf")
c=canvas.Canvas(str(out),pagesize=A4)
c.setTitle("Power BI delivery | Paid pilot proposal")
c.setAuthor("Eduardo de Toledo Dias")
W,H=A4
navy="#102337"; ink="#173044"; muted="#536B7B"; teal="#087F76"; line="#D5E1E6"
def txt(x,y,s,size=10,font="Helvetica",color=ink):
 c.setFillColor(HexColor(color));c.setFont(font,size);c.drawString(x,y,s)
def wrap(x,y,s,w=480,size=10,leading=14,color=ink):
 for row in simpleSplit(s,"Helvetica",size,w):
  txt(x,y,row,size,color=color);y-=leading
 return y
def heading(y,s):
 txt(42,y,s,12,"Helvetica-Bold",teal);return y-20
c.setFillColor(HexColor(navy));c.rect(0,H-148,W,148,fill=1,stroke=0)
txt(42,H-42,"TECHNICAL DELIVERY PROPOSAL",9,"Helvetica-Bold","#9ACFCB")
txt(42,H-78,"Power BI | Paid pilot",26,"Helvetica-Bold","#FFFFFF")
txt(42,H-101,"Prepared for MJ Insight  •  Eduardo de Toledo Dias",11,color="#D7E6EA")
txt(42,H-123,"Remote engagement  |  Proposal for discussion",10,color="#C2D4DB")
for x,label,val in [(42,"FIXED FEE","USD 1,050"),(220,"ESTIMATED EFFORT","30 hours"),(397,"DELIVERY","5 business days")]:
 c.setFillColor(HexColor("#EDF6F5"));c.roundRect(x,H-226,156,60,8,stroke=0,fill=1)
 txt(x+11,H-185,label,8,"Helvetica-Bold",teal);txt(x+11,H-209,val,15,"Helvetica-Bold")
y=H-253
y=heading(y,"Objective")
y=wrap(42,y,"Demonstrate a reliable Power BI delivery and reconciliation workflow for one agreed business process. The pilot includes an editable report, test dataset, independently calculated expected results, SQL and DAX evidence, and a documented UAT handover.",510)-12
y=heading(y,"Five-day work plan")
for day,work in [(1,"Metric contract, input snapshot, acceptance criteria"),(2,"Source mapping, test fixture, dimensional model"),(3,"DAX measures and focused report pages"),(4,"Independent reconciliation, edge cases, issue analysis"),(5,"Corrections, documentation and remote handover")]:
 c.setFillColor(HexColor("#F2F6F8") if day%2 else HexColor("#FFFFFF"));c.rect(42,y-7,511,22,stroke=0,fill=1)
 txt(52,y,f"Day {day}",10,"Helvetica-Bold");txt(112,y,work,10);txt(502,y,"6 h",10,"Helvetica-Bold")
 y-=24
y-=10;y=heading(y,"Acceptance and scope")
y=wrap(42,y,"One process, one agreed source/extract, five primary KPIs, focused report, supporting checks and one consolidated in-scope review. Acceptance requires reproducible key-level reconciliation, correct null and filter behavior, and no unexplained differences.",510)-9
y=heading(y,"Commercial terms")
y=wrap(42,y,"Fixed fee USD 1,050 (USD 35/hour indicative planning rate). Start and billing terms by mutual agreement. Client licenses, external cloud costs, production rollout and additional sources are excluded; any scope change requires approval.",510)-8
y=wrap(42,y,"Following successful acceptance, ongoing remote support of 30-40 hours per week may be discussed separately.",510)
c.setStrokeColor(HexColor(line));c.line(42,48,W-42,48)
txt(42,32,"Confidential commercial proposal  |  No engagement agreed",8,color=muted)
txt(W-70,32,"1 / 1",8,color=muted)
assert y>60, y
c.showPage();c.save()
