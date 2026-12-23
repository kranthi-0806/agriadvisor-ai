
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Make the backend app importable as "app".
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.core.database import Base, engine
from app.models import Conversation, Message


def create_tables():
    Base.metadata.create_all(bind=engine)

    print("Database tables created successfully!")
    print("Tables:")
    print("- conversations")
    print("- messages")


if __name__ == "__main__":
    create_tables()
