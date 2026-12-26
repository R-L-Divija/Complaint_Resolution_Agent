
from tools.langchain_lookup_tools import LOOKUP_TOOLS

print("Number of tools:", len(LOOKUP_TOOLS))

# Test order lookup
order_result = LOOKUP_TOOLS[0].invoke({
    "order_id": "ORD00001"
})

print("\nOrder Lookup Result:")
print(order_result)


# Test complaint history
complaint_result = LOOKUP_TOOLS[1].invoke({
    "order_id": "ORD00001"
})

print("\nComplaint History Result:")
print(complaint_result)
