
import sys
import json
import re
import hashlib
from pathlib import Path

from dotenv import load_dotenv

# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(PROJECT_ROOT))

# Load Pinecone credentials.
load_dotenv(PROJECT_ROOT / "backend" / ".env")

from backend.app.services.pdf_extractor import extract_pdf_text
from backend.app.services.text_cleaner import clean_text
from backend.app.services.text_chunker import (
    detect_sections,
    split_into_chunks
)
from backend.app.services.embedding_generator import EmbeddingGenerator
from backend.app.services.pinecone_store import PineconeStore


PDF_DIR = PROJECT_ROOT / "knowledge_base" / "pdfs"

PROCESSED_DIR = PROJECT_ROOT / "knowledge_base" / "processed"

MANIFEST_FILE = PROCESSED_DIR / "ingestion_manifest.json"

# IMPORTANT:
# Keep True for the first Pinecone migration.
# Change to False after successful migration.
FORCE_PINECONE_INGESTION = True


# --------------------------------------------------
# GENERATE DOCUMENT ID
# --------------------------------------------------

def generate_document_id(pdf_path: Path) -> str:

    if pdf_path.name == "Brown_Spot_Rice_Verified_Knowledge_Base.pdf":
        return "brown_spot_rice"

    document_id = re.sub(
        r"[^a-z0-9]+",
        "_",
        pdf_path.stem.lower()
    ).strip("_")

    return document_id


# --------------------------------------------------
# GENERATE PDF HASH
# --------------------------------------------------

