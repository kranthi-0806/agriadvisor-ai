
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.services.rag_service import RAGService


rag = RAGService()

question = "What are the symptoms of brown spot disease in rice?"

print("\nQuestion:")
print(question)

print("\nGenerating answer...\n")

answer = rag.answer_question(question)

print("=" * 70)
print("CHATBOT ANSWER")
print("=" * 70)
print(answer)
print("=" * 70)
