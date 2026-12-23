
import sys
import json
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.services.pdf_extractor import extract_pdf_text
from backend.app.services.text_cleaner import clean_text
from backend.app.services.text_chunker import (
    detect_sections,
    split_into_chunks
)

PDF_DIR = PROJECT_ROOT / "knowledge_base" / "pdfs"
OUTPUT_DIR = PROJECT_ROOT / "knowledge_base" / "processed"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def generate_document_id(pdf_path: Path) -> str:
    """
    Generate a stable document ID from the PDF filename.

    Preserve the existing Brown Spot ID so its ChromaDB
    record IDs remain compatible with the existing data.
    """

    if pdf_path.name == "Brown_Spot_Rice_Verified_Knowledge_Base.pdf":
        return "brown_spot_rice"

    document_id = re.sub(
        r"[^a-z0-9]+",
        "_",
        pdf_path.stem.lower()
    ).strip("_")

    return document_id


def process_pdf(pdf_path: Path):
    print("\nProcessing:", pdf_path.name)

    document_id = generate_document_id(pdf_path)

    # 1. Extract PDF text
    pages = extract_pdf_text(str(pdf_path))

    # 2. Clean extracted text
    for page in pages:
        page["text"] = clean_text(page["text"])

    # 3. Detect document sections
    sections = detect_sections(pages)

    # 4. Split sections into chunks
    all_chunks = []
    chunk_id = 1

    for section in sections:

        chunks = split_into_chunks(section)

        for chunk in chunks:

            chunk["chunk_id"] = chunk_id
            chunk["document_id"] = document_id
            chunk["document_name"] = pdf_path.name

            all_chunks.append(chunk)
            chunk_id += 1

    # 5. Save this PDF's chunks separately
    output_file = OUTPUT_DIR / f"{document_id}_chunks.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(
            all_chunks,
            file,
            ensure_ascii=False,
            indent=4
        )

    print("Document ID:", document_id)
    print("Total pages:", len(pages))
    print("Total sections:", len(sections))
    print("Total chunks:", len(all_chunks))
    print("Saved to:", output_file)

    return len(all_chunks)


def main():

    if not PDF_DIR.exists():
        raise FileNotFoundError(
            f"PDF directory not found: {PDF_DIR}"
        )

    pdf_files = sorted(PDF_DIR.glob("*.pdf"))

    if not pdf_files:
        print("No PDF files found in:", PDF_DIR)
        return

    print("Found PDFs:", len(pdf_files))

    total_chunks = 0

    for pdf_path in pdf_files:
        total_chunks += process_pdf(pdf_path)

    print("\n" + "=" * 45)
    print("MULTI-PDF PROCESSING COMPLETED")
    print("=" * 45)
    print("Total PDFs:", len(pdf_files))
    print("Total chunks:", total_chunks)
    print("Output directory:", OUTPUT_DIR)


if __name__ == "__main__":
    main()
