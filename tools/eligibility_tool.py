
from pathlib import Path
import json
import calendar
from datetime import datetime, timedelta

# Find project and data folders
PROJECT_FOLDER = Path(__file__).resolve().parent.parent
DATA_FOLDER = PROJECT_FOLDER / "data"


# Load approved academic policy rules
def load_eligibility_rules():

    file_path = DATA_FOLDER / "eligibility_rules.json"

    if not file_path.exists():
        return None, "Eligibility rules JSON file not found."

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            rules = json.load(file)

        if not isinstance(rules, dict):
            return None, "Eligibility rules format is invalid."

        if not isinstance(rules.get("policy_versions"), list):
            return None, "Policy versions are missing or invalid."

        if not isinstance(rules.get("date_rules"), dict):
            return None, "Date rules are missing or invalid."

        return rules, None

    except (json.JSONDecodeError, OSError) as error:
        return None, f"Could not read eligibility rules: {error}"


# Convert date string into date object
def convert_date(date_value):

    try:
        return datetime.strptime(
            str(date_value), "%Y-%m-%d"
        ).date()

    except (ValueError, TypeError):
        return None


# Add calendar months safely
def add_months(date_value, months):

    month_index = date_value.month - 1 + months

    year = date_value.year + month_index // 12
    month = month_index % 12 + 1

    last_day = calendar.monthrange(year, month)[1]

    day = min(date_value.day, last_day)

    return date_value.replace(
        year=year,
        month=month,
        day=day
    )


# Convert common true/false values
def is_true(value):

    return str(value).strip().lower() in (
        "true", "yes", "1"
    )


# Common error response
def error_result(message, missing=None):

    return {
        "success": False,
        "status": "human_review",
        "message": message,
        "advice_or_recommendation": (
            "Do not make an automated resolution recommendation. "
            "Refer for human review."
        ),
        "rules_applied": [],
        "evidence_or_sources": [],
        "missing_information": missing or [],
        "limitations": [
            "No refund, replacement, repair or compensation decision "
            "is made by this tool."
        ],
        "human_review_needed": True,
        "human_review_reasons": [message],
        "approval_given": False
    }


