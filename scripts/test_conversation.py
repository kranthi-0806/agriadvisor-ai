
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.services.conversation_service import ConversationService


service = ConversationService()

# 1. Create a conversation
conversation_id = service.create_conversation()

print("Conversation created!")
print("Conversation ID:", conversation_id)


# 2. Store the user's question
service.add_message(
    conversation_id=conversation_id,
    role="user",
    content="What is brown spot disease in rice?"
)

# 3. Store the chatbot's answer
service.add_message(
    conversation_id=conversation_id,
    role="assistant",
    content="Brown spot is a fungal disease of rice caused by Bipolaris oryzae."
)


# 4. Retrieve conversation history
history = service.get_history(conversation_id)

print("\nConversation history:")
print("-" * 60)

for message in history:
    print(f"{message['role'].upper()}: {message['content']}")
    print("-" * 60)


print("\nTotal messages:", len(history))
