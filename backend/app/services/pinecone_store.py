
import os

from pinecone import Pinecone


class PineconeStore:

    def __init__(self, index_name: str = None):

        api_key = os.getenv("PINECONE_API_KEY")

        if not api_key:
            raise ValueError(
                "PINECONE_API_KEY is not configured."
            )

        self.pc = Pinecone(api_key=api_key)

        self.index_name = (
            index_name
            or os.getenv(
                "PINECONE_INDEX_NAME",
                "agriadvisor-vectors"
            )
        )

        self.index = self.pc.Index(self.index_name)

    def store_chunks(self, chunks, embeddings):

        if len(chunks) != len(embeddings):
            raise ValueError(
                "Number of chunks and embeddings must match."
            )

        vectors = []

        for chunk, embedding in zip(chunks, embeddings):

            vector_id = (
                f"{chunk['document_id']}_{chunk['chunk_id']}"
            )

            metadata = {
                "document_id": chunk["document_id"],
                "document_name": chunk["document_name"],
                "chunk_id": int(chunk["chunk_id"]),
                "section": chunk["section"],
                "page_numbers": ",".join(
                    str(page)
                    for page in chunk["page_numbers"]
                ),
                "text": chunk["text"]
            }

            vectors.append({
                "id": vector_id,
                "values": embedding.tolist(),
                "metadata": metadata
            })

        batch_size = 100

        for start in range(0, len(vectors), batch_size):

            batch = vectors[start:start + batch_size]

            self.index.upsert(
                vectors=batch
            )

        return len(vectors)

    def search(
        self,
        query_embedding,
        top_k=3,
        where=None
    ):

        search_options = {
            "vector": query_embedding.tolist(),
            "top_k": top_k,
            "include_metadata": True
        }

        if where is not None:
            search_options["filter"] = where

        results = self.index.query(
            **search_options
        )

        return results

    def delete_document(self, document_id: str):

        self.index.delete(
            filter={
                "document_id": document_id
            }
        )

        return True
