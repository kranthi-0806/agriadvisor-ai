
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

# Skip unchanged documents.
FORCE_PINECONE_INGESTION = False


# --------------------------------------------------
# DOCUMENT ID
# --------------------------------------------------

def generate_document_id(pdf_path: Path) -> str:

    if pdf_path.name == "Brown_Spot_Rice_Verified_Knowledge_Base.pdf":
        return "brown_spot_rice"

    return re.sub(
        r"[^a-z0-9]+",
        "_",
        pdf_path.stem.lower()
    ).strip("_")


# --------------------------------------------------
# FILE HASH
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
# LOAD MANIFEST
# --------------------------------------------------

def load_manifest() -> dict:

    if not MANIFEST_FILE.exists():
        return {}

    with open(
        MANIFEST_FILE,
        "r",
        encoding="utf-8"
    ) as file:

        manifest = json.load(file)

    if not isinstance(manifest, dict):
        raise ValueError("Invalid ingestion manifest format.")

    return manifest


# --------------------------------------------------
# SAVE MANIFEST
# --------------------------------------------------

def save_manifest(manifest: dict):

    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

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
# PROCESS PDF
# --------------------------------------------------

def process_pdf(pdf_path: Path):

    print("\nExtracting PDF:", pdf_path.name)

    document_id = generate_document_id(pdf_path)

    # Extract pages.
    pages = extract_pdf_text(str(pdf_path))

    if not pages:
        raise ValueError("No pages extracted from PDF.")

    # Clean page text.
    for page in pages:
        page["text"] = clean_text(page["text"])

    # Detect sections.
    sections = detect_sections(pages)

    # Generate chunks.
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
        raise ValueError("No chunks generated from PDF.")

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
# INGEST NEW OR MODIFIED PDF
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

    document_id, chunks = process_pdf(pdf_path)

    # Use the PDF hash as the document version.
    version = file_hash[:12]

    print("Document version:", version)

    # Generate embeddings.
    texts = [
        chunk["text"]
        for chunk in chunks
    ]

    print("\nGenerating embeddings...")

    embeddings = embedding_generator.generate_embeddings(texts)

    if len(embeddings) != len(chunks):
        raise RuntimeError(
            "Embedding count does not match chunk count."
        )

    # --------------------------------------------------
    # STEP 1: UPLOAD NEW VERSION
    # --------------------------------------------------

    print("\nUploading new vectors to Pinecone...")

    uploaded_count = pinecone_store.store_chunks(
        chunks=chunks,
        embeddings=embeddings,
        version=version
    )

    if uploaded_count != len(chunks):
        raise RuntimeError(
            "Uploaded vector count does not match chunk count."
        )

    print("New vectors uploaded:", uploaded_count)

    # --------------------------------------------------
    # STEP 2: SAVE PROCESSED CHUNKS
    # --------------------------------------------------

    save_processed_chunks(
        document_id,
        chunks
    )

    # --------------------------------------------------
    # STEP 3: DELETE OLD VERSIONS
    # --------------------------------------------------

    print("\nRemoving previous document versions...")

    pinecone_store.delete_old_document_versions(
        document_id=document_id,
        current_version=version
    )

    print("Previous versions removed.")

    # --------------------------------------------------
    # STEP 4: UPDATE MANIFEST LAST
    # --------------------------------------------------

    manifest[document_id] = {
        "filename": pdf_path.name,
        "sha256": file_hash,
        "chunk_count": len(chunks),
        "version": version
    }

    save_manifest(manifest)

    print("\nDOCUMENT INGESTION COMPLETED")
    print("Document:", pdf_path.name)
    print("Vectors:", uploaded_count)


# --------------------------------------------------
# DELETE REMOVED PDF DOCUMENTS
# --------------------------------------------------

