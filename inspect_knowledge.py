
import json
from pathlib import Path
from pypdf import PdfReader

DATA_FOLDER = Path("data")

pdf_files = [
    "returns_policy.pdf",
    "warranty_policy.pdf"
]

print("\n========== POLICY DOCUMENT CONTENT ==========")

for filename in pdf_files:

    file_path = DATA_FOLDER / filename

    print(f"\n\nDOCUMENT: {filename}")

    if not file_path.exists():
        print("File not found.")
        continue

    reader = PdfReader(str(file_path))

    for page_number, page in enumerate(reader.pages, start=1):

        text = page.extract_text() or ""

        print(f"\n--- Page {page_number} ---")
        print(text)


print("\n\n========== ELIGIBILITY RULES ==========")

rules_path = DATA_FOLDER / "eligibility_rules.json"

if rules_path.exists():

    with open(rules_path, "r", encoding="utf-8") as file:
        rules = json.load(file)

    print(json.dumps(rules, indent=4))

else:
    print("Eligibility rules file not found.")
