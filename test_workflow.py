
from langchain_core.messages import HumanMessage

from workflow import complaint_workflow


# --------------------------------------------------
# CONVERSATION CONFIGURATION
# --------------------------------------------------

config = {
    "configurable": {
        "thread_id": "customer-session-001"
    }
}


# --------------------------------------------------
# FIRST CUSTOMER MESSAGE
# --------------------------------------------------

message1 = "My ring arrived damaged. Can I get a replacement?"

print("\n========== FIRST CUSTOMER MESSAGE ==========")
print(message1)

result1 = complaint_workflow.invoke(
    {
        "order_id": "ORD00001",
        "complaint_id": "CMP00001",
        "user_message": message1,
        "messages": [
            HumanMessage(content=message1)
        ]
    },
    config=config
)


print("\n========== FIRST CUSTOMER RESPONSE ==========")
print(result1.get("customer_response"))

print("\n========== RETRIEVED POLICY DOCUMENTS ==========")

knowledge1 = result1.get("knowledge_result", {})

for item in knowledge1.get("results", []):

    print("Source:", item["source"])
    print("Page:", item["page"])
    print("Score:", item["score"])


print("\n========== FIRST WORKFLOW STATUS ==========")
print(result1.get("workflow_status"))


# --------------------------------------------------
# SECOND CUSTOMER MESSAGE
# --------------------------------------------------

message2 = "What evidence do you need from me?"

print("\n========== SECOND CUSTOMER MESSAGE ==========")
print(message2)

result2 = complaint_workflow.invoke(
    {
        "user_message": message2,
        "messages": [
            HumanMessage(content=message2)
        ]
    },
    config=config
)


print("\n========== SECOND CUSTOMER RESPONSE ==========")
print(result2.get("customer_response"))

print("\n========== SECOND RETRIEVAL RESULTS ==========")

knowledge2 = result2.get("knowledge_result", {})

for item in knowledge2.get("results", []):

    print("Source:", item["source"])
    print("Page:", item["page"])
    print("Score:", item["score"])


# --------------------------------------------------
# DISPLAY CONVERSATION HISTORY
# --------------------------------------------------

print("\n========== COMPLETE CONVERSATION HISTORY ==========")

for message in result2.get("messages", []):

    if message.type == "human":
        print("\nCustomer:")
        print(message.content)

    elif message.type == "ai":
        print("\nAssistant:")
        print(message.content)


# --------------------------------------------------
# MEMORY CHECK
# --------------------------------------------------

print("\n========== MEMORY CHECK ==========")

print("Remembered Order ID:", result2.get("order_id"))
print("Remembered Complaint ID:", result2.get("complaint_id"))

if (
    result2.get("order_id") == "ORD00001"
    and result2.get("complaint_id") == "CMP00001"
):
    print("Conversation memory test: PASSED")
else:
    print("Conversation memory test: FAILED")


# --------------------------------------------------
# KNOWLEDGE RETRIEVAL CHECK
# --------------------------------------------------

print("\n========== KNOWLEDGE RETRIEVAL CHECK ==========")

if (
    knowledge1.get("success")
    and knowledge1.get("results")
    and knowledge2.get("success")
    and knowledge2.get("results")
):
    print("Knowledge retrieval test: PASSED")
else:
    print("Knowledge retrieval test: CHECK REQUIRED")

print("\n========== RESOLUTION OPTIONS ==========")

import json

print(
    json.dumps(
        result2.get("comparison_result", {}),
        indent=4
    )
)