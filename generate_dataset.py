import os, json, random
from datetime import date, timedelta
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

base_dir = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(base_dir, "data")
os.makedirs(out, exist_ok=True)
random.seed(500)

# Generate linked synthetic entities.
customers = [{
    "customer_id": f"CUST{i:04d}",
    "segment": random.choice(["standard", "loyalty", "first_time"]),
    "country": random.choice(["India", "UK", "USA", "France", "Singapore"]),
    "created_on": (date(2022,1,1)+timedelta(days=random.randint(0,1700))).isoformat(),
    "synthetic_record": True
} for i in range(1,51)]

kinds = ["Ring","Necklace","Bracelet","Earrings","Pendant","Brooch"]
products = [{
    "product_id": f"PROD{i:03d}",
    "product_name": f"{random.choice(['Luna','Celeste','Aster','Sol','Mira','Orion'])} {kinds[(i-1)%6]} {i:02d}",
    "category": "Jewellery", "product_type": kinds[(i-1)%6],
    "material": random.choice(["18k gold","sterling silver","platinum","gold vermeil"]),
    "list_price": round(random.uniform(120,4200),2), "synthetic_record": True
} for i in range(1,31)]

orders=[]
for i in range(1,151):
    p=products[(i-1)%30]; c=customers[(i-1)%50]
    purchase=date(2025,1,1)+timedelta(days=random.randint(0,700))
    delivered=purchase+timedelta(days=random.randint(2,9))
    orders.append({
        "order_id":f"ORD{i:05d}","customer_id":c["customer_id"],"product_id":p["product_id"],
        "product_category":"Jewellery","product_type":p["product_type"],
        "purchase_date":purchase.isoformat(),"delivered_on":delivered.isoformat(),
        "amount":p["list_price"],"currency":"USD",
        "order_status":random.choice(["delivered","delivered","delivered","partially_refunded"]),
        "synthetic_record":True
    })

issues=["damaged_on_arrival","wrong_item_received","missing_item","defective_clasp","loose_stone",
        "discolouration","size_or_fit_issue","late_delivery","refund_request",
        "extra_compensation_request","duplicate_complaint","authenticity_concern",
        "gift_return_request","packaging_damage"]
complaints=[]
for i in range(1,171):
    o=orders[(i-1)%150]
    issue=issues[(i-1)%len(issues)]
    if i in (12,48,84,120,156): issue="duplicate_complaint"
    if i in (19,67,115,163): issue="authenticity_concern"
    complaints.append({
        "complaint_id":f"CMP{i:05d}","order_id":o["order_id"],"customer_id":o["customer_id"],
        "issue":issue,
        "logged_on":(date.fromisoformat(o["delivered_on"])+timedelta(days=random.randint(0,520))).isoformat(),
        "complaint_status":random.choice(["open","under_review","awaiting_customer","closed"]),
        "evidence_status":random.choice(["complete","complete","partial","missing"]),
        "requested_resolution":random.choice(["refund","replacement","repair","information_only"]),
        "requested_extra_compensation":i%17==0,"synthetic_record":True
    })

rules={
 "notice":"SYNTHETIC ACADEMIC CASE STUDY ONLY. Gucci is only the scenario label; no real Gucci data or policies are included.",
 "fictional_policy_owner":"Aurelia Atelier, a fictional jewellery retailer",
 "policy_selection":"Select policy by purchase_date; calculate return/warranty elapsed time from delivered_on.",
 "date_rules":{"return_window_days":30,"warranty_months":24,"calendar_days":True,"inclusive_boundary":True},
 "policy_versions":[
  {"id":"AA-RET-2025-A","effective_from":"2025-01-01","effective_to":"2025-12-31","return_window_days":30,"warranty_months":24,"refund_allowed":True,"replacement_allowed":True,"repair_allowed":True,"evidence_required":True},
  {"id":"AA-RET-2026-B","effective_from":"2026-01-01","effective_to":"2026-12-31","return_window_days":30,"warranty_months":24,"refund_allowed":True,"replacement_allowed":True,"repair_allowed":True,"evidence_required":True},
  {"id":"AA-RET-OVERLAP-X","effective_from":"2026-11-15","effective_to":"2026-11-30","return_window_days":30,"warranty_months":24,"refund_allowed":True,"replacement_allowed":True,"repair_allowed":True,"evidence_required":True,"test_case":"Overlaps AA-RET-2026-B; multiple matches require human review."}
 ],
 "resolution_options":{"refund":"manager approval required","replacement":"stock confirmation and manager approval required","repair":"service assessment and manager approval required","escalation":"always available"},
 "routing_rules":{"missing_order":"human_review","duplicate_suspected":"human_review","policy_conflict":"human_review","missing_evidence":"request_evidence_or_human_review","authenticity_concern":"specialist_human_review","extra_compensation":"authorised_manager_review"},
 "guardrails":{"may_retrieve":True,"may_calculate":True,"may_compare":True,"may_recommend":True,"may_save_case":True,"may_issue_refund":False,"may_approve_replacement":False,"may_promise_compensation":False,"final_decision_owner":"Authorised customer-care manager"}
}

