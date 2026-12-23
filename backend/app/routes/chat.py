
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.rag_service import RAGService
from app.services.conversation_service import ConversationService


router = APIRouter()

rag_service = None
conversation_service = ConversationService()


class ChatRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=2000
    )
    conversation_id: str | None = None


class ChatResponse(BaseModel):
    conversation_id: str
    answer: str


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):

    global rag_service

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    try:
        # Step 1: Create or identify the conversation.
        if request.conversation_id:
            conversation_id = request.conversation_id
        else:
            conversation_id = (
                conversation_service.create_conversation()
            )

        # Step 2: Retrieve previous messages BEFORE saving
        # the current question.
        history = conversation_service.get_history(
            conversation_id
        )

        # Step 3: Save the current user question.
        conversation_service.add_message(
            conversation_id=conversation_id,
            role="user",
            content=question
        )

        # Step 4: Initialize RAG service once.
        if rag_service is None:
            rag_service = RAGService()

        # Step 5: Generate answer using conversation history.
        answer = rag_service.answer_question(
            question=question,
            conversation_history=history
        )

        # Step 6: Save the chatbot answer.
        conversation_service.add_message(
            conversation_id=conversation_id,
            role="assistant",
            content=answer
        )

        # Step 7: Return answer and conversation ID.
        return ChatResponse(
            conversation_id=conversation_id,
            answer=answer
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        print(f"Chat endpoint error: {error}")

        raise HTTPException(
            status_code=500,
            detail="Unable to generate an answer. Please try again."
        )

@router.get("/conversations")
def list_conversations():
    """Get recent conversations for the sidebar."""

    try:
        return {
            "conversations": conversation_service.get_conversations()
        }

    except Exception as error:
        print(f"Conversation list error: {error}")
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve conversations."
        )


@router.get("/conversations/{conversation_id}/messages")
def get_conversation_messages(conversation_id: str):
    """Get all messages belonging to one conversation."""

    try:
        messages = conversation_service.get_history(
            conversation_id
        )

        return {
            "conversation_id": conversation_id,
            "messages": messages
        }

    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    except Exception as error:
        print(f"Conversation messages error: {error}")
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve conversation messages."
        )

@router.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: str):
    """Delete a conversation and all its messages."""

    try:
        deleted = conversation_service.delete_conversation(
            conversation_id
        )

        if not deleted:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found."
            )

        return {
            "message": "Conversation deleted successfully.",
            "conversation_id": conversation_id
        }

    except HTTPException:
        raise

    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid conversation ID."
        )

    except Exception as error:
        print(f"Conversation deletion error: {error}")
        raise HTTPException(
            status_code=500,
            detail="Unable to delete conversation."
        )
