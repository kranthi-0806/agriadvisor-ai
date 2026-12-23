
import sys
sys.path.insert(0, "backend")

from app.services.rag_service import RAGService


rag = RAGService()

documents = [
    "brown_spot_rice",
    "rice_bacterial_leaf_blight_verified_knowledge_base"
]

keywords = [
    "chemical",
    "fungicide",
    "pesticide",
    "antibiotic",
    "bactericide",
    "treatment",
    "management",
    "control"
]

for document_id in documents:

    print("\n" + "=" * 90)
    print("DOCUMENT:", document_id)

    results = rag.vector_store.collection.get(
        where={"document_id": document_id},
        include=["documents", "metadatas"]
    )

    matches = []

    for metadata, text in zip(
        results["metadatas"],
        results["documents"]
    ):

        section = metadata.get("section", "")

        if any(
            keyword in section.lower()
            for keyword in keywords
        ):
            matches.append((section, text))

    if not matches:
        print("No matching management sections found.")
        continue

    for section, text in matches:

        print("\n" + "-" * 70)
        print("SECTION:", section)
        print("TEXT:", text[:1000])
