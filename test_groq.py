
from llm_service import get_llm_response

try:

    message = """
    You are a jewellery customer support assistant
    for a fictional academic case study.

    A customer says:
    My ring arrived damaged. What information
    should I provide to customer support?

    Give a short and polite response.
    Do not promise refunds or replacements.
    """

    response = get_llm_response(message)

    print("\n========== GROQ RESPONSE ==========")
    print(response)

    print("\nGroq connection successful!")

except Exception as error:

    print("\nGroq connection failed.")
    print("Error:", error)
