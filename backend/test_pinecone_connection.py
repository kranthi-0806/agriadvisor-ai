
from pathlib import Path
from dotenv import load_dotenv

from app.services.pinecone_store import PineconeStore
from app.services.embedding_generator import EmbeddingGenerator


# Load backend environment variables.
BACKEND_DIR = Path(__file__).resolve().parent
load_dotenv(BACKEND_DIR / ".env")


# Initialize services.
store = PineconeStore()
embedding_generator = EmbeddingGenerator()


# Create one sample knowledge chunk.
chunks = [
    {
        "document_id": "pinecone_test",
        "document_name": "Pinecone Test Document",
        "chunk_id": 1,
        "text": "Brown Spot is a fungal disease affecting rice plants.",
        "section": "Test Section",
        "page_numbers": [1]
    }
]


# Generate embedding.
texts = [chunk["text"] for chunk in chunks]

embeddings = embedding_generator.generate_embeddings(texts)


# Store vector in Pinecone.
stored_count = store.store_chunks(chunks, embeddings)

print("\nStored vectors:", stored_count)


# Generate query embedding.
query = "What is Brown Spot disease in rice?"

query_embedding = embedding_generator.generate_query_embedding(query)


# Search Pinecone.
results = store.search(
    query_embedding=query_embedding,
    top_k=1,
    where={"document_id": "pinecone_test"}
)


# Display search results.
print("\nSearch Results:")

for match in results.matches:

    print("ID:", match.id)
    print("Score:", match.score)
    print("Text:", match.metadata["text"])
    print("Document:", match.metadata["document_id"])
    print("Section:", match.metadata["section"])
