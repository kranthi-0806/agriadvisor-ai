
import re
import json
from pathlib import Path

from .pinecone_store import PineconeStore
from .embedding_generator import EmbeddingGenerator
from .llm_client import OpenRouterClient


PROJECT_ROOT = Path(__file__).resolve().parents[3]
PROCESSED_DIR = PROJECT_ROOT / "knowledge_base" / "processed"
MANIFEST_FILE = PROCESSED_DIR / "ingestion_manifest.json"

DEBUG_RAG = True


SYSTEM_PROMPT = """
You are AgriAdvisor AI, an agricultural assistant specializing
in rice cultivation and rice diseases.

Use only the retrieved agricultural knowledge.

RESPONSE STYLE:
- Answer the exact question directly.
- Use simple language.
- Keep simple answers to 2-5 sentences.
- Use bullets for multiple recommendations or steps.
- Avoid unnecessary background and repetition.
- Do not add an unnecessary conclusion.
- Use a short disease heading when relevant.

ACCURACY:
- Never invent facts, doses, or recommendations.
- Do not mix information from different diseases.
- Do not use outside knowledge.
- If evidence is insufficient, say so clearly.
- Do not mention PDF names, page numbers, or internal metadata.

CHEMICAL RECOMMENDATIONS:
- For ordinary chemical questions, use the latest dated
  institutional advisory supplied in the retrieved context.
- Give the chemical name, formulation, dose, water quantity,
  and advisory date only when available.
- Do not add historical or experimental rates to ordinary
  farmer recommendations.
- For comparison questions, compare the latest and previous
  institutional advisories when both are available.
- Keep each advisory's formulation, dose, and date separate.
- For historical questions, report older institutional
  recommendations and clearly label their dates.
- For experimental questions, clearly identify study results
  as experimental, not farmer-ready recommendations.
- Do not resolve conflicting recommendations by guessing.
- Never claim that a source-specific rate is currently registered
  or approved.
- Never invent missing application instructions.
- Keep essential pesticide safety warnings brief.

FORMATTING:
- Highlight the main recommendation.
- Use bullets for chemical names and doses.
- Keep safety advice in a short separate paragraph.
- Do not create unnecessary sections.

Accuracy and safety are more important than brevity.
"""


class RAGService:

    def __init__(self):
        self.embedding_generator = EmbeddingGenerator()
        self.vector_store = PineconeStore()
        self.llm = OpenRouterClient()

    # --------------------------------------------------
    # DEBUG
    # --------------------------------------------------

    def debug(self, *values):

        if DEBUG_RAG:
            print("[RAG DEBUG]", *values, flush=True)

    # --------------------------------------------------
    # LOAD MANIFEST
    # --------------------------------------------------

    def load_manifest(self):

        if not MANIFEST_FILE.exists():
            return {}

        with open(MANIFEST_FILE, "r", encoding="utf-8") as file:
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
Rewrite the latest question as a standalone search query.

Rules:
- Resolve references such as it, its, they, and them.
- Preserve the disease name from the conversation.
- Preserve the user's actual intent.
- Preserve words such as latest, previous, historical,
  experimental, compare, and dose.
- Do not answer the question.
- Do not add facts.
- Return only the standalone query.

CONVERSATION:
{history_text}

LATEST QUESTION:
{question}

