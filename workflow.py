
from typing import TypedDict, Annotated

from langchain_core.messages import BaseMessage, AIMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import InMemorySaver

from tools.langchain_lookup_tools import (
    order_lookup_tool,
    complaint_history_tool
)

from tools.eligibility_tool import check_resolution_eligibility
from tools.compare_options import compare_resolution_options

from knowledge_retriever import retrieve_knowledge
from llm_service import generate_customer_response


# --------------------------------------------------
# 1. WORKFLOW STATE
# --------------------------------------------------

class ComplaintState(TypedDict, total=False):

    order_id: str
    complaint_id: str
    user_message: str

    order_result: dict
    complaint_history_result: dict
    complaint_record: dict

    eligibility_result: dict
    comparison_result: dict

    knowledge_result: dict

    customer_response: str
    customer_response_error: str

    workflow_status: str
    error: str

    messages: Annotated[list[BaseMessage], add_messages]


# --------------------------------------------------
# 2. ORDER LOOKUP NODE
# --------------------------------------------------

def order_lookup_node(state: ComplaintState):

    try:
        result = order_lookup_tool.invoke({
            "order_id": state["order_id"]
        })

        if not result.get("success"):
            return {
                "order_result": result,
                "error": "Order details could not be found.",
                "workflow_status": "order_lookup_failed"
            }

        return {
            "order_result": result
        }

    except Exception as e:

        return {
            "error": str(e),
            "workflow_status": "order_lookup_failed"
        }


# --------------------------------------------------
# 3. COMPLAINT HISTORY NODE
# --------------------------------------------------

def complaint_history_node(state: ComplaintState):

    try:
        result = complaint_history_tool.invoke({
            "order_id": state["order_id"]
        })

        if not result.get("success"):
            return {
                "complaint_history_result": result,
                "error": "Complaint history could not be retrieved.",
                "workflow_status": "complaint_lookup_failed"
            }

        complaints = result.get("data", [])

        selected_complaint = None

        for complaint in complaints:

            if str(complaint.get("complaint_id", "")) == str(
                state["complaint_id"]
            ):
                selected_complaint = complaint
                break

        if selected_complaint is None:

            return {
                "complaint_history_result": result,
                "error": "The requested complaint ID was not found.",
                "workflow_status": "complaint_not_found"
            }

        return {
            "complaint_history_result": result,
            "complaint_record": selected_complaint
        }

    except Exception as e:

        return {
            "error": str(e),
            "workflow_status": "complaint_lookup_failed"
        }


# --------------------------------------------------
# 4. ELIGIBILITY CHECK NODE
# --------------------------------------------------

def eligibility_node(state: ComplaintState):

    try:
        result = check_resolution_eligibility(
            state["order_result"],
            state["complaint_record"],
            state["complaint_history_result"].get("data", [])
        )

        if not result.get("success"):

            return {
                "eligibility_result": result,
                "error": "Eligibility checking could not be completed.",
                "workflow_status": "eligibility_check_failed"
            }

        return {
            "eligibility_result": result
        }

    except Exception as e:

        return {
            "error": str(e),
            "workflow_status": "eligibility_check_failed"
        }


# --------------------------------------------------
# 5. RESOLUTION OPTIONS COMPARISON NODE
# --------------------------------------------------

def comparison_node(state: ComplaintState):

    try:
        result = compare_resolution_options(
            state["eligibility_result"]
        )

        if not result.get("success"):

            return {
                "comparison_result": result,
                "error": "Resolution options could not be compared.",
                "workflow_status": "comparison_failed"
            }

        return {
            "comparison_result": result
        }

    except Exception as e:

        return {
            "error": str(e),
            "workflow_status": "comparison_failed"
        }


# --------------------------------------------------
# 6. KNOWLEDGE RETRIEVAL NODE
# --------------------------------------------------