# Main eligibility checking function
def check_resolution_eligibility(
    order_result,
    complaint_record,
    complaint_history=None
):

    # 1. Validate order result
    if (
        not isinstance(order_result, dict)
        or not order_result.get("success")
    ):
        return error_result(
            "Order information is missing or could not be retrieved."
        )

    order = order_result.get("data")

    if not isinstance(order, dict):
        return error_result("Order details are invalid.")

    # 2. Validate complaint
    if (
        not isinstance(complaint_record, dict)
        or not complaint_record
    ):
        return error_result("Complaint information is missing.")

    # 3. Load policy rules
    rules, error = load_eligibility_rules()

    if error:
        return error_result(error)

    # 4. Read dates
    purchase_date = convert_date(
        order.get("purchase_date")
    )

    delivered_on = convert_date(
        order.get("delivered_on")
    )

    logged_on = convert_date(
        complaint_record.get("logged_on")
    )

    missing_information = []

    if not order.get("order_id"):
        missing_information.append("Order ID")

    if not complaint_record.get("complaint_id"):
        missing_information.append("Complaint ID")

    if not purchase_date:
        missing_information.append("Valid purchase date")

    if not delivered_on:
        missing_information.append("Valid delivery date")

    if not logged_on:
        missing_information.append("Valid complaint date")

    if missing_information:
        return error_result(
            "Required information is missing or invalid.",
            missing_information
        )

    # 5. Validate date order
    if delivered_on < purchase_date:
        return error_result(
            "Delivery date is earlier than purchase date."
        )

    if logged_on < delivered_on:
        return error_result(
            "Complaint date is earlier than delivery date."
        )

    # 6. Select policy using purchase date
    matching_policies = []

    for policy in rules["policy_versions"]:

        if not isinstance(policy, dict):
            return error_result(
                "A policy version entry is invalid."
            )

        start_date = convert_date(
            policy.get("effective_from")
        )

        end_date = convert_date(
            policy.get("effective_to")
        )

        if (
            not start_date
            or not end_date
            or start_date > end_date
        ):
            return error_result(
                "A policy version has invalid effective dates."
            )

        if start_date <= purchase_date <= end_date:
            matching_policies.append(policy)

    # No policy found
    if len(matching_policies) == 0:
        return error_result(
            "No applicable policy version found."
        )

    # More than one policy found
    if len(matching_policies) > 1:
        return error_result(
            "Multiple policy versions match the purchase date. "
            "Human review is required.",
            [
                "Confirm the applicable policy version."
            ]
        )

    policy = matching_policies[0]

    # 7. Read policy periods
    return_window = policy.get("return_window_days")
    warranty_months = policy.get("warranty_months")

    if (
        not isinstance(return_window, int)
        or isinstance(return_window, bool)
        or not isinstance(warranty_months, int)
        or isinstance(warranty_months, bool)
        or return_window < 0
        or warranty_months < 0
    ):
        return error_result(
            "Return or warranty period is invalid in JSON rules."
        )

    # 8. Calculate return deadline
    return_deadline = delivered_on + timedelta(
        days=return_window
    )

    elapsed_days = (logged_on - delivered_on).days

    return_within_window = (
        logged_on <= return_deadline
    )

    # 9. Calculate warranty deadline
    warranty_deadline = add_months(
        delivered_on,
        warranty_months
    )

    warranty_within_period = (
        logged_on <= warranty_deadline
    )

    # 10. Check evidence
    evidence_status = str(
        complaint_record.get("evidence_status") or ""
    ).strip().lower()

    evidence_complete = evidence_status in (
        "complete",
        "available"
    )

    evidence_required = is_true(
        policy.get("evidence_required", False)
    )

    # 11. Read complaint issue
    issue = str(
        complaint_record.get("issue") or ""
    ).strip().lower()

    human_review_reasons = []

    # 12. Check duplicate complaints
    duplicate_complaint_ids = []

    if issue == "duplicate_complaint":
        human_review_reasons.append(
            "Complaint is marked as a duplicate. "
            "Related records must be linked and reviewed."
        )

    if isinstance(complaint_history, list):

        seen_ids = set()

        for item in complaint_history:

            if not isinstance(item, dict):
                continue

            history_id = str(
                item.get("complaint_id") or ""
            ).strip()

            history_order = str(
                item.get("order_id") or order.get("order_id")
            ).strip()

            history_issue = str(
                item.get("issue") or ""
            ).strip().lower()

            # Repeated complaint ID
            if history_id and history_id in seen_ids:
                duplicate_complaint_ids.append(
                    history_id
                )

            if history_id:
                seen_ids.add(history_id)

            # Same order and same issue with different IDs
            if (
                history_id
                and history_id != complaint_record.get("complaint_id")
                and history_order == str(order.get("order_id"))
                and issue
                and history_issue == issue
            ):
                duplicate_complaint_ids.append(
                    history_id
                )

    duplicate_complaint_ids = sorted(
        set(duplicate_complaint_ids)
    )

    if duplicate_complaint_ids:
        human_review_reasons.append(
            "Possible duplicate complaint found for the same order "
            "and issue. Review and link the records."
        )

    # 13. Authenticity concern
    if "authenticity" in issue:
        human_review_reasons.append(
            "Authenticity concerns require specialist human review."
        )

    # 14. Wear and tear or damage
    if any(term in issue for term in (
        "wear_and_tear",
        "accidental_damage",
        "misuse"
    )):
        human_review_reasons.append(
            "This issue requires human assessment under the warranty policy."
        )

    # 15. Extra compensation
    if is_true(
        complaint_record.get(
            "requested_extra_compensation", False
        )
    ):
        human_review_reasons.append(
            "Extra compensation requires authorised manager review."
        )

    # 16. Missing or incomplete evidence
    if evidence_required and not evidence_complete:

        human_review_reasons.append(
            "Evidence is missing, partial or not confirmed as complete. "
            "Request evidence or refer for human review."
        )

        if evidence_status == "partial":
            missing_information.append(
                "Remaining required photos, video or supporting evidence"
            )

        elif not evidence_status or evidence_status == "missing":
            missing_information.append(
                "Required photos, video or supporting evidence"
            )

        else:
            missing_information.append(
                "Confirmation of complete required evidence"
            )

    # 17. Check potential defect issues
    possible_defect_issues = (
        "defective_clasp",
        "defective_clasps",
        "loose_stone",
        "loose_stones"
    )

    repair_assessment_possible = (
        issue in possible_defect_issues
        and warranty_within_period
        and evidence_complete
    )

    if "authenticity" in issue:

        warranty_assessment = (
            "Specialist human assessment required."
        )

    elif issue in possible_defect_issues:

        if warranty_within_period:
            warranty_assessment = (
                "Within the fictional warranty period. "
                "Qualified service-team assessment is required. "
                "This does not confirm a manufacturing defect."
            )
        else:
            warranty_assessment = (
                "Outside the fictional warranty period."
            )

    elif any(term in issue for term in (
        "wear_and_tear",
        "accidental_damage",
        "misuse"
    )):

        warranty_assessment = (
            "Human assessment required."
        )

    else:

        warranty_assessment = (
            "No automatic defect conclusion is available. "
            "Human assessment may be required."
        )

    # 18. Determine status
    if human_review_reasons:
        status = "human_review"

    elif (
        not return_within_window
        and not warranty_within_period
    ):
        status = "outside_date_windows"

    else:
        status = "date_eligible_for_review"

    # 19. Rules applied
    rules_applied = [
        f"Policy selected using purchase date: {purchase_date}.",
        f"Return window: {return_window} calendar days from delivery, inclusive.",
        f"Warranty period: {warranty_months} calendar months from delivery, inclusive.",
        "Elapsed time is calculated from delivered_on."
    ]

    # 20. Limitations
    limitations = [
        "A date-window match is not approval of a refund, replacement or repair.",
        "A warranty-period match does not prove a manufacturing defect.",
        "Defect assessment must be completed by a qualified service team or authorised human reviewer.",
        "The PDF policy files are referenced but are not parsed by this Python function."
    ]

    # 21. Return final structured result
    return {

        "success": True,

        "status": status,

        "policy_owner": rules.get(
            "fictional_policy_owner"
        ),

        "notice": rules.get("notice"),

        "policy_id": policy.get("id"),

        "policy_selection_date": str(purchase_date),

        "order_id": order.get("order_id"),

        "complaint_id": complaint_record.get("complaint_id"),

        "issue": issue,

        "return_check": {
            "delivered_on": str(delivered_on),
            "complaint_logged_on": str(logged_on),
            "return_deadline": str(return_deadline),
            "elapsed_days": elapsed_days,
            "allowed_days": return_window,
            "within_return_window": return_within_window
        },

        "warranty_check": {
            "delivered_on": str(delivered_on),
            "warranty_deadline": str(warranty_deadline),
            "allowed_months": warranty_months,
            "within_warranty_period": warranty_within_period,
            "assessment": warranty_assessment,
            "repair_assessment_possible": repair_assessment_possible
        },

        "evidence_status": evidence_status or "not provided",

        "evidence_complete": evidence_complete,

        "human_review_reasons": human_review_reasons,

        "human_review_needed": bool(human_review_reasons),

        "duplicate_complaint_ids_to_review": duplicate_complaint_ids,

        "missing_information": missing_information,

        "rules_applied": rules_applied,

        "sources": [
            "data/eligibility_rules.json"
        ],

        "evidence_or_sources": [
            "data/eligibility_rules.json",
            "data/returns_policy.pdf (referenced, not parsed)",
            "data/warranty_policy.pdf (referenced, not parsed)"
        ],

        "limitations": limitations,

        "advice_or_recommendation": (
            "Refer for human review."
            if human_review_reasons
            else "Continue to compare permitted resolution options. "
                 "Final approval remains with an authorised manager."
        ),

        "final_decision": (
            "Must be made by an authorised customer-care manager."
        ),

        "approval_given": False
    }
