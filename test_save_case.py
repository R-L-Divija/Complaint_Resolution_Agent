from tools.lookup_tools import get_order_details, get_complaint_history
from tools.eligibility_tool import check_resolution_eligibility
from tools.compare_options import compare_resolution_options
from tools.save_case import save_resolution_case


print("========== SAVE RESOLUTION CASE TEST ==========")

# Step 1: Retrieve order details.
order_result = get_order_details("ORD00001")

# Step 2: Retrieve complaint history.
history_result = get_complaint_history("ORD00001")

if order_result["success"] and history_result["success"]:

    complaint = history_result["data"][0]

    # Step 3: Check eligibility.
    eligibility_result = check_resolution_eligibility(
        order_result,
        complaint,
        history_result["data"]
    )

    # Step 4: Compare resolution options.
    comparison_result = compare_resolution_options(
        eligibility_result
    )

    # Step 5: Save the advisory case.
    result = save_resolution_case(
        eligibility_result,
        comparison_result
    )

    print(result)

else:
    print("Could not retrieve order or complaint details.")
