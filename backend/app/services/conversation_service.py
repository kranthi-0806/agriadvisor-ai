
from datetime import datetime, timezone
from uuid import UUID

from app.core.database import SessionLocal
from app.models import Conversation, Message


class ConversationService:

    def get_conversations(self, limit: int = 50) -> list[dict]:
        """Return recent conversations for the sidebar."""

        with SessionLocal() as db:
            conversations = (
                db.query(Conversation)
                .order_by(Conversation.updated_at.desc())
                .limit(limit)
                .all()
            )

            results = []

            for conversation in conversations:
                first_message = (
                    db.query(Message)
                    .filter(
                        Message.conversation_id == conversation.id,
                        Message.role == "user"
                    )
                    .order_by(Message.id.asc())
                    .first()
                )

                last_message = (
                    db.query(Message)
                    .filter(
                        Message.conversation_id == conversation.id
                    )
                    .order_by(Message.id.desc())
                    .first()
                )

                if first_message is None:
                    continue

                results.append({
                    "conversation_id": str(conversation.id),
                    "title": first_message.content[:60],
                    "last_message": (
                        last_message.content[:80]
                        if last_message else ""
                    ),
                    "updated_at": conversation.updated_at
                })

            return results

    def delete_conversation(self, conversation_id: str) -> bool:
        """Permanently delete a conversation and its messages."""

        with SessionLocal() as db:
            try:
                conversation = db.get(
                    Conversation,
                    UUID(conversation_id)
                )

                if conversation is None:
                    return False

                db.delete(conversation)
                db.commit()

                return True

            except Exception:
                db.rollback()
                raise


    def create_conversation(self) -> str:
        """Create a new conversation and return its ID."""

        with SessionLocal() as db:
            try:
                conversation = Conversation()

                db.add(conversation)
                db.commit()
                db.refresh(conversation)

                return str(conversation.id)

            except Exception:
                db.rollback()
                raise

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str
    ) -> None:
        """Save one user or assistant message."""

        if role not in ("user", "assistant"):
            raise ValueError("Role must be user or assistant.")

        if not content.strip():
            raise ValueError("Message content cannot be empty.")

        with SessionLocal() as db:
            try:
                conversation = db.get(
                    Conversation,
                    UUID(conversation_id)
                )

                if conversation is None:
                    raise ValueError("Conversation not found.")

                message = Message(
                    conversation_id=conversation.id,
                    role=role,
                    content=content
                )

                conversation.updated_at = datetime.now(timezone.utc)

                db.add(message)
                db.commit()

            except Exception:
                db.rollback()
                raise

    def get_history(
        self,
        conversation_id: str
    ) -> list[dict]:
        """Retrieve all messages in chronological order."""

        with SessionLocal() as db:
            conversation = db.get(
                Conversation,
                UUID(conversation_id)
            )

            if conversation is None:
                raise ValueError("Conversation not found.")

            messages = (
                db.query(Message)
                .filter(
                    Message.conversation_id == conversation.id
                )
                .order_by(Message.id.asc())
                .all()
            )

            return [
                {
                    "role": message.role,
                    "content": message.content
                }
                for message in messages
            ]
