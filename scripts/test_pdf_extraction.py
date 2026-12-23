
import sys
from pathlib import Path

# Add project root to Python import path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.services.pdf_extractor import extract_pdf_text


PDF_PATH = (
    PROJECT_ROOT
    / "knowledge_base"
    / "pdfs"
    / "Brown_Spot_Rice_Verified_Knowledge_Base.pdf"
)

pages = extract_pdf_text(str(PDF_PATH))

print("Total pages extracted:", len(pages))

for page in pages:
    print("\nPage:", page["page_number"])
    print(page["text"][:500])
    print("-" * 50)
