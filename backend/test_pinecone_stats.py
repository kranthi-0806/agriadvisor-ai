
import os
from pathlib import Path
from dotenv import load_dotenv
from pinecone import Pinecone

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / "backend" / ".env")

pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))

index = pc.Index(
    os.getenv("PINECONE_INDEX_NAME")
)

stats = index.describe_index_stats()

print("Pinecone Index Statistics")
print("-------------------------")
print("Total vectors:", stats.total_vector_count)
print("Namespaces:", stats.namespaces)
