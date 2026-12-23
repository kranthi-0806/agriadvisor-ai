
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.services.pdf_extractor import extract_pdf_text
from backend.app.services.text_cleaner import clean_text
from backend.app.services.text_chunker import (
    detect_sections,
    split_into_chunks
)


PDF_PATH = (
    PROJECT_ROOT
    / "knowledge_base"
    / "pdfs"
    / "Brown_Spot_Rice_Verified_Knowledge_Base.pdf"
)

# 1. Extract all PDF pages
pages = extract_pdf_text(str(PDF_PATH))

# 2. Clean each page
for page in pages:
    page["text"] = clean_text(page["text"])

# 3. Detect sections across the entire document
sections = detect_sections(pages)

# 4. Split each section into chunks
all_chunks = []
chunk_id = 1

for section in sections:

    chunks = split_into_chunks(
        section,
        chunk_size=600,
        overlap=100
    )

    for chunk in chunks:

        chunk["chunk_id"] = chunk_id
        all_chunks.append(chunk)

        chunk_id += 1


# 5. Display results
print("Total PDF pages:", len(pages))
print("Total sections:", len(sections))
print("Total chunks:", len(all_chunks))

for chunk in all_chunks:

    print("\nChunk ID:", chunk["chunk_id"])
    print("Section:", chunk["section"])
    print("Pages:", chunk["page_numbers"])
    print("Words:", chunk["word_count"])
    print(chunk["text"][:300])
    print("-" * 60)
