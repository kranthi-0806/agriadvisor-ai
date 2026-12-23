
import pymupdf
from pathlib import Path


def extract_pdf_text(pdf_path: str):

    pdf_file = Path(pdf_path)

    if not pdf_file.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_file}")

    extracted_pages = []

    document = pymupdf.open(pdf_file)

    try:
        for page_number, page in enumerate(document, start=1):

            text = page.get_text("text")

            extracted_pages.append({
                "page_number": page_number,
                "text": text.strip()
            })

    finally:
        document.close()

    return extracted_pages
