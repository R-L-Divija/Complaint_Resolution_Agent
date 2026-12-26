
from tools.eligibility_tool import check_resolution_eligibility


# Common test order
def create_order(purchase_date, delivered_on):

    return {
        "success": True,
        "data": {
            "order_id": "ORD_TEST01",
            "customer_id": "CUST0001",
            "product_id": "PROD001",
            "purchase_date": purchase_date,
            "delivered_on": delivered_on
        }
    }


# Common test complaint
def create_complaint(logged_on, issue, evidence_status):

    return {
        "complaint_id": "CMP_TEST01",
        "order_id": "ORD_TEST01",
        "logged_on": logged_on,
        "issue": issue,
        "evidence_status": evidence_status,
        "requested_extra_compensation": False
    }


print("\n========== EDGE CASE TESTING ==========")


# TEST 1: Exactly 30 days after delivery
print("\nTEST 1: Return boundary - exactly 30 days")

order = create_order(
    "2025-02-05",
    "2025-02-12"
)

complaint = create_complaint(
    "2025-03-14",
    "damaged_on_arrival",
    "complete"
)

result = check_resolution_eligibility(
    order,
    complaint
)

assert result["success"] is True
assert result["return_check"]["elapsed_days"] == 30
assert result["return_check"]["within_return_window"] is True

print("PASS: Exactly 30 days is within the return window.")


# TEST 2: Exactly 24 months after delivery
print("\nTEST 2: Warranty boundary - exactly 24 months")

order = create_order(
    "2025-02-05",
    "2025-02-12"
)

complaint = create_complaint(
    "2027-02-12",
    "loose_stone",
    "complete"
)

result = check_resolution_eligibility(
    order,
    complaint
)

assert result["success"] is True
assert result["warranty_check"]["within_warranty_period"] is True
assert result["warranty_check"]["repair_assessment_possible"] is True

print("PASS: Exactly 24 months is within the warranty period.")


# TEST 3: Overlapping policy dates
print("\nTEST 3: Overlapping policy versions")

order = create_order(
    "2026-11-20",
    "2026-11-21"
)

complaint = create_complaint(
    "2026-11-22",
    "loose_stone",
    "complete"
)

result = check_resolution_eligibility(
    order,
    complaint
)

assert result["success"] is False
assert result["status"] == "human_review"

print("PASS: Overlapping policy versions require human review.")


# TEST 4: Partial evidence
print("\nTEST 4: Partial evidence")

order = create_order(
    "2025-02-05",
    "2025-02-12"
)

complaint = create_complaint(
    "2025-02-20",
    "loose_stone",
    "partial"
)

result = check_resolution_eligibility(
    order,
    complaint
)

assert result["success"] is True
assert result["evidence_complete"] is False
assert result["human_review_needed"] is True

print("PASS: Partial evidence triggers human review.")


# TEST 5: Duplicate complaint with different complaint IDs
print("\nTEST 5: Duplicate complaint detection")

order = create_order(
    "2025-02-05",
    "2025-02-12"
)

complaint = create_complaint(
    "2025-02-20",
    "loose_stone",
    "complete"
)

history = [
    {
        "complaint_id": "CMP_OLD01",
        "order_id": "ORD_TEST01",
        "issue": "loose_stone"
    }
]

result = check_resolution_eligibility(
    order,
    complaint,
    history
)

assert result["success"] is True
assert result["human_review_needed"] is True
assert "CMP_OLD01" in result["duplicate_complaint_ids_to_review"]

print("PASS: Different complaint IDs for the same order and issue are detected.")


# TEST 6: Complete evidence with potential defect
print("\nTEST 6: Complete evidence and potential defect")

order = create_order(
    "2025-02-05",
    "2025-02-12"
)

complaint = create_complaint(
    "2025-03-01",
    "loose_stone",
    "complete"
)

result = check_resolution_eligibility(
    order,
    complaint
)

assert result["success"] is True
assert result["evidence_complete"] is True
assert result["warranty_check"]["within_warranty_period"] is True
assert result["warranty_check"]["repair_assessment_possible"] is True

print("PASS: Potential repair assessment is identified.")
print("NOTE: A service assessment and manager approval are still required.")


print("\n========== EDGE CASE TESTING COMPLETED ==========")
