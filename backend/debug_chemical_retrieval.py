
import sys
sys.path.insert(0, "backend")

from app.services.rag_service import RAGService


rag = RAGService()

questions = [
    "What chemical treatments are documented for Brown Spot?",
    "What chemical treatments are documented for Bacterial Leaf Blight?"
]

for question in questions:

    print("\n" + "=" * 80)
    print("QUESTION:", question)

    matching_documents = rag.identify_relevant_documents(question)

    search_query = (
        "Rice disease chemical management and treatments. "
        "Fungicides, pesticides, active ingredients, "
        "product formulations, concentrations, doses, "
        "application rates, water volumes, institutional "
        "advisories, historical recommendations, "
        "experimental treatments and evidence levels. "
        + question
    )

    query_embedding = (
        rag.embedding_generator.generate_query_embedding(
            search_query
        )
    )

    document_filter = None

    if matching_documents:
        document_filter = {
            "document_id": matching_documents[0]
        }

    results = rag.vector_store.search(
        query_embedding,
        top_k=24,
        where=document_filter
    )

    for i, document in enumerate(results["documents"][0]):

        metadata = results["metadatas"][0][i]
        distance = results["distances"][0][i]

        print("\n" + "-" * 60)
        print("Distance:", round(distance, 4))
        print("Section:", metadata.get("section"))
        print("Document:", metadata.get("document_id"))
        print("Text:", document[:500])
