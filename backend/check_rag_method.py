
import sys
import inspect

sys.path.insert(0, "backend")

from app.services.rag_service import RAGService

print("=" * 70)
print("ACTIVE RETRIEVE_CONTEXT METHOD")
print("=" * 70)

print(inspect.getsource(RAGService.retrieve_context))

print("\n" + "=" * 70)
print("DOCUMENT MATCHING")
print("=" * 70)

rag = RAGService()

questions = [
    "What chemical treatments are documented for Brown Spot?",
    "What chemical treatments are documented for Bacterial Leaf Blight?"
]

for question in questions:

    print("\nQuestion:", question)

    print(
        "Matched documents:",
        rag.identify_relevant_documents(question)
    )
