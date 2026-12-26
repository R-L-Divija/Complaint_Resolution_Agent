
from pathlib import Path
import pandas as pd

# Get the main project folder
PROJECT_FOLDER = Path(__file__).resolve().parent.parent

# Get the data folder
DATA_FOLDER = PROJECT_FOLDER / "data"


# Common function to load CSV files
def load_csv(filename):

    file_path = DATA_FOLDER / filename

    if not file_path.exists():
        return None, f"File not found: {filename}"

    try:
        data = pd.read_csv(file_path, dtype=str)
        return data, None

    except Exception as error:
        return None, f"Error reading file: {error}"


# 1. Get order details
def get_order_details(order_id):

    if not order_id or not str(order_id).strip():
        return {
            "success": False,
            "message": "Order ID is required."
        }

    data, error = load_csv("orders.csv")

    if error:
        return {"success": False, "message": error}

    if "order_id" not in data.columns:
        return {
            "success": False,
            "message": "Order ID column is missing."
        }

    result = data[data["order_id"] == str(order_id).strip()]

    if len(result) == 0:
        return {
            "success": False,
            "message": "No matching order found."
        }

    if len(result) > 1:
        return {
            "success": False,
            "message": "Multiple matching orders found. Human review required."
        }

    return {
        "success": True,
        "source": "data/orders.csv",
        "data": result.iloc[0].to_dict()
    }


# 2. Get customer details
def get_customer_details(customer_id):

    if not customer_id or not str(customer_id).strip():
        return {
            "success": False,
            "message": "Customer ID is required."
        }

    data, error = load_csv("customers.csv")

    if error:
        return {"success": False, "message": error}

    if "customer_id" not in data.columns:
        return {
            "success": False,
            "message": "Customer ID column is missing."
        }

    result = data[data["customer_id"] == str(customer_id).strip()]

    if len(result) == 0:
        return {
            "success": False,
            "message": "No matching customer found."
        }

    if len(result) > 1:
        return {
            "success": False,
            "message": "Multiple matching customers found."
        }

    return {
        "success": True,
        "source": "data/customers.csv",
        "data": result.iloc[0].to_dict()
    }


# 3. Get product details
def get_product_details(product_id):

    if not product_id or not str(product_id).strip():
        return {
            "success": False,
            "message": "Product ID is required."
        }

    data, error = load_csv("products.csv")

    if error:
        return {"success": False, "message": error}

    if "product_id" not in data.columns:
        return {
            "success": False,
            "message": "Product ID column is missing."
        }

    result = data[data["product_id"] == str(product_id).strip()]

    if len(result) == 0:
        return {
            "success": False,
            "message": "No matching product found."
        }

    if len(result) > 1:
        return {
            "success": False,
            "message": "Multiple matching products found."
        }

    return {
        "success": True,
        "source": "data/products.csv",
        "data": result.iloc[0].to_dict()
    }


# 4. Get complaint history using order ID
def get_complaint_history(order_id):

    if not order_id or not str(order_id).strip():
        return {
            "success": False,
            "message": "Order ID is required."
        }

    data, error = load_csv("complaints.csv")

    if error:
        return {"success": False, "message": error}

    required_columns = ["order_id", "complaint_id"]

    for column in required_columns:
        if column not in data.columns:
            return {
                "success": False,
                "message": f"Required column missing: {column}"
            }

    result = data[data["order_id"] == str(order_id).strip()]

    if len(result) == 0:
        return {
            "success": True,
            "message": "No complaints found for this order.",
            "source": "data/complaints.csv",
            "count": 0,
            "data": []
        }

    return {
        "success": True,
        "source": "data/complaints.csv",
        "count": len(result),
        "data": result.to_dict(orient="records")
    }
