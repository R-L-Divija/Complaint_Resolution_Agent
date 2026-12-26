from tools.lookup_tools import (
    get_order_details,
    get_customer_details,
    get_product_details,
    get_complaint_history
)

from tools.eligibility_tool import check_resolution_eligibility
from tools.compare_options import compare_resolution_options
from tools.save_case import save_resolution_case


print("\n========== COMPLETE AGENT TESTING ==========")


# ------------------------------------------------
# TEST 1: Get order details
# ------------------------------------------------

print("\nTEST 1: Order Lookup")

order_result = get_order_details("ORD00001")

if order_result["success"]:
    print("PASS: Order details retrieved.")
    order = order_result["data"]
else:
    print("FAIL:", order_result)


# ------------------------------------------------
# TEST 2: Get customer details
# ------------------------------------------------

print("\nTEST 2: Customer Lookup")

if order_result["success"]:
    customer_result = get_customer_details(order["customer_id"])

    if customer_result["success"]:
        print("PASS: Customer details retrieved.")
    else:
        print("FAIL:", customer_result)
else:
    print("SKIPPED: Order details unavailable.")


# ------------------------------------------------
# TEST 3: Get product details
# ------------------------------------------------

print("\nTEST 3: Product Lookup")

if order_result["success"]:
    product_result = get_product_details(order["product_id"])

    if product_result["success"]:
        print("PASS: Product details retrieved.")
    else:
        print("FAIL:", product_result)
else:
    print("SKIPPED: Order details unavailable.")


# ------------------------------------------------
# TEST 4: Get complaint history
# ------------------------------------------------

print("\nTEST 4: Complaint History")

history_result = get_complaint_history("ORD00001")

if history_result["success"] and history_result.get("data"):
    print("PASS: Complaint history retrieved.")
    complaint = history_result["data"][0]
else:
    print("FAIL: No complaint history found.")
    complaint = None


# ------------------------------------------------
# TEST 5: Check resolution eligibility
# ------------------------------------------------

print("\nTEST 5: Eligibility Check")

eligibility_result = None

if order_result["success"] and complaint is not None:

    eligibility_result = check_resolution_eligibility(
        order_result,
        complaint,
        history_result["data"]
    )

    if eligibility_result["success"]:
        print("PASS: Eligibility check completed.")
        print("Status:", eligibility_result["status"])
    else:
        print("FAIL:", eligibility_result)

else:
    print("SKIPPED: Required order or complaint data missing.")


# ------------------------------------------------
# TEST 6: Compare resolution options
# ------------------------------------------------

print("\nTEST 6: Resolution Option Comparison")

comparison_result = None

if eligibility_result and eligibility_result["success"]:

    comparison_result = compare_resolution_options(
        eligibility_result
    )

    if comparison_result["success"]:
        print("PASS: Resolution options compared.")
        print("Recommendation:")
        print(comparison_result["recommendation"])
    else:
        print("FAIL:", comparison_result)

else:
    print("SKIPPED: Eligibility result unavailable.")


# ------------------------------------------------
# TEST 7: Save resolution case
# ------------------------------------------------

print("\nTEST 7: Save Resolution Case")

if (
    eligibility_result
    and eligibility_result["success"]
    and comparison_result
    and comparison_result["success"]
):

    save_result = save_resolution_case(
        eligibility_result,
        comparison_result
    )

    if save_result["success"]:
        print("PASS: Advisory case saved.")
        print("Case ID:", save_result["case_id"])

    elif save_result.get("status") == "duplicate":
        print("PASS: Duplicate case correctly prevented.")
        print("Existing Case ID:", save_result["existing_case_id"])

    else:
        print("FAIL:", save_result)

else:
    print("SKIPPED: Required results unavailable.")


# ------------------------------------------------
# ADDITIONAL TESTS: Invalid inputs
# ------------------------------------------------

print("\n========== ERROR HANDLING TESTS ==========")

invalid_order = get_order_details("ORD99999")

if not invalid_order["success"]:
    print("PASS: Invalid order ID handled correctly.")
else:
    print("FAIL: Invalid order ID was accepted.")


invalid_customer = get_customer_details("")

if not invalid_customer["success"]:
    print("PASS: Empty customer ID handled correctly.")
else:
    print("FAIL: Empty customer ID was accepted.")


invalid_eligibility = check_resolution_eligibility(
    {"success": False},
    {}
)

if not invalid_eligibility["success"]:
    print("PASS: Invalid eligibility input handled correctly.")
else:
    print("FAIL: Invalid eligibility input was accepted.")


invalid_comparison = compare_resolution_options(
    {"success": False}
)

if not invalid_comparison["success"]:
    print("PASS: Invalid comparison input handled correctly.")
else:
    print("FAIL: Invalid comparison input was accepted.")


print("\n========== TESTING COMPLETED ==========")
