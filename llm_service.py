
import os
import json
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()


# ==================================================
# 1. GROQ MODEL
# ==================================================

def get_groq_llm():
    """Create and return the Groq language model."""

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError(
            "GROQ_API_KEY was not found. "
            "Add your API key to the .env file."
        )

    return ChatGroq(
        model="openai/gpt-oss-120b",
        temperature=0,
        max_retries=2
    )


# ==================================================
# 2. GENERAL LLM RESPONSE
# ==================================================

def get_llm_response(user_message):
    """Generate a general response using Groq."""

    llm = get_groq_llm()

    response = llm.invoke(user_message)

    return response.content


# ==================================================
# 3. HELPER FUNCTION
# ==================================================

def format_data(data):
    """Convert Python data into readable JSON text."""

    return json.dumps(
        data,
        indent=2,
        ensure_ascii=False,
        default=str
    )


# ==================================================
# 4. CUSTOMER RESPONSE GENERATION
# ==================================================

def generate_customer_response(
    user_message,
    eligibility_result,
    comparison_result,
    conversation_history="",
    retrieved_knowledge=None
):
    """
    Generate a customer-friendly response.

    Python controls:
    - Eligibility
    - Resolution status
    - Policy conditions
    - Evidence requirements
    - Approval requirements

    Groq only explains verified information.
    """

    llm = get_groq_llm()

    # Prepare policy information.
    if retrieved_knowledge:

        knowledge_context = str(retrieved_knowledge)

    else:

        knowledge_context = (
            "No relevant policy information was retrieved."
        )

    # Prepare conversation history.
    if conversation_history:

        history_context = conversation_history

    else:

        history_context = (
            "This is the beginning of the conversation."
        )

    # Convert verified Python results into readable text.
    eligibility_context = format_data(
        eligibility_result
    )

    comparison_context = format_data(
        comparison_result
    )

    # Extract verified evidence requirements.
    missing_information = eligibility_result.get(
        "missing_information", []
    )

    # Extract verified resolution options.
    resolution_options = comparison_result.get(
        "options_compared", []
    )

    # Prepare a simple resolution summary.
    resolution_summary = []

    for option in resolution_options:

        resolution_summary.append({

            "option": option.get("option"),

            "status": option.get("status"),

            "reason": option.get("reason"),

            "policy_condition": option.get(
                "policy_condition"
            ),

            "manager_approval_required": option.get(
                "manager_approval_required",
                option.get("manager_review_required", False)
            ),

            "stock_confirmation_required": option.get(
                "stock_confirmation_required", False
            ),

            "service_assessment_required": option.get(
                "service_assessment_required", False
            ),

            "approval_given": option.get(
                "approval_given", False
            )

        })

    verified_summary = {

        "eligibility_status": eligibility_result.get(
            "status"
        ),

        "return_check": eligibility_result.get(
            "return_check", {}
        ),

        "warranty_check": eligibility_result.get(
            "warranty_check", {}
        ),

        "evidence_status": eligibility_result.get(
            "evidence_status"
        ),

        "evidence_complete": eligibility_result.get(
            "evidence_complete"
        ),

        "missing_information": missing_information,

        "resolution_options": resolution_summary,

        "recommendation": comparison_result.get(
            "recommendation"
        ),

        "human_review_needed": eligibility_result.get(
            "human_review_needed"
        ),

        "human_review_reasons": eligibility_result.get(
            "human_review_reasons", []
        ),

        "final_decision_owner": comparison_result.get(
            "final_decision",
            "Authorised customer-care manager"
        ),

        "approval_given": comparison_result.get(
            "approval_given", False
        )

    }

    verified_summary_text = format_data(
        verified_summary
    )

    # ==================================================
    # 5. STRICT CUSTOMER RESPONSE PROMPT
    # ==================================================

    prompt = f"""
You are a polite customer-care communication assistant
for Aurelia Atelier, a fictional jewellery retailer
used for an academic case study.

Your task is to answer the customer's latest question.

You must explain only verified information.

==================================================
CURRENT CUSTOMER MESSAGE
==================================================

{user_message}


==================================================
PREVIOUS CONVERSATION
==================================================

{history_context}


==================================================
VERIFIED PYTHON RESULTS
==================================================

{verified_summary_text}


==================================================
COMPLETE ELIGIBILITY DATA
==================================================

{eligibility_context}


==================================================
COMPLETE RESOLUTION COMPARISON
==================================================

{comparison_context}


==================================================
RETRIEVED POLICY INFORMATION
==================================================

{knowledge_context}


==================================================
STRICT BUSINESS RULES
==================================================

1. Python eligibility and comparison results are
   the authority for all resolution decisions.

2. Never change a Python eligibility status.

3. Never independently approve a refund, replacement,
   repair or compensation.

4. Never claim that a resolution has been approved
   when approval_given is false.

5. Never say a replacement is eligible if its status
   is not_currently_eligible.

6. A warranty-period match does not prove a
   manufacturing defect.

7. A qualified service team or authorised reviewer
   must assess potential manufacturing defects.

8. Replacement requires stock confirmation and
   authorised manager approval when specified.

9. Refund requires authorised manager approval
   when specified.

10. Repair requires qualified service assessment
    and authorised manager approval when specified.


==================================================
EVIDENCE RULES
==================================================

11. Use only the missing_information field and
    retrieved policy information to explain
    evidence requirements.

12. Do not invent additional evidence requirements.

13. Do not specify photo angles, image resolution,
    number of photos or video duration.

14. Do not claim evidence has been received unless
    the verified data confirms it.

15. Providing evidence does not guarantee approval.


==================================================
COMMUNICATION RULES
==================================================

16. Never invent an email address, website, portal,
    upload link, phone number or submission method.

17. Never tell customers to submit evidence through
    an unspecified communication channel.

18. Never promise that the case will be forwarded
    to a particular employee or department.

19. Never promise a processing time or future update.

20. Do not invent customer names.

21. If the customer name is unavailable, begin with
    "Hello" or "Dear Customer".

22. Do not invent product information or policy rules.

23. Previous assistant responses are context only.
    They are not proof of policy facts.


==================================================
FOLLOW-UP QUESTION RULES
==================================================

24. Use conversation history to understand
    follow-up questions.

25. Answer the latest customer question directly.

26. If asked about evidence, explain the verified
    evidence requirements only.

27. If asked about replacement, explain the exact
    replacement status and reason from Python.

28. If asked about refund, explain the exact
    refund status and reason from Python.

29. If asked about warranty, explain the verified
    warranty period and clarify that coverage
    does not prove a manufacturing defect.

30. Do not repeat the complete complaint report
    for a simple follow-up question.


==================================================
RESPONSE STYLE
==================================================

31. Use simple and professional English.

32. Keep answers concise and easy to understand.

33. Use headings only when useful.

34. Do not display raw JSON or internal data.

35. Never mention Python, Groq, LangGraph or code.

36. If information is unavailable, say that it
    requires human review.

37. Do not claim that the complaint is resolved.


==================================================
FINAL INSTRUCTION
==================================================

Respond to the customer's latest message only.

Use the verified Python results as the source
of truth.

Do not invent additional conditions, procedures,
promises or decisions.

Write the customer response now.
"""

    response = llm.invoke(prompt)

    return response.content
