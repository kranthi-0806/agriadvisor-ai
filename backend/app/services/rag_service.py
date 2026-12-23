
import re
import json
from pathlib import Path

from .pinecone_store import PineconeStore
from .embedding_generator import EmbeddingGenerator
from .llm_client import OpenRouterClient


PROJECT_ROOT = Path(__file__).resolve().parents[3]

PROCESSED_DIR = (
    PROJECT_ROOT / "knowledge_base" / "processed"
)

MANIFEST_FILE = PROCESSED_DIR / "ingestion_manifest.json"


SYSTEM_PROMPT = """
You are an evidence-based agricultural knowledge assistant.

Answer questions using only the retrieved agricultural knowledge.

Rules:
1. Do not invent facts or recommendations.
2. If retrieved knowledge is insufficient, clearly say so.
3. Distinguish institutional guidance from historical,
   experimental, and laboratory-only evidence.
4. Never present experimental findings as farmer-ready advice.
5. Report chemical names, formulations, concentrations,
   doses and application rates when they are present
   in the retrieved knowledge.
6. Never invent missing pesticide doses or instructions.
7. Tie every reported rate to its specific source date,
   formulation and evidence level.
8. Do not describe historical or experimental rates as
   currently approved or universally recommended.
9. Explain answers in simple language.
10. Do not mention PDF filenames, page numbers, document
    names, citations, internal metadata or source links.
11. Do not use outside knowledge to fill gaps.
12. Never say that no chemical is documented when the
    retrieved knowledge explicitly names chemicals.
13. Do not mix information belonging to different diseases.
14. Answer about the disease identified in the user's question.
"""


