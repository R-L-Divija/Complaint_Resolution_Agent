
from pathlib import Path
from pypdf import PdfReader
import re


# --------------------------------------------------
# 1. KNOWLEDGE SOURCE LOCATION
# --------------------------------------------------

DATA_FOLDER = Path(__file__).parent / "data"

KNOWLEDGE_FILES = [
    "returns_policy.pdf",
    "warranty_policy.pdf"
]


# --------------------------------------------------
# 2. STOP WORDS
# --------------------------------------------------

STOP_WORDS = {
    "the", "is", "a", "an", "and", "or", "to",
    "for", "of", "in", "on", "can", "i", "my",
    "me", "do", "does", "what", "how", "when",
    "am", "are", "it", "this", "that", "from",
    "with", "you", "your", "we", "our", "get"
}


# --------------------------------------------------
# 3. EXTRACT TEXT FROM PDF
# --------------------------------------------------

def extract_pdf_text(filename):

    file_path = DATA_FOLDER / filename

    if not file_path.exists():
        return {
            "success": False,
            "error": f"{filename} was not found."
        }

    try:
        reader = PdfReader(str(file_path))

        pages = []

        for page_number, page in enumerate(
            reader.pages, start=1
        ):

            text = page.extract_text() or ""

            if text.strip():

                pages.append({
                    "page": page_number,
                    "content": text
                })

        return {
            "success": True,
            "filename": filename,
            "pages": pages
        }

    except Exception as e:

        return {
            "success": False,
            "error": str(e)
        }


# --------------------------------------------------
# 4. CONVERT TEXT INTO KEYWORDS
# --------------------------------------------------

def get_keywords(text):

    words = re.findall(
        r"[a-zA-Z0-9]+",
        text.lower()
    )

    return {
        word for word in words
        if word not in STOP_WORDS and len(word) > 2
    }


# --------------------------------------------------
# 5. RETRIEVE RELEVANT POLICY INFORMATION
# --------------------------------------------------

def retrieve_knowledge(user_query, top_k=2):

    if not isinstance(user_query, str) or not user_query.strip():

        return {
            "success": False,
            "results": [],
            "error": "A valid search query is required."
        }

    query_keywords = get_keywords(user_query)

    if not query_keywords:

        return {
            "success": True,
            "query": user_query,
            "results": [],
            "message": "No meaningful search keywords found."
        }

    retrieved_results = []
    errors = []

    for filename in KNOWLEDGE_FILES:

        document = extract_pdf_text(filename)

        if not document["success"]:
            errors.append(document["error"])
            continue

        for page_data in document["pages"]:

            page_text = page_data["content"]

            document_keywords = get_keywords(page_text)

            matching_keywords = (
                query_keywords & document_keywords
            )

            score = len(matching_keywords)

            if score > 0:

                retrieved_results.append({
                    "source": filename,
                    "page": page_data["page"],
                    "score": score,
                    "matched_keywords": sorted(
                        matching_keywords
                    ),
                    "content": page_text
                })

    retrieved_results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return {
        "success": True,
        "query": user_query,
        "results": retrieved_results[:top_k],
        "errors": errors
    }
