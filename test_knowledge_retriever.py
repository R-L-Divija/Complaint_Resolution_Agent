
from knowledge_retriever import retrieve_knowledge


test_questions = [
    "Can I get a refund?",
    "What is the return window?",
    "What is the jewellery warranty period?",
    "What evidence is required for damaged jewellery?",
    "Who approves a replacement?"
]


for question in test_questions:

    print("\n====================================")
    print("CUSTOMER QUESTION:", question)
    print("====================================")

    result = retrieve_knowledge(question)

    if not result["success"]:
        print("Retrieval failed:", result.get("error"))
        continue

    if not result["results"]:
        print("No relevant information found.")
        continue

    for item in result["results"]:

        print("\nSource:", item["source"])
        print("Page:", item["page"])
        print("Matching score:", item["score"])
        print("Matched keywords:", item["matched_keywords"])

        print("\nRetrieved content:")
        print(item["content"])
