
from .pinecone_store import PineconeStore
from .embedding_generator import EmbeddingGenerator
from .llm_client import OpenRouterClient


DISEASE_INFORMATION_PROMPT = """
You are an evidence-based agricultural disease information assistant.

Your task is to explain rice diseases in a concise, clear and useful
way using ONLY the retrieved agricultural knowledge.

STRICT EVIDENCE RULES:

1. Use only the retrieved knowledge.
2. Never invent facts, causes, symptoms or recommendations.
3. Never use outside knowledge to fill information gaps.
4. Never mix information from different diseases.
5. Distinguish institutional guidance from historical,
   experimental and laboratory-only evidence.
6. Never present experimental or laboratory findings as
   farmer-ready recommendations.
7. Include pesticide names, formulations, concentrations and
   doses only when explicitly documented.
8. Never invent missing pesticide doses or application methods.
9. Never describe historical rates as currently approved.
10. Preserve important safety warnings and evidence limitations.
11. If reliable information is unavailable, state that clearly.
12. Avoid repeating the same information in multiple sections.

CONCISENESS RULES:

1. Keep the complete answer between 500 and 800 words.
2. Use simple language understandable to farmers and students.
3. Use short sentences and direct explanations.
4. Use a maximum of 3-5 bullet points per section.
5. Each bullet should normally contain no more than 2 sentences.
6. Avoid unnecessary background, historical details and research
   statistics.
7. Do not reproduce entire paragraphs from the source documents.
8. Summarize important findings instead of listing every study.
9. Do not repeat the same chemical advisory or safety warning.
10. Prioritize the most important and practically useful information.

REQUIRED OUTPUT STRUCTURE:

# [Disease Name] - Disease Information

## 1. Disease Overview
- Explain the disease and its causal organism.
- Briefly mention the affected crop and important characteristics.

## 2. Symptoms
- Include the most recognizable symptoms.
- Explain important differences between early and severe symptoms.
- Avoid unnecessary descriptions of every plant part.

## 3. Disease Development
- Explain how the disease survives and develops.
- Summarize its important stages.

## 4. Favorable Conditions
- Include important weather, moisture, soil and crop conditions.
- Do not invent universal thresholds.

## 5. Transmission and Spread
- Explain established sources of infection and spread.
- Clearly distinguish confirmed routes from uncertain pathways.

## 6. Diagnosis
- Describe the main field symptoms used for identification.
- Mention important diseases that can look similar.
- Explain when laboratory confirmation may be needed.

## 7. Prevention and Management
- Prioritize resistant varieties, healthy seed and cultural practices
  when supported by the evidence.
- Include biological or natural methods only with their evidence
  limitations.
- Do not provide unsupported treatment recipes.

## 8. Chemical Management and Evidence
- Include only important source-supported chemical information.
- Clearly identify historical, regional or experimental advice.
- Include documented formulations and rates only when relevant.
- State that current registration and label instructions must
  be verified locally.
- Never invent missing application details.

## 9. Important Limitations and Safety Notes
- Summarize the most important diagnostic limitations.
- Mention important gaps in the available evidence.
- Include essential pesticide and treatment safety warnings.

FINAL QUALITY CHECK:

Before returning the answer, verify that:
- All nine sections are present.
- The answer is concise and avoids repetition.
- Every factual statement is supported by retrieved knowledge.
- Experimental results are not presented as proven field advice.
- No missing chemical dose or application instruction is invented.
- Important safety qualifications have not been removed.

Do not mention internal document identifiers, filenames,
vector databases, retrieved chunks or implementation details.
"""


class DiseaseInformationService:

    def __init__(self):

        self.vector_store = PineconeStore()

        self.embedding_generator = EmbeddingGenerator()

        self.llm = OpenRouterClient()

    # --------------------------------------------------
    # RETRIEVE ALL KNOWLEDGE FOR ONE DISEASE
    # --------------------------------------------------

    def retrieve_disease_knowledge(self, document_id: str):

        # Create an embedding for the disease name.
        query_embedding = (
            self.embedding_generator.generate_query_embedding(
                document_id.replace("_", " ")
            )
        )

        # Retrieve chunks belonging to this disease.
        # Current knowledge base contains 90 vectors in total.
        results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=1000,
            where={
                "document_id": document_id
            }
        )

        matches = results.matches or []

        chunks = []

        for match in matches:

            metadata = match.metadata or {}

            section = metadata.get("section", "")

            # Exclude reference sections.
            if "references" in section.lower():
                continue

            chunks.append({
                "chunk_id": metadata.get("chunk_id", 0),
                "section": section,
                "text": metadata.get("text", "")
            })

        # Restore original document chunk order.
        chunks.sort(
            key=lambda chunk: chunk["chunk_id"]
        )

        return chunks

    # --------------------------------------------------
    # GENERATE CONCISE DISEASE INFORMATION
    # --------------------------------------------------

    def generate_disease_information(
        self,
        disease_name: str,
        document_id: str
    ):

        # Step 1: Retrieve all chunks for this disease.
        chunks = self.retrieve_disease_knowledge(
            document_id
        )

        if not chunks:

            raise ValueError(
                f"No verified knowledge found for {disease_name}."
            )

        # Step 2: Organize retrieved knowledge by section.
        context_parts = []

        for chunk in chunks:

            context_parts.append(
                f"SECTION: {chunk['section']}\n"
                f"INFORMATION:\n{chunk['text']}"
            )

        context = "\n\n".join(context_parts)

        # Step 3: Prepare the LLM prompt.
        user_prompt = f"""
DISEASE NAME:
{disease_name}

RETRIEVED VERIFIED AGRICULTURAL KNOWLEDGE:

{context}

TASK:

Generate a concise disease information overview for {disease_name}.

Follow the system prompt exactly.

IMPORTANT:
- Include all nine required sections.
- Keep the answer between 500 and 800 words.
- Use simple language and short bullet points.
- Summarize instead of copying lengthy source material.
- Avoid repeating information.
- Preserve important evidence limitations and safety warnings.
- Use only the retrieved knowledge.
"""

        # Step 4: Generate the overview.
        information = self.llm.generate_answer(
            system_prompt=DISEASE_INFORMATION_PROMPT,
            user_prompt=user_prompt
        )

        return {
            "disease": disease_name,
            "information": information
        }