def calculate_file_hash(pdf_path: Path) -> str:

    sha256 = hashlib.sha256()

    with open(pdf_path, "rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):
            sha256.update(block)

    return sha256.hexdigest()


# --------------------------------------------------
# LOAD INGESTION MANIFEST
# --------------------------------------------------

def load_manifest() -> dict:

    if not MANIFEST_FILE.exists():
        return {}

    with open(
        MANIFEST_FILE,
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


# --------------------------------------------------
# SAVE INGESTION MANIFEST
# --------------------------------------------------

def save_manifest(manifest: dict):

    temporary_file = MANIFEST_FILE.with_suffix(".tmp")

    with open(
        temporary_file,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            manifest,
            file,
            ensure_ascii=False,
            indent=4
        )

    temporary_file.replace(MANIFEST_FILE)


# --------------------------------------------------
# PROCESS PDF INTO CHUNKS
# --------------------------------------------------

def process_pdf(pdf_path: Path):

    print("\nProcessing PDF:", pdf_path.name)

    document_id = generate_document_id(pdf_path)

    # 1. Extract PDF text.
    pages = extract_pdf_text(str(pdf_path))

    # 2. Clean extracted text.
    for page in pages:
        page["text"] = clean_text(page["text"])

    # 3. Detect sections.
    sections = detect_sections(pages)

    # 4. Split sections into chunks.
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

    if not all_chunks:
        raise ValueError(
            f"No chunks were generated from {pdf_path.name}."
        )

    print("Document ID:", document_id)
    print("Pages:", len(pages))
    print("Sections:", len(sections))
    print("Chunks:", len(all_chunks))

    return document_id, all_chunks


# --------------------------------------------------
# SAVE PROCESSED CHUNKS
# --------------------------------------------------

def save_processed_chunks(document_id: str, chunks: list):

    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    output_file = (
        PROCESSED_DIR /
        f"{document_id}_chunks.json"
    )

    temporary_file = output_file.with_suffix(".tmp")

    with open(
        temporary_file,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            chunks,
            file,
            ensure_ascii=False,
            indent=4
        )

    temporary_file.replace(output_file)

    print("Processed chunks saved:", output_file.name)


# --------------------------------------------------
# INGEST ONE PDF
# --------------------------------------------------

def ingest_pdf(
    pdf_path: Path,
    file_hash: str,
    embedding_generator: EmbeddingGenerator,
    pinecone_store: PineconeStore,
    manifest: dict
):

    print("\n" + "=" * 60)
    print("INGESTING:", pdf_path.name)
    print("=" * 60)

    # Step 1: Process PDF.
    document_id, chunks = process_pdf(pdf_path)

    # Step 2: Generate embeddings.
    texts = [
        chunk["text"]
        for chunk in chunks
    ]

    print("\nGenerating embeddings:", len(texts))

    embeddings = embedding_generator.generate_embeddings(texts)

    # Step 3: Save processed chunks.
    save_processed_chunks(
        document_id,
        chunks
    )

    # Step 4: Remove previous vectors for this document.
    print("\nRemoving previous Pinecone vectors for this document...")

    pinecone_store.delete_document(document_id)

    # Step 5: Store new chunks in Pinecone.
    print("Storing new chunks in Pinecone...")

    record_count = pinecone_store.store_chunks(
        chunks,
        embeddings
    )

    # Step 6: Update tracking information.
    manifest[document_id] = {
        "filename": pdf_path.name,
        "sha256": file_hash,
        "chunk_count": len(chunks)
    }

    save_manifest(manifest)

    print("\nINGESTION COMPLETED")
    print("Document ID:", document_id)
    print("Pinecone vectors uploaded:", record_count)


# --------------------------------------------------
# MAIN INGESTION PIPELINE
# --------------------------------------------------

def main():

    print("=" * 60)
    print("AGR IADVISOR AI - PINECONE KNOWLEDGE INGESTION")
    print("=" * 60)

    if not PDF_DIR.exists():

        raise FileNotFoundError(
            f"PDF directory not found: {PDF_DIR}"
        )

    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    pdf_files = sorted(
        PDF_DIR.glob("*.pdf")
    )

    if not pdf_files:

        print("\nNo PDF files found.")
        return

    print("\nPDF files found:", len(pdf_files))

    # Load existing tracking information.
    manifest = load_manifest()

    # Initialize services.
    embedding_generator = None

    pinecone_store = PineconeStore()

    print("\nConnected to Pinecone index:", pinecone_store.index_name)

    processed_count = 0
    skipped_count = 0
    failed_count = 0

    # Process each PDF.
    for pdf_path in pdf_files:

        document_id = generate_document_id(pdf_path)

        print("\nChecking:", pdf_path.name)

        file_hash = calculate_file_hash(pdf_path)

        previous_record = manifest.get(document_id)

        # Skip unchanged PDFs only after initial migration.
        if (
            not FORCE_PINECONE_INGESTION
            and previous_record
            and previous_record.get("sha256") == file_hash
        ):

            print("Status: Unchanged")
            print("Skipping PDF. No embedding required.")

            skipped_count += 1
            continue

        # Initialize embedding model only when needed.
        if embedding_generator is None:

            print("\nLoading embedding model...")

            embedding_generator = EmbeddingGenerator()

        try:

            ingest_pdf(
                pdf_path=pdf_path,
                file_hash=file_hash,
                embedding_generator=embedding_generator,
                pinecone_store=pinecone_store,
                manifest=manifest
            )

            processed_count += 1

        except Exception as error:

            failed_count += 1

            print("\nINGESTION FAILED:", pdf_path.name)
            print("Error:", error)

            continue

    # Report PDFs removed from the source folder.
    removed_documents = (
        set(manifest.keys())
        - {
            generate_document_id(pdf_path)
            for pdf_path in pdf_files
        }
    )

    print("\n" + "=" * 60)
    print("INGESTION SUMMARY")
    print("=" * 60)

    print("PDF files found:", len(pdf_files))
    print("New or modified PDFs processed:", processed_count)
    print("Unchanged PDFs skipped:", skipped_count)
    print("Failed PDFs:", failed_count)

    if removed_documents:

        print("\nPDFs no longer present in the source folder:")

        for document_id in sorted(removed_documents):
            print("-", document_id)

        print(
            "\nTheir Pinecone vectors have been retained. "
            "No documents were automatically deleted."
        )

    print("\nINGESTION PIPELINE FINISHED")


if __name__ == "__main__":
    main()
