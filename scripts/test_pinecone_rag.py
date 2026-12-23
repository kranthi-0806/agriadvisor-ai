
import sys
from pathlib import Path
from dotenv import load_dotenv

# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Add project root to Python import path
sys.path.insert(0, str(PROJECT_ROOT))

# Load environment variables
load_dotenv(PROJECT_ROOT / "backend" / ".env")

from backend.app.services.rag_service import RAGService


def main():

    print("=" * 60)
    print("AGRIADVISOR AI - PINECONE RETRIEVAL TEST")
    print("=" * 60)

    rag = RAGService()

    questions = [
        "What are the symptoms of Brown Spot disease in rice?",
        "What are the favorable conditions for Bacterial Leaf Blight?"
    ]

    for question in questions:

        print("\n" + "=" * 60)
        print("QUESTION:", question)
        print("=" * 60)

        chunks = rag.retrieve_context(question)

        print("\nRetrieved chunks:", len(chunks))

        for index, chunk in enumerate(chunks, start=1):

            print("\nCHUNK:", index)
            print("Disease:", chunk["disease"])
            print("Section:", chunk["section"])
            print("Distance:", chunk["distance"])
            print("Direct:", chunk["is_direct"])
            print("Text:", chunk["text"][:300])


if __name__ == "__main__":
    main()
