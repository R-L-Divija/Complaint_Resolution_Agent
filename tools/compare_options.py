
import json
from pathlib import Path


PROJECT_FOLDER = Path(__file__).resolve().parent.parent
DATA_FOLDER = PROJECT_FOLDER / "data"


# Load policy rules
def load_rules():

    rules_file = DATA_FOLDER / "eligibility_rules.json"

    try:
        with open(rules_file, "r", encoding="utf-8") as file:
            rules = json.load(file)

        if isinstance(rules, dict):
            return rules

        return None

    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return None


# Compare resolution options
def compare_resolution_options(eligibility_result):

    # 1. Validate input
    if (
        not isinstance(eligibility_result, dict)
        or not eligibility_result.get("success")
    ):
        return {
            "success": False,
            "error": "A successful eligibility result is required.",
            "approval_given": False
        }

    # 2. Load policy rules
    rules = load_rules()

    if rules is None:
        return {
            "success": False,
            "error": "Could not load eligibility_rules.json.",
            "approval_given": False
        }

    # 3. Find matching policy
    policy_id = eligibility_result.get("policy_id")

    policy = None

    for item in rules.get("policy_versions", []):

        if item.get("id") == policy_id:
            policy = item
            break

    if policy is None:
        return {
            "success": False,
            "error": "Matching policy version not found.",
            "approval_given": False
        }

    # 4. Read policy conditions
    resolution_rules = rules.get(
        "resolution_options", {}
    )

    refund_allowed = policy.get("refund_allowed") is True

    replacement_allowed = (
        policy.get("replacement_allowed") is True
    )

    repair_allowed = policy.get("repair_allowed") is True

    # 5. Read eligibility results
    human_review_reasons = eligibility_result.get(
        "human_review_reasons", []
    )

    if not isinstance(human_review_reasons, list):
        human_review_reasons = [
            "Human-review information is invalid."
        ]

    return_check = eligibility_result.get(
        "return_check", {}
    )

    warranty_check = eligibility_result.get(
        "warranty_check", {}
    )

    within_return = (
        return_check.get("within_return_window") is True
    )

    within_warranty = (
        warranty_check.get("within_warranty_period") is True
    )

    # Recognise both current and older evidence values
    evidence_status = str(
        eligibility_result.get("evidence_status") or ""
    ).strip().lower()

    evidence_complete = (
        eligibility_result.get("evidence_complete") is True
        or evidence_status in ("complete", "available")
    )

    comparison = []

    # 6. Refund
    if (
        refund_allowed
        and within_return
        and evidence_complete
    ):

        refund_status = "potentially_eligible"

        refund_reason = (
            "The request is within the return period and "
            "required evidence is complete. "
            "Manager approval is still required."
        )

    else:

        refund_status = "not_currently_eligible"

        refund_reason = (
            "The policy permission, return period or "
            "complete evidence requirement is not satisfied."
        )

    comparison.append({

        "option": "Refund",

        "status": refund_status,

        "reason": refund_reason,

        "policy_condition": resolution_rules.get("refund"),

        "manager_approval_required": True,

        "approval_given": False
    })

    # 7. Replacement
    if (
        replacement_allowed
        and within_return
        and evidence_complete
    ):

        replacement_status = "potentially_eligible"

        replacement_reason = (
            "The request is within the return period and "
            "required evidence is complete. "
            "Stock confirmation and manager approval are required."
        )

    else:

        replacement_status = "not_currently_eligible"

        replacement_reason = (
            "The policy permission, return period or "
            "complete evidence requirement is not satisfied."
        )

    comparison.append({

        "option": "Replacement",

        "status": replacement_status,

        "reason": replacement_reason,

        "policy_condition": resolution_rules.get("replacement"),

        "stock_confirmation_required": True,

        "manager_approval_required": True,

        "approval_given": False
    })

    # 8. Repair
    repair_assessment_possible = (
        warranty_check.get("repair_assessment_possible") is True
    )

    if (
        repair_allowed
        and within_warranty
        and evidence_complete
        and repair_assessment_possible
    ):

        repair_status = "potentially_eligible_for_assessment"

        repair_reason = (
            "The issue matches a listed potential-defect example "
            "and is within the warranty period. "
            "Qualified service assessment and manager approval "
            "are required. This does not confirm a manufacturing defect."
        )

    else:

        repair_status = "requires_human_assessment"

        repair_reason = (
            "The available information does not establish that "
            "repair is suitable. A qualified service team or "
            "authorised reviewer must assess the issue."
        )

    comparison.append({

        "option": "Repair",

        "status": repair_status,

        "reason": repair_reason,

        "policy_condition": resolution_rules.get("repair"),

        "service_assessment_required": True,

        "manager_approval_required": True,

        "approval_given": False
    })

    # 9. Escalation
    comparison.append({

        "option": "Escalation",

        "status": "available",

        "reason": (
            "The case can be referred to an authorised "
            "customer-care manager."
        ),

        "policy_condition": resolution_rules.get("escalation"),

        "manager_review_required": True,

        "approval_given": False
    })

    # 10. Select recommendation
    if (
        human_review_reasons
        or eligibility_result.get("status") == "human_review"
    ):

        recommendation = (
            "Escalation is recommended because the case "
            "requires human review. No option is approved."
        )

    elif repair_status == "potentially_eligible_for_assessment":

        recommendation = (
            "Repair may be considered after qualified service "
            "assessment and manager approval."
        )

    elif refund_status == "potentially_eligible":

        recommendation = (
            "Refund may be considered after manager approval."
        )

    elif replacement_status == "potentially_eligible":

        recommendation = (
            "Replacement may be considered after stock "
            "confirmation and manager approval."
        )

    else:

        recommendation = (
            "Escalation is recommended for further assessment."
        )

    # 11. Return structured comparison
    return {

        "success": True,

        "order_id": eligibility_result.get("order_id"),

        "complaint_id": eligibility_result.get("complaint_id"),

        "policy_id": policy_id,

        "options_compared": comparison,

        "recommendation": recommendation,

        "advice_or_recommendation": recommendation,

        "rules_applied": eligibility_result.get(
            "rules_applied", []
        ),

        "evidence_or_sources": eligibility_result.get(
            "evidence_or_sources", []
        ),

        "missing_information": eligibility_result.get(
            "missing_information", []
        ),

        "limitations": eligibility_result.get(
            "limitations", []
        ),

        "human_review_needed": bool(human_review_reasons),

        "human_review_reasons": human_review_reasons,

        "final_decision": rules.get(
            "guardrails", {}
        ).get(
            "final_decision_owner",
            "Authorised customer-care manager"
        ),

        "approval_given": False
    }
