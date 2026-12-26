
from tools.lookup_tools import (
    get_order_details,
    get_complaint_history
)

from tools.eligibility_tool import check_resolution_eligibility

# Get order details
order_result = get_order_details("ORD00001")

# Get complaint history
history_result = get_complaint_history("ORD00001")

print("\n========== ELIGIBILITY TEST ==========")

if history_result["success"] and history_result.get("data"):

    # Select the first complaint for testing
    complaint = history_result["data"][0]

    result = check_resolution_eligibility(
        order_result,
        complaint,
        history_result["data"]
    )

    print(result)

else:
    print("No complaint available for testing.")