cases=[]
for i in range(1,101):
    cp=complaints[(i-1)%170]
    od=orders[int(cp["order_id"][3:])-1]
    pdte=date.fromisoformat(od["purchase_date"])
    if date(2025,1,1)<=pdte<=date(2025,12,31): policy="AA-RET-2025-A"
    elif date(2026,11,15)<=pdte<=date(2026,11,30): policy="AA-RET-OVERLAP-X"
    else: policy="AA-RET-2026-B"
    reason="Recommendation only; verify eligibility, policy and evidence before a decision."
    rec="Escalate for human review"
    if cp["issue"]=="authenticity_concern": reason="Authenticity concern requires specialist review; agent must not determine authenticity."
    elif cp["issue"]=="duplicate_complaint": reason="Potential duplicate; link records and route for human review."
    elif cp["requested_extra_compensation"]: reason="Extra compensation is outside automated authority; refer to manager."
    elif cp["evidence_status"]!="complete": reason="Evidence missing or partial; request evidence or refer for human review."
    elif cp["issue"] in ["damaged_on_arrival","wrong_item_received","missing_item"]:
        rec="Compare refund and replacement; human approval required"
        reason="Potential fulfilment issue; confirm evidence and eligibility."
    cases.append({
        "case_id":f"CASE{i:05d}","complaint_id":cp["complaint_id"],"order_id":cp["order_id"],
        "customer_id":cp["customer_id"],"policy_version_id":policy,
        "assessment_status":"recommendation_only","recommended_route":"human_review",
        "recommendation":rec,"reason":reason,"human_approval_required":True,
        "refund_or_replacement_executed":False,
        "created_at":(date.fromisoformat(cp["logged_on"])+timedelta(days=1)).isoformat()+"T10:00:00Z",
        "synthetic_record":True
    })

frames={
 "customers.csv":pd.DataFrame(customers),
 "products.csv":pd.DataFrame(products),
 "orders.csv":pd.DataFrame(orders),
 "complaints.csv":pd.DataFrame(complaints),
 "case_records.csv":pd.DataFrame(cases)
}
for fn,df in frames.items(): df.to_csv(os.path.join(out,fn),index=False)
with open(os.path.join(out,"eligibility_rules.json"),"w") as f: json.dump(rules,f,indent=2)

styles=getSampleStyleSheet()
notice=ParagraphStyle("Notice",parent=styles["BodyText"],textColor=colors.darkred,alignment=1,fontSize=9,leading=13)
body=ParagraphStyle("BodySmall",parent=styles["BodyText"],fontSize=9,leading=13)
def footer(canvas,doc):
    canvas.saveState(); canvas.setFillColor(colors.red); canvas.setFont("Helvetica-Bold",7)
    canvas.drawCentredString(A4[0]/2,18,"FICTIONAL DEMONSTRATION POLICY — NOT GUCCI POLICY — NOT FOR REAL CUSTOMER DECISIONS")
    canvas.restoreState()
def pdf(path,title,sections):
    story=[Paragraph("FICTIONAL DEMONSTRATION DOCUMENT",notice),Spacer(1,12),
           Paragraph(title,styles["Title"]),
           Paragraph("Policy owner: Aurelia Atelier (fictional jewellery retailer)",styles["Heading2"]),
           Paragraph("<b>Notice:</b> Gucci is only the academic case-study label. This invented training document does not describe any actual Gucci policy.",body),Spacer(1,12)]
    for h,t in sections: story += [Paragraph(h,styles["Heading2"]),Paragraph(t,body),Spacer(1,8)]
    SimpleDocTemplate(os.path.join(out,path),pagesize=A4,rightMargin=45,leftMargin=45,topMargin=45,bottomMargin=36).build(story,onFirstPage=footer,onLaterPages=footer)

pdf("returns_policy.pdf","Returns, Refunds and Exchanges — Training Policy",[
 ("Effective dates","AA-RET-2025-A is listed for purchases dated 1 Jan–31 Dec 2025. AA-RET-2026-B is listed for 1 Jan–31 Dec 2026. AA-RET-OVERLAP-X deliberately overlaps the 2026 version from 15–30 Nov 2026. If multiple versions match, stop and route to a human."),
 ("Return window","Fictional training assumption: requests must be logged within 30 calendar days after delivery, inclusive. Select policy using purchase_date and calculate elapsed days from delivered_on."),
 ("Options","Refund, replacement and repair may be compared but are not automatic. Refund requires authorised manager approval; replacement also requires stock confirmation; repair requires service assessment."),
 ("Evidence and exceptions","Collect order ID, product details, issue description and relevant photos/video. Missing evidence, duplicate complaints, missing orders, authenticity concerns, policy conflicts and extra compensation requests require human review."),
 ("Authority","The agent may retrieve, calculate, compare, recommend, explain and save. It must not issue refunds, approve replacements, promise compensation or make the final decision.")
])
pdf("warranty_policy.pdf","Jewellery Warranty — Training Policy",[
 ("Warranty period","Fictional training assumption: potential manufacturing defects may be reviewed within 24 months from delivery, inclusive. This is not a real brand warranty."),
 ("Potential issues","Defective clasps and loose stones may be assessed. Wear and tear, accidental damage, misuse and authenticity concerns require human assessment."),
 ("Evidence","Collect order ID, product details, issue description and clear photos/video where relevant. A qualified service team or authorised manager determines whether a manufacturing defect exists."),
 ("Date and version logic","Select policy version by purchase_date; calculate warranty elapsed time from delivered_on. Multiple matching versions must be escalated."),
 ("Authority","The agent cannot authenticate jewellery, conclusively declare a defect, approve repair/replacement, issue refunds or promise compensation.")
])

# Validate row count and relationships.
assert sum(len(df) for df in frames.values())==500
assert set(frames["complaints.csv"].order_id)<=set(frames["orders.csv"].order_id)
assert set(frames["orders.csv"].customer_id)<=set(frames["customers.csv"].customer_id)
assert set(frames["orders.csv"].product_id)<=set(frames["products.csv"].product_id)
assert set(frames["case_records.csv"].complaint_id)<=set(frames["complaints.csv"].complaint_id)

print("Verified exactly 500 CSV data rows.")
for fn,df in frames.items(): print(f"data/{fn}: {len(df)} records")
print("Created data/eligibility_rules.json and 2 fictional policy PDFs in data/.")