STANDALONE SEARCH QUERY:
"""

        try:

            result = self.llm.generate_answer(
                system_prompt=(
                    "Rewrite follow-up questions as standalone "
                    "search queries. Do not answer them."
                ),
                user_prompt=prompt
            )

            result = result.strip()

            return result if result else question

        except Exception as error:

            self.debug("Query rewriting failed:", error)

            return question

    # --------------------------------------------------
    # IDENTIFY DISEASE DOCUMENTS
    # --------------------------------------------------

    def identify_relevant_documents(self, question: str):

        manifest = self.load_manifest()

        question_words = set(
            re.findall(r"[a-z0-9]+", question.lower())
        )

        ignored_words = {
            "rice", "verified", "knowledge", "base",
            "document", "disease", "the", "of", "in", "and"
        }

        matched_documents = []

        for document_id in manifest.keys():

            disease_words = [
                word
                for word in document_id.lower().split("_")
                if word not in ignored_words
            ]

            if not disease_words:
                continue

            if all(word in question_words for word in disease_words):
                matched_documents.append(document_id)

        if not matched_documents:
            return None

        longest_match = max(
            len(document_id.split("_"))
            for document_id in matched_documents
        )

        return [
            document_id
            for document_id in matched_documents
            if len(document_id.split("_")) == longest_match
        ]

    # --------------------------------------------------
    # IDENTIFY MOST RECENT DISEASE IN HISTORY
    # --------------------------------------------------

    def identify_latest_disease_from_history(
        self,
        conversation_history: str
    ):

        manifest = self.load_manifest()

        latest_match = None
        latest_position = -1

        for document_id in manifest.keys():

            ignored_words = {
                "rice", "verified", "knowledge",
                "base", "document", "disease"
            }

            disease_words = [
                word
                for word in document_id.lower().split("_")
                if word not in ignored_words
            ]

            if not disease_words:
                continue

            # Find the most recent occurrence of every disease word.
            pattern = r"\b" + r"\s+".join(
                re.escape(word) for word in disease_words
            ) + r"\b"

            matches = list(
                re.finditer(pattern, conversation_history.lower())
            )

            if not matches:
                continue

            position = matches[-1].start()

            if position > latest_position:
                latest_position = position
                latest_match = document_id

        if latest_match:
            return [latest_match]

        return None

    # --------------------------------------------------
    # DOCUMENT LABEL
    # --------------------------------------------------

    def get_document_label(self, document_id: str):

        ignored_words = {
            "rice", "verified", "knowledge", "base"
        }

        words = [
            word
            for word in document_id.split("_")
            if word not in ignored_words
        ]

        return " ".join(words).title()

    # --------------------------------------------------
    # LOAD PROCESSED CHUNKS
    # --------------------------------------------------

    def load_processed_chunks(self, document_id: str):

        chunks_file = (
            PROCESSED_DIR / f"{document_id}_chunks.json"
        )

        if not chunks_file.exists():
            raise FileNotFoundError(
                f"Processed chunks not found: {chunks_file}"
            )

        with open(chunks_file, "r", encoding="utf-8") as file:
            return json.load(file)

    # --------------------------------------------------
    # QUESTION CLASSIFICATION
    # --------------------------------------------------

    def is_chemical_question(self, question: str) -> bool:

        keywords = {
            "chemical", "chemicals",
            "fungicide", "fungicides",
            "pesticide", "pesticides",
            "bactericide", "bactericides",
            "antibiotic", "antibiotics",
            "spray", "dose", "dosage",
            "medicine", "formulation",
            "concentration", "active ingredient",
            "application rate", "chemical treatment",
            "chemical control", "chemical management",
            "recommended rate", "recommended dose",
            "alternative", "substitute",
            "propiconazole", "carbendazim", "mancozeb",
            "tebuconazole", "difenoconazole",
            "isoprothiolane", "kasugamycin", "kitazin",
            "propineb", "thifluzamide", "iprodione",
            "azoxystrobin", "trifloxystrobin",
            "streptomycin", "tetracycline",
            "copper hydroxide", "copper oxychloride"
        }

        question_lower = question.lower()

        return any(
            keyword in question_lower
            for keyword in keywords
        )

    def is_management_question(self, question: str) -> bool:

        keywords = {
            "management", "manage", "control",
            "prevent", "prevention", "treatment",
            "remedy", "remedies", "reduce",
            "avoid", "protection"
        }

        question_lower = question.lower()

        return any(
            keyword in question_lower
            for keyword in keywords
        )

    def is_comparison_question(self, question: str) -> bool:

        keywords = {
            "compare",
            "comparison",
            "difference",
            "differences",
            "latest and previous",
            "latest versus previous",
            "current and previous",
            "current versus previous",
            "latest vs previous",
            "previous and latest"
        }

        question_lower = question.lower()

        return any(
            keyword in question_lower
            for keyword in keywords
        )

    def wants_historical_or_experimental(
        self,
        question: str
    ) -> bool:

        keywords = {
            "historical", "history",
            "old recommendation", "older recommendation",
            "previous advisory", "past advisory",
            "experimental", "experiment",
            "research trial", "field trial",
            "laboratory", "greenhouse",
            "research result", "trial result"
        }

        question_lower = question.lower()

        return any(
            keyword in question_lower
            for keyword in keywords
        )

    # --------------------------------------------------
    # EXTRACT DATED INSTITUTIONAL ADVISORIES
    # --------------------------------------------------

    def extract_dated_institutional_advisories(
        self,
        text: str
    ) -> list[dict]:

        institution_pattern = re.compile(
            r"\b(?:ICAR(?:\s*[-–—]\s*NRRI)?|"
            r"TNAU|IRRI|KVK|ANGRAU|PJTAU|NIPHM|SAU)\b",
            re.IGNORECASE
        )

        date_pattern = re.compile(
            r"\b(January|February|March|April|May|June|"
            r"July|August|September|October|November|December)"
            r"\s+(20\d{2})\b",
            re.IGNORECASE
        )

        months = {
            "january": 1,
            "february": 2,
            "march": 3,
            "april": 4,
            "may": 5,
            "june": 6,
            "july": 7,
            "august": 8,
            "september": 9,
            "october": 10,
            "november": 11,
            "december": 12
        }

        matches = list(
            institution_pattern.finditer(text)
        )

        dated_segments = []

        for index, match in enumerate(matches):

            start = match.start()

            if index + 1 < len(matches):
                end = matches[index + 1].start()
            else:
                end = len(text)

            segment = text[start:end].strip()

            date_match = date_pattern.search(segment[:400])

            if not date_match:
                continue

            month = months[date_match.group(1).lower()]
            year = int(date_match.group(2))

            dated_segments.append({
                "date": (year, month),
                "date_label": (
                    f"{date_match.group(1).title()} {year}"
                ),
                "text": segment
            })

        dated_segments.sort(
            key=lambda item: item["date"],
            reverse=True
        )

        return dated_segments

    # --------------------------------------------------
    # SELECT CHEMICAL EVIDENCE
    # --------------------------------------------------

    def select_chemical_evidence(
        self,
        chunk_text: str,
        question: str
    ) -> list[str]:

        advisories = (
            self.extract_dated_institutional_advisories(
                chunk_text
            )
        )

        if not advisories:

            self.debug(
                "No dated institutional advisory found "
                "in chemical section."
            )

            return []

        comparison_request = self.is_comparison_question(question)

        historical_request = (
            self.wants_historical_or_experimental(question)
        )

        # Comparison: latest and previous dated advisories.
        if comparison_request:

            return [
                item["text"]
                for item in advisories[:2]
            ]

        # Historical: older dated advisories only.
        if historical_request:

            return [
                item["text"]
                for item in advisories[1:]
            ]

        # Ordinary chemical question: latest advisory only.
        return [
            advisories[0]["text"]
        ]

    # --------------------------------------------------
    # RETRIEVE RELEVANT KNOWLEDGE
    # --------------------------------------------------

    def retrieve_context(
        self,
        question: str,
        top_k: int = 8,
        context_question: str = ""
    ):

        chemical_question = self.is_chemical_question(question)

        management_question = self.is_management_question(question)

        comparison_request = self.is_comparison_question(question)

        historical_request = (
            self.wants_historical_or_experimental(question)
        )

        # IMPORTANT:
        # First identify the disease from the current question.
        # Do not allow older conversation messages to override it.

        matching_documents = (
            self.identify_relevant_documents(question)
        )

        # Use conversation history only for follow-up questions
        # that do not explicitly name a disease.

        if not matching_documents and context_question:

            matching_documents = (
                self.identify_latest_disease_from_history(
                    context_question
                )
            )

        self.debug("Question:", question)
        self.debug("Chemical question:", chemical_question)
        self.debug("Management question:", management_question)
        self.debug("Comparison question:", comparison_request)
        self.debug("Historical request:", historical_request)
        self.debug("Matching documents:", matching_documents)

        # --------------------------------------------------
        # BUILD VECTOR SEARCH QUERY
        # --------------------------------------------------

        if chemical_question:

            search_query = (
                "Rice disease chemical management, institutional "
                "advisories, pesticide formulations, doses, "
                "application rates and chemical treatment evidence. "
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
        # DISEASE FILTER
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
        # PINECONE SEARCH
        # --------------------------------------------------

        results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=search_top_k,
            where=document_filter
        )

        self.debug(
            "Pinecone matches:",
            len(results.matches)
        )

        semantic_chunks = []

        for match in results.matches:

            metadata = match.metadata or {}

            if match.score is None:
                continue

            distance = 1 - match.score

            section = metadata.get("section", "")
            document_id = metadata.get("document_id", "")
            chunk_text = metadata.get("text", "")

            if "references" in section.lower():
                continue

            if distance > max_distance:
                continue

            semantic_chunks.append({
                "document_id": document_id,
                "document_name": metadata.get(
                    "document_name", ""
                ),
                "disease": self.get_document_label(document_id),
                "section": section,
                "text": chunk_text,
                "distance": distance,
                "is_direct": False
            })

        semantic_chunks.sort(
            key=lambda chunk: chunk["distance"]
        )

        # --------------------------------------------------
        # DISEASE NOT IDENTIFIED
        # --------------------------------------------------

        if not matching_documents:

            self.debug(
                "No disease document identified. "
                "Using semantic retrieval."
            )

            return semantic_chunks[:5]

        # --------------------------------------------------
        # DIRECT SECTION RETRIEVAL
        # --------------------------------------------------

        direct_chunks = []

        for document_id in matching_documents:

            try:

                document_chunks = self.load_processed_chunks(
                    document_id
                )

            except FileNotFoundError as error:

                self.debug(error)

                continue

            self.debug(
                "Loaded document chunks:",
                document_id,
                len(document_chunks)
            )

            for chunk in document_chunks:

                section = chunk.get("section", "")
                section_lower = section.lower()
                chunk_text = chunk.get("text", "")

                if "references" in section_lower:
                    continue

                # ------------------------------------------
                # CHEMICAL QUESTIONS
                # ------------------------------------------

                if chemical_question:

                    if "chemical management" not in section_lower:
                        continue

                    selected_texts = (
                        self.select_chemical_evidence(
                            chunk_text,
                            question
                        )
                    )

                    for selected_text in selected_texts:

                        direct_chunks.append({
                            "document_id": document_id,
                            "document_name": chunk.get(
                                "document_name", ""
                            ),
                            "disease": self.get_document_label(
                                document_id
                            ),
                            "section": section,
                            "text": selected_text,
                            "distance": None,
                            "is_direct": True,
                            "priority": 0
                        })

                    continue

                # ------------------------------------------
                # GENERAL MANAGEMENT QUESTIONS
                # ------------------------------------------

                if management_question:

                    relevant_sections = (
                        "prevention",
                        "cultural management",
                        "integrated disease management",
                        "biological management",
                        "organic",
                        "natural management",
                        "chemical management"
                    )

                    if not any(
                        name in section_lower
                        for name in relevant_sections
                    ):
                        continue

                    if "chemical management" in section_lower:

                        latest_advisories = (
                            self.extract_dated_institutional_advisories(
                                chunk_text
                            )
                        )

                        if latest_advisories:

                            selected_text = (
                                latest_advisories[0]["text"]
                            )

                            direct_chunks.append({
                                "document_id": document_id,
                                "document_name": chunk.get(
                                    "document_name", ""
                                ),
                                "disease": self.get_document_label(
                                    document_id
                                ),
                                "section": section,
                                "text": selected_text,
                                "distance": None,
                                "is_direct": True,
                                "priority": 1
                            })

                    else:

                        direct_chunks.append({
                            "document_id": document_id,
                            "document_name": chunk.get(
                                "document_name", ""
                            ),
                            "disease": self.get_document_label(
                                document_id
                            ),
                            "section": section,
                            "text": chunk_text,
                            "distance": None,
                            "is_direct": True,
                            "priority": 1
                        })

        # --------------------------------------------------
        # CHEMICAL QUESTION RESULT
        # --------------------------------------------------

        if chemical_question:

            direct_chunks.sort(
                key=lambda chunk: chunk["priority"]
            )

            self.debug(
                "Direct chemical chunks:",
                len(direct_chunks)
            )

            for chunk in direct_chunks:

                self.debug(
                    "Selected chemical evidence:",
                    chunk["text"][:500]
                )

            return direct_chunks[:top_k]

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
            combined_chunks.append(chunk)

        self.debug(
            "Combined retrieved chunks:",
            len(combined_chunks)
        )

        return combined_chunks[:top_k]

    # --------------------------------------------------
    # SMALL TALK
    # --------------------------------------------------

    def handle_small_talk(self, question: str) -> str | None:

        message = question.lower().strip()
        message = message.rstrip("!.,? ")

        greetings = {
            "hi", "hello", "hey",
            "good morning", "good afternoon", "good evening"
        }

        if message in greetings:

            return (
                "Hello! Welcome to AgriAdvisor AI. "
                "How can I help you with rice cultivation "
                "or rice diseases today?"
            )

        if message in {"how are you", "how are you doing"}:

            return (
                "I'm ready to help with rice diseases, "
                "cultivation, and crop management. "
                "What would you like to know?"
            )

        if message in {
            "thanks", "thank you", "thank you so much"
        }:

            return (
                "You're welcome! Feel free to ask "
                "any other agricultural questions."
            )

        if message in {
            "what can you do",
            "what can you help me with",
            "what can i ask you"
        }:

            return (
                "I can help with rice diseases, symptoms, "
                "prevention, and management using the verified "
                "agricultural documents in my knowledge base."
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

        small_talk_response = self.handle_small_talk(question)

        if small_talk_response:
            return small_talk_response

        # Rewrite follow-up questions.
        search_query = self.build_search_query(
            question,
            conversation_history
        )

        history_text = "\n".join(
            f"{message['role']}: {message['content']}"
            for message in conversation_history[-6:]
        )

        self.debug("Original question:", question)
        self.debug("Standalone search query:", search_query)

        relevant_chunks = self.retrieve_context(
            question=search_query,
            context_question=history_text
        )

        self.debug(
            "Final retrieved chunk count:",
            len(relevant_chunks)
        )

        if not relevant_chunks:

            self.debug(
                "No relevant chunks. Returning fallback."
            )

            return (
                "I don't have enough verified information in my "
                "knowledge base to answer that accurately."
            )

        # --------------------------------------------------
        # PREPARE CONTEXT
        # --------------------------------------------------

        context_parts = []

        for chunk in relevant_chunks:

            context_parts.append(
                f"Disease: {chunk['disease']}\n"
                f"Section: {chunk['section']}\n"
                f"Information: {chunk['text']}"
            )

        context = "\n\n".join(context_parts)

        if not history_text:
            history_text = "No previous conversation."

        user_prompt = f"""
