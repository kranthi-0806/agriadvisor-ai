
import sys
sys.path.insert(0, "backend")

from app.services.rag_service import RAGService


rag = RAGService()

questions = [
    "What are the symptoms of Brown Spot disease in rice?",
    "What are the symptoms of Bacterial Leaf Blight in rice?",
    "What chemical treatments are documented for Brown Spot?",
    "What chemical treatments are documented for Bacterial Leaf Blight?"
]

for question in questions:

    print("\n" + "=" * 70)
    print("QUESTION:", question)

    chunks = rag.retrieve_context(question)

    if not chunks:
        print("No relevant chunks found.")
        continue

    for chunk in chunks:

        print("\nDisease:", chunk["disease"])
        print("Section:", chunk["section"])
        print("Distance:", round(chunk["distance"], 4))
        print("Text:", chunk["text"][:300])