def knowledge_retrieval_node(state: ComplaintState):

    try:
        question = state.get("user_message", "")

        result = retrieve_knowledge(
            question,
            top_k=2
        )

        return {
            "knowledge_result": result
        }

    except Exception as e:

        # Knowledge retrieval failure should not change
        # Python eligibility or comparison results.
        return {
            "knowledge_result": {
                "success": False,
                "results": [],
                "error": str(e)
            }
        }


# --------------------------------------------------
# 7. CUSTOMER RESPONSE NODE
# --------------------------------------------------

def customer_response_node(state: ComplaintState):

    try:
        messages = state.get("messages", [])

        # Exclude the current customer message.
        previous_messages = messages[:-1]

        conversation_history = "\n".join(
            f"{message.type}: {message.content}"
            for message in previous_messages[-10:]
        )

        # Prepare retrieved policy information.
        knowledge_result = state.get("knowledge_result", {})

        knowledge_parts = []

        if knowledge_result.get("success"):

            for item in knowledge_result.get("results", []):

                knowledge_parts.append(
                    f"""
Source: {item['source']}
Page: {item['page']}

Policy content:
{item['content']}
"""
                )

        retrieved_knowledge = "\n".join(knowledge_parts)

        if not retrieved_knowledge:
            retrieved_knowledge = (
                "No relevant policy information was retrieved."
            )

        response = generate_customer_response(
            user_message=state.get("user_message", ""),
            eligibility_result=state["eligibility_result"],
            comparison_result=state["comparison_result"],
            conversation_history=conversation_history,
            retrieved_knowledge=retrieved_knowledge
        )

        return {
            "customer_response": response,
            "messages": [
                AIMessage(content=response)
            ],
            "workflow_status": "advisory_ready_for_manager_review"
        }

    except Exception as e:

        return {
            "customer_response_error": str(e),
            "workflow_status": "advisory_ready_llm_response_failed"
        }


# --------------------------------------------------
# 8. CONDITIONAL ROUTING
# --------------------------------------------------

def check_order_result(state: ComplaintState):

    if state.get("error"):
        return "end"

    return "continue"


def check_complaint_result(state: ComplaintState):

    if state.get("error"):
        return "end"

    return "continue"


def check_eligibility_result(state: ComplaintState):

    if state.get("error"):
        return "end"

    return "continue"


def check_comparison_result(state: ComplaintState):

    if state.get("error"):
        return "end"

    return "continue"


# --------------------------------------------------
# 9. BUILD LANGGRAPH WORKFLOW
# --------------------------------------------------

workflow = StateGraph(ComplaintState)

workflow.add_node("order_lookup", order_lookup_node)
workflow.add_node("complaint_history", complaint_history_node)
workflow.add_node("eligibility_check", eligibility_node)
workflow.add_node("compare_options", comparison_node)
workflow.add_node("knowledge_retrieval", knowledge_retrieval_node)
workflow.add_node("customer_response", customer_response_node)


workflow.add_edge(START, "order_lookup")

workflow.add_conditional_edges(
    "order_lookup",
    check_order_result,
    {
        "continue": "complaint_history",
        "end": END
    }
)

workflow.add_conditional_edges(
    "complaint_history",
    check_complaint_result,
    {
        "continue": "eligibility_check",
        "end": END
    }
)

workflow.add_conditional_edges(
    "eligibility_check",
    check_eligibility_result,
    {
        "continue": "compare_options",
        "end": END
    }
)

workflow.add_conditional_edges(
    "compare_options",
    check_comparison_result,
    {
        "continue": "knowledge_retrieval",
        "end": END
    }
)

workflow.add_edge(
    "knowledge_retrieval",
    "customer_response"
)

workflow.add_edge(
    "customer_response",
    END
)


# --------------------------------------------------
# 10. SHORT-TERM CONVERSATION MEMORY
# --------------------------------------------------

memory = InMemorySaver()

complaint_workflow = workflow.compile(
    checkpointer=memory
)