class RAGService:

    def __init__(self):

        self.embedding_generator = EmbeddingGenerator()

        self.vector_store = PineconeStore()

        self.llm = OpenRouterClient()

    # --------------------------------------------------
    # LOAD INGESTION MANIFEST
    # --------------------------------------------------

    def load_manifest(self):

        if not MANIFEST_FILE.exists():
            return {}

        with open(
            MANIFEST_FILE,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    # --------------------------------------------------
    # BUILD SEARCH QUERY
    # --------------------------------------------------

    def build_search_query(
        self,
        question: str,
        conversation_history: list[dict]
    ) -> str:

        if not conversation_history:
            return question

        history_text = "\n".join(
            f"{message['role']}: {message['content']}"
            for message in conversation_history[-6:]
        )

        prompt = f"""
Given the conversation history and the latest question,
rewrite the latest question as a standalone search query.

Rules:
- Resolve references such as it, its, they, and them.
- Preserve the user's actual intent.
- Preserve the disease name when it is present in the conversation.
- Do not answer the question.
- Do not add facts that are not present in the conversation.
- Return only the standalone search query.

CONVERSATION:
{history_text}

LATEST QUESTION:
{question}

STANDALONE SEARCH QUERY:
"""

        search_query = self.llm.generate_answer(
            system_prompt=(
                "You rewrite follow-up questions into standalone "
                "search queries. Never answer the question."
            ),
            user_prompt=prompt
        )

        return search_query.strip()

    # --------------------------------------------------
    # IDENTIFY RELEVANT DISEASE DOCUMENTS
    # --------------------------------------------------

    def identify_relevant_documents(self, question: str):

        manifest = self.load_manifest()

        document_ids = list(manifest.keys())

        question_words = set(
            re.findall(r"[a-z0-9]+", question.lower())
        )

        ignored_words = {
            "rice",
            "verified",
            "knowledge",
            "base",
            "document",
            "disease",
            "the",
            "of",
            "in",
            "and"
        }

        matched_documents = []

        for document_id in document_ids:

            disease_words = [
                word
                for word in document_id.lower().split("_")
                if word not in ignored_words
            ]

            if not disease_words:
                continue

            if all(
                word in question_words
                for word in disease_words
            ):
                matched_documents.append(document_id)

        if not matched_documents:
            return None

        longest_match = max(
            len(document_id.split("_"))
            for document_id in matched_documents
        )

        matched_documents = [
            document_id
            for document_id in matched_documents
            if len(document_id.split("_")) == longest_match
        ]

        return matched_documents

    # --------------------------------------------------
    # GET DISEASE LABEL
    # --------------------------------------------------

    def get_document_label(self, document_id: str):

        ignored_words = {
            "rice",
            "verified",
            "knowledge",
            "base"
        }

        words = [
            word
            for word in document_id.split("_")
            if word not in ignored_words
        ]

        return " ".join(words).title()

    # --------------------------------------------------
    # LOAD PROCESSED CHUNKS FOR A DOCUMENT
    # --------------------------------------------------

    def load_processed_chunks(self, document_id: str):

        chunks_file = (
            PROCESSED_DIR /
            f"{document_id}_chunks.json"
        )

        if not chunks_file.exists():
            raise FileNotFoundError(
                f"Processed chunks not found: {chunks_file}"
            )

        with open(
            chunks_file,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    # --------------------------------------------------
    # RETRIEVE RELEVANT AGRICULTURAL KNOWLEDGE
    # --------------------------------------------------

    def retrieve_context(self, question, top_k=8):

        question_lower = question.lower()

        chemical_keywords = [

            # General chemical-related terms
            "chemical",
            "chemicals",
            "fungicide",
            "fungicides",
            "pesticide",
            "pesticides",
            "antibiotic",
            "antibiotics",
            "bactericide",
            "bactericides",
            "spray",
            "dose",
            "dosage",
            "medicine",
            "treatment",
            "active ingredient",
            "application rate",
            "concentration",
            "formulation",

            # Chemical names in the knowledge base
            "propiconazole",
            "carbendazim",
            "mancozeb",
            "tebuconazole",
            "difenoconazole",
            "isoprothiolane",
            "kasugamycin",
            "kitazin",
            "propineb",
            "thifluzamide",
            "iprodione",
            "azoxystrobin",
            "trifloxystrobin",
            "streptomycin",
            "tetracycline",
            "copper hydroxide",
            "copper oxychloride",

            # Follow-up and comparison terms
            "alternative",
            "instead",
            "substitute",
            "replace"
        ]

        is_chemical_question = any(
            keyword in question_lower
            for keyword in chemical_keywords
        )

        # Identify the disease document dynamically.
        matching_documents = self.identify_relevant_documents(
            question
        )

        # --------------------------------------------------
        # CREATE SEARCH QUERY
        # --------------------------------------------------

        if is_chemical_question:

            search_query = (
                "Rice disease chemical management and treatments. "
                "Fungicides, pesticides, antibiotics, bactericides, "
                "active ingredients, product formulations, "
                "concentrations, doses, application rates, "
                "institutional advisories, historical recommendations, "
                "experimental treatments and evidence levels. "
                + question
            )

            search_top_k = 24
            max_distance = 0.80

        else:

            search_query = question
            search_top_k = top_k
            max_distance = 0.65

        query_embedding = (
            self.embedding_generator.generate_query_embedding(
                search_query
            )
        )

        # --------------------------------------------------
        # CREATE DISEASE FILTER
        # --------------------------------------------------

        document_filter = None

        if matching_documents:

            if len(matching_documents) == 1:

                document_filter = {
                    "document_id": matching_documents[0]
                }

            else:

                document_filter = {
                    "document_id": {
                        "$in": matching_documents
                    }
                }

        # --------------------------------------------------
        # SEMANTIC SEARCH USING PINECONE
        # --------------------------------------------------

        results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=search_top_k,
            where=document_filter
        )

        semantic_chunks = []

        # Pinecone returns matches.
        # Pinecone cosine score is higher for more similar results.
        #
        # Chroma cosine distance = 1 - cosine similarity.
        # Therefore, convert the Pinecone score into the
        # equivalent distance for the existing thresholds.

        for match in results.matches:

            metadata = match.metadata or {}

            score = match.score

            if score is None:
                continue

            distance = 1 - score

            section = metadata.get("section", "")
            document_id = metadata.get("document_id", "")

            # Exclude reference sections.
            if "references" in section.lower():
                continue

            # Exclude introduction sections.
            if section.strip().lower() == "introduction":
                continue

            if distance > max_distance:
                continue

            semantic_chunks.append({

                "document_id": document_id,

                "document_name": metadata.get(
                    "document_name", ""
                ),

                "disease": self.get_document_label(
                    document_id
                ),

                "section": section,

                "text": metadata.get("text", ""),

                "distance": distance,

                "is_direct": False
            })

        # --------------------------------------------------
        # NON-CHEMICAL QUESTIONS
        # --------------------------------------------------

        if not is_chemical_question or not matching_documents:

            semantic_chunks.sort(
                key=lambda chunk: chunk["distance"]
            )

            return semantic_chunks[:5]

        # --------------------------------------------------
        # DIRECTLY RETRIEVE CHEMICAL SECTIONS
        # --------------------------------------------------
        #
        # Pinecone does not provide ChromaDB's collection.get()
        # behavior for retrieving all document chunks.
        #
        # The ingestion process already saves the original
        # processed chunks as JSON files.
        #
        # We use those files to retrieve chemical sections
        # directly for the identified disease.
        # --------------------------------------------------

        direct_chunks = []

        for document_id in matching_documents:

            document_chunks = self.load_processed_chunks(
                document_id
            )

            for chunk in document_chunks:

                section = chunk.get("section", "")
                section_lower = section.lower()

                if "references" in section_lower:
                    continue

                if "chemical management" in section_lower:

                    priority = 0

                elif "seed treatment" in section_lower:

                    priority = 1

                elif (
                    "chemical advice" in section_lower
                    or "chemical" in section_lower
                    or "safety" in section_lower
                    or "evidence notes" in section_lower
                ):

                    priority = 2

                else:
                    continue

                direct_chunks.append({

                    "document_id": document_id,

                    "document_name": chunk.get(
                        "document_name", ""
                    ),

                    "disease": self.get_document_label(
                        document_id
                    ),

                    "section": section,

                    "text": chunk.get("text", ""),

                    "distance": None,

                    "is_direct": True,

                    "priority": priority
                })

        # --------------------------------------------------
        # COMBINE DIRECT AND SEMANTIC RESULTS
        # --------------------------------------------------

        combined_chunks = []

        seen_chunks = set()

        for chunk in direct_chunks + semantic_chunks:

            key = (
                chunk["document_id"],
                chunk["section"],
                chunk["text"]
            )

            if key in seen_chunks:
                continue

            seen_chunks.add(key)

            section = chunk["section"].lower()

            if "chemical management" in section:

                priority = 0

            elif "seed treatment" in section:

                priority = 1

            elif (
                "chemical advice" in section
                or "chemical" in section
                or "safety" in section
                or "evidence notes" in section
            ):

                priority = 2

            else:

                priority = 3

            chunk["priority"] = priority

            combined_chunks.append(chunk)

        # --------------------------------------------------
        # FINAL RANKING
        # --------------------------------------------------

        combined_chunks.sort(
            key=lambda chunk: (
                chunk["priority"],
                0 if chunk["is_direct"] else 1,
                (
                    chunk["distance"]
                    if chunk["distance"] is not None
                    else 1.0
                )
            )
        )

        return combined_chunks[:8]

    # --------------------------------------------------
    # HANDLE SMALL TALK
    # --------------------------------------------------

    def handle_small_talk(self, question: str) -> str | None:

        message = question.lower().strip()
        message = message.rstrip("!.,? ")

        greetings = {
            "hi",
            "hello",
            "hey",
            "good morning",
            "good afternoon",
            "good evening",
        }

        if message in greetings:

            return (
                "Hello! Welcome to AgriAdvisor AI. "
                "How can I help you with rice cultivation, "
                "diseases, or pest management today?"
            )

        if message in {"how are you", "how are you doing"}:

            return (
                "I'm doing well! I'm ready to help you with "
                "rice diseases, insect pests, and crop management. "
                "What would you like to know?"
            )

        if message in {
            "thanks",
            "thank you",
            "thank you so much"
        }:

            return (
                "You're welcome! Feel free to ask me "
                "any other agricultural questions."
            )

        if message in {
            "what can you do",
            "what can you help me with",
            "what can i ask you",
        }:

            return (
                "I can help with rice diseases, symptoms, "
                "insect pests, prevention, and management. "
                "My currently verified knowledge is limited "
                "to the agricultural documents added to my "
                "knowledge base. More rice-related topics "
                "will become available as verified documents "
                "are added."
            )

        return None

    # --------------------------------------------------
    # GENERATE FINAL ANSWER
    # --------------------------------------------------

    def answer_question(
        self,
        question: str,
        conversation_history: list[dict] | None = None
    ) -> str:

        if conversation_history is None:
            conversation_history = []

        # Step 1: Handle greetings and simple conversation.
        small_talk_response = self.handle_small_talk(question)

        if small_talk_response:
            return small_talk_response

        # Step 2: Understand follow-up questions.
        search_query = self.build_search_query(
            question,
            conversation_history
        )

        # Step 3: Retrieve agricultural knowledge.
        relevant_chunks = self.retrieve_context(search_query)

        if not relevant_chunks:

            return (
                "I don't have enough verified information in my "
                "knowledge base to answer that accurately."
            )

        # Step 4: Prepare retrieved knowledge.
        context_parts = []

        for chunk in relevant_chunks:

            context_parts.append(
                f"Disease: {chunk['disease']}\n"
                f"Section: {chunk['section']}\n"
                f"Information: {chunk['text']}"
            )

        context = "\n\n".join(context_parts)

        # Step 5: Prepare conversation history.
        history_text = "\n".join(
            f"{message['role']}: {message['content']}"
            for message in conversation_history[-6:]
        )

        if not history_text:
            history_text = "No previous conversation."

        # Step 6: Generate the final answer.
        user_prompt = f"""
PREVIOUS CONVERSATION:
{history_text}

CURRENT USER QUESTION:
{question}

RETRIEVED AGRICULTURAL KNOWLEDGE:
{context}

Answer the current question using the retrieved knowledge.

Important disease rules:
- Identify which disease the retrieved information describes.
- Do not mix information from different diseases.
- If the retrieved information does not match the disease
  asked about, explain that the available information is
  insufficient.
- Do not invent disease symptoms, causes or treatments.

For chemical-treatment questions:
- List documented chemical names and formulations.
- Report exact rates and water volumes when available.
- Separate institutional advisories from historical evidence.
- Separate experimental results from practical advisories.
- Clearly identify missing dose or application details.
- Never turn experimental findings into farmer instructions.
- Do not claim that a historical rate is currently approved.

Use previous conversation only to understand context.
Do not treat previous chatbot answers as verified evidence.

If the retrieved knowledge does not support the answer,
clearly explain what information is missing.

Do not reveal internal document identifiers or filenames.
"""

        return self.llm.generate_answer(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt
        )
