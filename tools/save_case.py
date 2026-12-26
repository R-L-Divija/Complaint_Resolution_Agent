import json
import uuid
from pathlib import Path
from datetime import datetime, timezone


PROJECT_FOLDER = Path(__file__).resolve().parent.parent

# Separate file for saved results.
SAVE_FILE = PROJECT_FOLDER / "data" / "saved_advisory_results.json"


def save_resolution_case(eligibility_result, comparison_result):
    """
    Save the advisory result locally.

    This function only saves information.
    It does not approve or execute any resolution.
    """

    # Validate eligibility result.
    if not isinstance(eligibility_result, dict):
        return {
            "success": False,
            "error": "Invalid eligibility result."
        }

    if not eligibility_result.get("success"):
        return {
            "success": False,
            "error": "A successful eligibility result is required."
        }

    # Validate comparison result.
    if not isinstance(comparison_result, dict):
        return {
            "success": False,
            "error": "Invalid comparison result."
        }

    if not comparison_result.get("success"):
        return {
            "success": False,
            "error": "A successful comparison result is required."
        }

    order_id = eligibility_result.get("order_id")
    complaint_id = eligibility_result.get("complaint_id")

    if not order_id or not complaint_id:
        return {
            "success": False,
            "error": "Order ID and complaint ID are required."
        }

    # Check whether both results belong to the same case.
    if (
        comparison_result.get("order_id") != order_id
        or comparison_result.get("complaint_id") != complaint_id
    ):
        return {
            "success": False,
            "error": "Eligibility and comparison results do not match."
        }

    try:
        # Load previously saved cases.
        if SAVE_FILE.exists():
            with open(SAVE_FILE, "r", encoding="utf-8") as file:
                saved_cases = json.load(file)

            if not isinstance(saved_cases, list):
                return {
                    "success": False,
                    "error": "Saved results file has an invalid format."
                }
        else:
            saved_cases = []

        # Prevent duplicate saving.
        for case in saved_cases:
            if (
                case.get("order_id") == order_id
                and case.get("complaint_id") == complaint_id
            ):
                return {
                    "success": False,
                    "status": "duplicate",
                    "error": "This complaint has already been saved.",
                    "existing_case_id": case.get("case_id")
                }

        # Create a new saved case.
        new_case = {
            "case_id": "CASE-" + uuid.uuid4().hex[:10].upper(),
            "saved_at": datetime.now(timezone.utc).isoformat(),
            "order_id": order_id,
            "complaint_id": complaint_id,
            "policy_id": eligibility_result.get("policy_id"),

            "eligibility_result": eligibility_result,

            "resolution_comparison": comparison_result,

            "human_review_reasons": eligibility_result.get(
                "human_review_reasons", []
            ),

            "sources": eligibility_result.get("sources", []),

            "final_decision": (
                "Pending authorised customer-care manager decision."
            ),

            "approval_given": False,

            "limitations": [
                "This is an advisory result, not a final decision.",
                "Manufacturing defects require human/service assessment.",
                "Refunds, replacements and repairs require authorised approval.",
                "No refund or replacement has been issued."
            ]
        }

        # Add the new case to the saved list.
        saved_cases.append(new_case)

        # Save without modifying the original CSV files.
        with open(SAVE_FILE, "w", encoding="utf-8") as file:
            json.dump(saved_cases, file, indent=4)

        return {
            "success": True,
            "message": "Resolution advisory case saved successfully.",
            "case_id": new_case["case_id"],
            "order_id": order_id,
            "complaint_id": complaint_id,
            "saved_file": "data/saved_advisory_results.json",
            "approval_given": False
        }

    except json.JSONDecodeError:
        return {
            "success": False,
            "error": "Saved results file contains invalid JSON."
        }

    except OSError as error:
        return {
            "success": False,
            "error": "Could not save the case: " + str(error)
        }
