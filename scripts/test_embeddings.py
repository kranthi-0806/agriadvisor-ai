
import json
import numpy as np
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.services.embedding_generator import EmbeddingGenerator


# File locations
CHUNKS_FILE = (
    PROJECT_ROOT
    / "knowledge_base"
    / "processed"
    / "brown_spot_chunks.json"
)

OUTPUT_FILE = (
    PROJECT_ROOT
    / "knowledge_base"
    / "processed"
    / "brown_spot_embeddings.npy"
)


# 1. Load processed chunks
with open(CHUNKS_FILE, "r", encoding="utf-8") as file:
    chunks = json.load(file)


texts = [chunk["text"] for chunk in chunks]

print("Total chunks:", len(texts))


# 2. Load embedding model
generator = EmbeddingGenerator()


# 3. Generate embeddings
embeddings = generator.generate_embeddings(texts)


# 4. Save embeddings
np.save(OUTPUT_FILE, embeddings)


# 5. Display results
print("\nEmbedding generation completed!")
print("Embedding shape:", embeddings.shape)
print("Vector dimensions:", embeddings.shape[1])
print("Saved file:", OUTPUT_FILE)


# 6. Verify vector normalization
print(
    "First vector norm:",
    np.linalg.norm(embeddings[0])
)
