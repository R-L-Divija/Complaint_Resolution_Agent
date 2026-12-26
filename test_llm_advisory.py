
from llm_service import generate_customer_response

# Sample customer message
customer_message = (
    "My ring arrived damaged. "
    "Can I get a replacement?"
)

# Sample workflow results for testing
eligibility_result = {
    "success": True,
    "status": "human_review",
    "evidence_status": "missing",
    "evidence_complete": False,
    "human_review_needed": True,
    "missing_information": [
        "Required photos or supporting evidence"
    ],
    "final_decision": (
        "Must be made by an authorised customer-care manager."
    ),
    "approval_given": False
}

comparison_result = {
    "success": True,
    "recommendation": (
        "Escalation is recommended because the case "
        "requires human review. No option is approved."
    ),
    "human_review_needed": True,
    "approval_given": False
}

try:

    response = generate_customer_response(
        customer_message,
        eligibility_result,
        comparison_result
    )

    print("\n========== CUSTOMER RESPONSE ==========")
    print(response)

    print("\nLLM advisory test successful!")

except Exception as error:

    print("\nLLM advisory test failed.")
    print("Error:", error)
