
from langchain_core.tools import tool

from tools.lookup_tools import (
    get_order_details,
    get_complaint_history
)


# Tool 1: Retrieve order details
@tool
def order_lookup_tool(order_id: str) -> dict:
    """
    Retrieve order details using the customer's exact order ID.
    Returns the order information from the existing orders.csv file.
    """
    return get_order_details(order_id)


# Tool 2: Retrieve complaint history
@tool
def complaint_history_tool(order_id: str) -> dict:
    """
    Retrieve all complaint records associated with an exact order ID.
    Returns complaint history from the existing complaints.csv file.
    """
    return get_complaint_history(order_id)


# List of tools available to the workflow
LOOKUP_TOOLS = [
    order_lookup_tool,
    complaint_history_tool
]
