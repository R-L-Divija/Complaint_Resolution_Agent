from tools.lookup_tools import (
    get_order_details,
    get_customer_details,
    get_product_details,
    get_complaint_history
)

# Test 1: Order lookup
print("\n========== ORDER DETAILS ==========")
print(get_order_details("ORD00001"))


# Test 2: Customer lookup
print("\n========== CUSTOMER DETAILS ==========")
print(get_customer_details("CUST0001"))


# Test 3: Product lookup
print("\n========== PRODUCT DETAILS ==========")
print(get_product_details("PROD001"))


# Test 4: Complaint history
print("\n========== COMPLAINT HISTORY ==========")
print(get_complaint_history("ORD00001"))


# Test 5: Invalid order ID
print("\n========== INVALID ORDER TEST ==========")
print(get_order_details("ORD99999"))


# Test 6: Empty customer ID
print("\n========== EMPTY CUSTOMER TEST ==========")
print(get_customer_details(""))