PREVIOUS CONVERSATION:
{history_text}

CURRENT USER QUESTION:
{question}

SEARCH QUERY:
{search_query}

RETRIEVED AGRICULTURAL KNOWLEDGE:
{context}

Answer the current question using only the retrieved knowledge.

GENERAL RULES:
- Identify the disease described in the retrieved information.
- Do not mix information from different diseases.
- Answer only what the user asked.
- Do not treat previous chatbot answers as verified evidence.
- Do not reveal internal document identifiers or filenames.
- If the evidence does not answer the question, say so.

CHEMICAL QUESTIONS:
- Report exact chemical names and formulations.
- Report exact doses and water quantities when available.
- Include the advisory date when available.
- Do not add rates that are absent from the retrieved context.
- Do not invent missing application instructions.
- Do not claim that a source-specific rate is currently approved.
- If the retrieved advisory contains conflicting details,
  explain the conflict instead of choosing one by guessing.

COMPARISON QUESTIONS:
- Compare the latest and previous advisories separately.
- Show the advisory dates.
- Keep each formulation and dose attached to its own advisory.
- Do not describe the latest advisory as historical.
- Do not claim that the older recommendation is still current.

HISTORICAL QUESTIONS:
- Clearly label older recommendations as historical.
- Do not present historical rates as current recommendations.

EXPERIMENTAL QUESTIONS:
- Clearly label research results as experimental.
- Do not present experimental results as farmer-ready instructions.
- Do not invent missing doses or application schedules.

Keep the answer concise.
"""

        return self.llm.generate_answer(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt
        )