def delete_removed_documents(
    pdf_files: list,
    manifest: dict,
    pinecone_store: PineconeStore
):

    current_document_ids = {
        generate_document_id(pdf_path)
        for pdf_path in pdf_files
    }

    removed_documents = (
        set(manifest.keys()) - current_document_ids
    )

    deleted_count = 0
    failed_count = 0

    for document_id in sorted(removed_documents):

        print("\n" + "=" * 60)
        print("REMOVING DOCUMENT:", document_id)
        print("=" * 60)

        try:

            # Delete all vectors for this document.
            pinecone_store.delete_document(document_id)

            print("Pinecone vectors deleted.")

            # Delete processed chunks.
            chunks_file = (
                PROCESSED_DIR /
                f"{document_id}_chunks.json"
            )

            if chunks_file.exists():
                chunks_file.unlink()

                print("Processed chunks deleted.")

            # Remove manifest entry only after successful deletion.
            updated_manifest = manifest.copy()
            updated_manifest.pop(document_id, None)

            save_manifest(updated_manifest)

            manifest.clear()
            manifest.update(updated_manifest)

            deleted_count += 1

            print("Document successfully removed.")

        except Exception as error:

            failed_count += 1

            print("DOCUMENT DELETION FAILED:", document_id)
            print("Error:", error)

    return deleted_count, failed_count


# --------------------------------------------------
# MAIN SYNCHRONIZATION
# --------------------------------------------------

def main():

    print("=" * 60)
    print("AGRIADVISOR AI")
    print("KNOWLEDGE BASE SYNCHRONIZATION")
    print("=" * 60)

    if not PDF_DIR.exists():

        raise FileNotFoundError(
            f"PDF directory not found: {PDF_DIR}"
        )

    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # Find current PDFs.
    pdf_files = sorted(
        PDF_DIR.glob("*.pdf")
    )

    print("\nPDF files found:", len(pdf_files))

    # Load existing manifest.
    manifest = load_manifest()

    print("Manifest documents:", len(manifest))

    # Check for duplicate document IDs.
    document_ids = [
        generate_document_id(pdf_path)
        for pdf_path in pdf_files
    ]

    if len(document_ids) != len(set(document_ids)):
        raise ValueError(
            "Duplicate document IDs detected. "
            "Check PDF filenames."
        )

    # Initialize Pinecone.
    pinecone_store = PineconeStore()

    print("\nConnected to Pinecone:")
    print(pinecone_store.index_name)

    embedding_generator = None

    processed_count = 0
    skipped_count = 0
    failed_count = 0

    # --------------------------------------------------
    # PROCESS NEW AND MODIFIED PDFS
    # --------------------------------------------------

    for pdf_path in pdf_files:

        print("\nChecking:", pdf_path.name)

        document_id = generate_document_id(pdf_path)

        try:

            file_hash = calculate_file_hash(pdf_path)

            previous_record = manifest.get(document_id)

            # Check whether PDF is unchanged.
            if (
                not FORCE_PINECONE_INGESTION
                and previous_record
                and previous_record.get("sha256") == file_hash
                and previous_record.get("filename") == pdf_path.name
            ):

                print("Status: Unchanged")
                print("Skipping embedding generation.")

                skipped_count += 1
                continue

            # Load embedding model only when needed.
            if embedding_generator is None:

                print("\nLoading embedding model...")

                embedding_generator = EmbeddingGenerator()

            # Process new or modified PDF.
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

    # --------------------------------------------------
    # REMOVE DELETED PDFS
    # --------------------------------------------------

    deleted_count, deletion_failed_count = (
        delete_removed_documents(
            pdf_files=pdf_files,
            manifest=manifest,
            pinecone_store=pinecone_store
        )
    )

    # --------------------------------------------------
    # FINAL SUMMARY
    # --------------------------------------------------

    print("\n" + "=" * 60)
    print("SYNCHRONIZATION SUMMARY")
    print("=" * 60)

    print("PDF files found:", len(pdf_files))
    print("New/modified PDFs processed:", processed_count)
    print("Unchanged PDFs skipped:", skipped_count)
    print("Failed ingestions:", failed_count)
    print("Deleted documents:", deleted_count)
    print("Failed deletions:", deletion_failed_count)

    print("\nSYNCHRONIZATION FINISHED")


if __name__ == "__main__":
    main()
