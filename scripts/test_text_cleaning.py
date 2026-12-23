
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.services.pdf_extractor import extract_pdf_text
from backend.app.services.text_cleaner import clean_text


PDF_PATH = (
    PROJECT_ROOT
    / "knowledge_base"
    / "pdfs"
    / "Brown_Spot_Rice_Verified_Knowledge_Base.pdf"
)

pages = extract_pdf_text(str(PDF_PATH))

print("Total pages:", len(pages))

for page in pages:
    cleaned_text = clean_text(page["text"])

    print(f"\nPage {page['page_number']}")
    print("Characters:", len(cleaned_text))
    print(cleaned_text[:500])
    print("-" * 60)
