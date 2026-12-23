
import sys
import json
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / "backend" / ".env")

from backend.app.services.disease_information_service import (
    DiseaseInformationService
)


def check_processed_chunks(document_id):

    file_path = (
        PROJECT_ROOT
        / "knowledge_base"
        / "processed"
        / f"{document_id}_chunks.json"
    )

    with open(file_path, "r", encoding="utf-8") as file:
        original_chunks = json.load(file)

    excluded_chunks = [
        chunk for chunk in original_chunks
        if "references" in chunk.get("section", "").lower()
    ]

    print("\nOriginal processed chunks:", len(original_chunks))
    print("Reference chunks:", len(excluded_chunks))

    for chunk in excluded_chunks:
        print("Excluded section:", chunk["section"])

    return len(original_chunks), len(excluded_chunks)


def main():

    print("=" * 60)
    print("DISEASE INFORMATION - PINECONE RETRIEVAL TEST")
    print("=" * 60)

    service = DiseaseInformationService()

    diseases = [
        {
            "name": "Brown Spot",
            "document_id": "brown_spot_rice",
            "expected_chunks": 24
        },
        {
            "name": "Bacterial Leaf Blight",
            "document_id": "rice_bacterial_leaf_blight_verified_knowledge_base",
            "expected_chunks": 66
        }
    ]

    for disease in diseases:

        print("\n" + "=" * 60)
        print("DISEASE:", disease["name"])
        print("=" * 60)

        original_count, reference_count = check_processed_chunks(
            disease["document_id"]
        )

        chunks = service.retrieve_disease_knowledge(
            disease["document_id"]
        )

        print("\nExpected uploaded chunks:", disease["expected_chunks"])
        print("Original processed chunks:", original_count)
        print("Reference chunks:", reference_count)
        print("Expected after reference filtering:",
              original_count - reference_count)
        print("Actually retrieved chunks:", len(chunks))

        if len(chunks) == original_count - reference_count:
            print("\nRESULT: PASS")
        else:
            print("\nRESULT: CHECK REQUIRED")


if __name__ == "__main__":
    main()
