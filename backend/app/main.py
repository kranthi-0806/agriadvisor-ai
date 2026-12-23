
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.chat import router as chat_router
from app.routes.disease import router as disease_router
from app.routes.prediction import router as prediction_router


app = FastAPI(
    title="AI Knowledge Chatbot",
    description="A PDF-based conversational AI chatbot",
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:3000",
    "https://agriadvisor-ai-roan.vercel.app",
],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(chat_router)
app.include_router(disease_router)
app.include_router(prediction_router)

@app.get("/")
def home():
    return {
        "message": "AI Knowledge Chatbot Backend is running!"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
